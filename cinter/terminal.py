"""Local Terminal Runner for Cinter — invokes local `agy`, `claude`, and `shell`
with Plain/Pure vs. Cinter Compression Cooling toggles and exact telemetry.
"""

from __future__ import annotations

import json
import os
import resource
import shlex
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

from cinter.compression import (
    CinterToggles,
    compact_context,
    delete_tier0_cache_key,
    estimate_tokens,
    lookup_tier0_cache,
    make_cache_key,
    record_cache_hit,
    store_tier0_cache,
)
from cinter.db import CinterDB, utc_now

DEFAULT_CWD = str(Path(__file__).resolve().parent.parent)
EXTRA_PATH = "/Users/zack/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
AGY_SUBCOMMANDS = frozenset(
    {
        "acp",
        "agent",
        "agents",
        "changelog",
        "conversations",
        "help",
        "mcp",
        "models",
        "plugin",
        "plugins",
        "usage",
    }
)
_RUNNER_INFO_CACHE: dict[str, Any] | None = None


def _build_env() -> dict[str, str]:
    env = dict(os.environ)
    current = env.get("PATH", "")
    parts = [p for p in (EXTRA_PATH.split(":") + current.split(":")) if p]
    deduped: list[str] = []
    for p in parts:
        if p not in deduped:
            deduped.append(p)
    env["PATH"] = ":".join(deduped)
    env.setdefault("TERM", "dumb")
    return env


def _resolve_binary(name: str) -> str | None:
    explicit = Path("/Users/zack/.local/bin") / name
    try:
        if explicit.exists() and os.access(explicit, os.X_OK):
            return str(explicit)
    except OSError:
        pass
    try:
        return shutil.which(name, path=_build_env()["PATH"])
    except OSError:
        return None


EXTRA_AI_CLIS: tuple[str, ...] = ("ollama", "codex", "gemini", "aider", "goose")


def _probe_version(binary: str | None) -> str | None:
    if not binary:
        return None
    try:
        proc = subprocess.run(
            [binary, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            env=_build_env(),
        )
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0][:100] if out else f"exit:{proc.returncode}"
    except Exception as exc:
        return f"probe-error: {exc}"


def detect_local_runners(refresh: bool = False) -> dict[str, Any]:
    global _RUNNER_INFO_CACHE
    if _RUNNER_INFO_CACHE is not None and not refresh:
        return _RUNNER_INFO_CACHE

    agy_path = _resolve_binary("agy")
    claude_path = _resolve_binary("claude")
    zsh_path = shutil.which("zsh") or "/bin/zsh"

    info: dict[str, Any] = {
        "agy": {
            "available": bool(agy_path),
            "path": agy_path,
            "version": _probe_version(agy_path),
        },
        "claude": {
            "available": bool(claude_path),
            "path": claude_path,
            "version": _probe_version(claude_path),
        },
        "shell": {
            "available": Path(zsh_path).exists(),
            "path": zsh_path,
            "version": "zsh",
        },
    }
    for extra in EXTRA_AI_CLIS:
        p = _resolve_binary(extra)
        info[extra] = {
            "available": bool(p),
            "path": p,
            "version": _probe_version(p) if p else None,
        }
    _RUNNER_INFO_CACHE = info
    return info


def build_argv(runner: str, effective_input: str, toggles: CinterToggles) -> list[str]:
    stripped = effective_input.strip()
    if runner == "shell":
        cmd = ["/bin/zsh", "-lc", stripped]
    elif runner == "claude":
        claude_bin = _resolve_binary("claude")
        if not claude_bin:
            raise FileNotFoundError("Local `claude` binary not found in PATH or ~/.local/bin")
        if stripped.startswith("-"):
            cmd = [claude_bin, *shlex.split(stripped)]
        else:
            cmd = [claude_bin, "-p", stripped]
    elif runner == "agy":
        agy_bin = _resolve_binary("agy")
        if not agy_bin:
            raise FileNotFoundError("Local `agy` binary not found in PATH or ~/.local/bin")
        first_tok = stripped.split(None, 1)[0] if stripped else ""
        if stripped.startswith("-") or first_tok in AGY_SUBCOMMANDS:
            cmd = [agy_bin, *shlex.split(stripped)]
        else:
            cmd = [agy_bin, "-p", stripped]
    elif runner in EXTRA_AI_CLIS:
        cli_bin = _resolve_binary(runner)
        if not cli_bin:
            raise FileNotFoundError(f"Local `{runner}` binary not found in PATH or ~/.local/bin")
        cmd = [cli_bin, *shlex.split(stripped)]
    else:
        supported = ", ".join(["agy", "claude", "shell", *EXTRA_AI_CLIS])
        raise ValueError(f"Unsupported runner '{runner}'. Choose from: {supported}.")

    if toggles.ecore_cool and Path("/usr/bin/nice").exists():
        return ["/usr/bin/nice", "-n", "10", *cmd]
    return cmd


def _resolve_cwd(cwd: str | None) -> str:
    candidate = Path(cwd).expanduser() if cwd else Path(DEFAULT_CWD)
    if candidate.exists() and candidate.is_dir():
        return str(candidate.resolve())
    return DEFAULT_CWD


def execute_local_terminal(
    db: CinterDB,
    *,
    runner: str,
    prompt_or_cmd: str,
    cwd: str | None = None,
    toggles: CinterToggles | None = None,
    timeout_s: int = 45,
) -> dict[str, Any]:
    """Execute a local `agy`, `claude`, or `shell` command with full Cinter telemetry."""
    active_toggles = toggles or CinterToggles()
    resolved_cwd = _resolve_cwd(cwd)
    raw_input = prompt_or_cmd.strip()
    if not raw_input:
        raise ValueError("Command or prompt cannot be empty.")

    tokens_raw = estimate_tokens(raw_input)
    if active_toggles.context_compaction:
        comp = compact_context(raw_input)
        effective_input = comp["compacted_text"]
        tokens_effective = comp["compacted_tokens"]
        tokens_saved_pct = comp["tokens_saved_pct"]
        duplicate_lines_removed = comp["duplicate_lines_removed"]
    else:
        effective_input = raw_input
        tokens_effective = tokens_raw
        tokens_saved_pct = 0.0
        duplicate_lines_removed = 0

    cache_key = make_cache_key(runner, resolved_cwd, effective_input)
    t_start = time.perf_counter()

    # Tier-0 exact/content-hash memoization
    if active_toggles.tier0_cache:
        cached = lookup_tier0_cache(db, cache_key)
        if cached is not None:
            wall_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
            # Use measured cold-run baseline_wall_ms from the original cache store (zero guesswork)
            measured_saved_ms = max(0.0, float(cached.get("baseline_wall_ms") or 0.0) - wall_ms)
            record_cache_hit(db, cache_key, measured_saved_ms, tokens_raw)
            run_id = f"run_{uuid.uuid4().hex[:10]}"
            now = utc_now()
            _insert_terminal_run(
                db,
                run_id=run_id,
                runner=runner,
                mode=active_toggles.mode_label,
                toggles=active_toggles,
                cwd=resolved_cwd,
                raw_command=raw_input,
                effective_command=effective_input,
                tokens_raw=tokens_raw,
                tokens_effective=0,
                tokens_saved_pct=100.0,
                cache_hit=True,
                exit_code=int(cached["exit_code"]),
                wall_ms=wall_ms,
                cpu_ms=0.0,
                stdout_preview=cached["stdout"][:240],
                created_at=now,
            )
            return {
                "id": run_id,
                "runner": runner,
                "mode": active_toggles.mode_label,
                "toggles": active_toggles.model_dump(),
                "cwd": resolved_cwd,
                "argv": ["<tier0-sqlite-cache>"],
                "raw_command": raw_input,
                "effective_command": effective_input,
                "tokens_raw": tokens_raw,
                "tokens_effective": 0,
                "tokens_saved_pct": 100.0,
                "duplicate_lines_removed": duplicate_lines_removed,
                "cache_hit": True,
                "exit_code": int(cached["exit_code"]),
                "wall_ms": wall_ms,
                "cpu_ms": 0.0,
                "stdout": cached["stdout"],
                "stderr": cached["stderr"],
                "created_at": now,
            }

    argv = build_argv(runner, effective_input, active_toggles)
    ru_before = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        proc = subprocess.run(
            argv,
            cwd=resolved_cwd,
            capture_output=True,
            text=True,
            timeout=max(2, min(timeout_s, 120)),
            env=_build_env(),
        )
        exit_code = proc.returncode
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        exit_code = 124
        stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        stderr = f"Command timed out after {timeout_s}s."
    except Exception as exc:
        exit_code = 127
        stdout = ""
        stderr = str(exc)

    ru_after = resource.getrusage(resource.RUSAGE_CHILDREN)
    wall_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
    cpu_ms = round(
        max(
            0.0,
            ((ru_after.ru_utime - ru_before.ru_utime) + (ru_after.ru_stime - ru_before.ru_stime)) * 1000.0,
        ),
        2,
    )

    if active_toggles.tier0_cache and exit_code == 0:
        store_tier0_cache(
            db,
            cache_key=cache_key,
            runner=runner,
            prompt_preview=raw_input,
            stdout=stdout,
            stderr=stderr,
            exit_code=exit_code,
            baseline_wall_ms=wall_ms,
        )

    run_id = f"run_{uuid.uuid4().hex[:10]}"
    now = utc_now()
    _insert_terminal_run(
        db,
        run_id=run_id,
        runner=runner,
        mode=active_toggles.mode_label,
        toggles=active_toggles,
        cwd=resolved_cwd,
        raw_command=raw_input,
        effective_command=effective_input,
        tokens_raw=tokens_raw,
        tokens_effective=tokens_effective,
        tokens_saved_pct=tokens_saved_pct,
        cache_hit=False,
        exit_code=exit_code,
        wall_ms=wall_ms,
        cpu_ms=cpu_ms,
        stdout_preview=(stdout or stderr)[:240],
        created_at=now,
    )

    return {
        "id": run_id,
        "runner": runner,
        "mode": active_toggles.mode_label,
        "toggles": active_toggles.model_dump(),
        "cwd": resolved_cwd,
        "argv": argv,
        "raw_command": raw_input,
        "effective_command": effective_input,
        "tokens_raw": tokens_raw,
        "tokens_effective": tokens_effective,
        "tokens_saved_pct": tokens_saved_pct,
        "duplicate_lines_removed": duplicate_lines_removed,
        "cache_hit": False,
        "exit_code": exit_code,
        "wall_ms": wall_ms,
        "cpu_ms": cpu_ms,
        "stdout": stdout,
        "stderr": stderr,
        "created_at": now,
    }


def _insert_terminal_run(
    db: CinterDB,
    *,
    run_id: str,
    runner: str,
    mode: str,
    toggles: CinterToggles,
    cwd: str,
    raw_command: str,
    effective_command: str,
    tokens_raw: int,
    tokens_effective: int,
    tokens_saved_pct: float,
    cache_hit: bool,
    exit_code: int,
    wall_ms: float,
    cpu_ms: float,
    stdout_preview: str,
    created_at: str,
) -> None:
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO terminal_runs (
                id, runner, mode, toggles_json, cwd, raw_command, effective_command,
                tokens_raw, tokens_effective, tokens_saved_pct, cache_hit,
                exit_code, wall_ms, cpu_ms, stdout_preview, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                runner,
                mode,
                json.dumps(toggles.model_dump()),
                cwd,
                raw_command[:1000],
                effective_command[:1000],
                tokens_raw,
                tokens_effective,
                tokens_saved_pct,
                1 if cache_hit else 0,
                exit_code,
                wall_ms,
                cpu_ms,
                stdout_preview,
                created_at,
            ),
        )


def list_terminal_history(db: CinterDB, limit: int = 25) -> dict[str, Any]:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM terminal_runs ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
        cache_stats = conn.execute(
            """
            SELECT COUNT(*) AS entries,
                   COALESCE(SUM(hits), 0) AS total_hits,
                   COALESCE(SUM(saved_tokens_total), 0) AS saved_tokens_total,
                   COALESCE(SUM(saved_ms_total), 0.0) AS saved_ms_total
            FROM tier0_cache
            """
        ).fetchone()

    runs = []
    for r in rows:
        d = dict(r)
        d["toggles"] = json.loads(d.pop("toggles_json"))
        d["cache_hit"] = bool(d["cache_hit"])
        runs.append(d)

    return {
        "runs": runs,
        "cache": dict(cache_stats) if cache_stats else {"entries": 0, "total_hits": 0, "saved_tokens_total": 0, "saved_ms_total": 0.0},
    }


def clear_tier0_cache(db: CinterDB) -> int:
    with db.connect() as conn:
        cur = conn.execute("DELETE FROM tier0_cache")
        return int(cur.rowcount)


def run_live_ab_terminal(
    db: CinterDB,
    *,
    runner: str,
    prompt_or_cmd: str,
    cwd: str | None = None,
    toggles: CinterToggles | None = None,
) -> dict[str, Any]:
    """Run real local Plain/Pure vs. Cinter Cold vs. Cinter Warm directly on the machine."""
    plain_toggles = CinterToggles(
        tier0_cache=False,
        context_compaction=False,
        tool_dedup=False,
        ecore_cool=False,
    )
    active = toggles or CinterToggles()
    resolved_cwd = _resolve_cwd(cwd)
    raw_input = prompt_or_cmd.strip()
    if not raw_input:
        raise ValueError("Command or prompt cannot be empty.")

    # Evict only this prompt's existing Tier-0 key so Cinter Cold is guaranteed a true cold run
    eff_for_key = compact_context(raw_input)["compacted_text"] if active.context_compaction else raw_input
    delete_tier0_cache_key(db, make_cache_key(runner, resolved_cwd, eff_for_key))

    plain = execute_local_terminal(db, runner=runner, prompt_or_cmd=raw_input, cwd=resolved_cwd, toggles=plain_toggles)
    cinter_cold = execute_local_terminal(db, runner=runner, prompt_or_cmd=raw_input, cwd=resolved_cwd, toggles=active)
    cinter_warm = execute_local_terminal(db, runner=runner, prompt_or_cmd=raw_input, cwd=resolved_cwd, toggles=active)

    speedup_warm = round(plain["wall_ms"] / max(0.05, cinter_warm["wall_ms"]), 1)
    return {
        "runner": runner,
        "plain": plain,
        "cinter_cold": cinter_cold,
        "cinter_warm": cinter_warm,
        "summary": {
            "plain_wall_ms": plain["wall_ms"],
            "cinter_cold_wall_ms": cinter_cold["wall_ms"],
            "cinter_warm_wall_ms": cinter_warm["wall_ms"],
            "warm_speedup_x": speedup_warm,
            "cold_cache_hit": cinter_cold["cache_hit"],
            "cold_tokens_saved_pct": cinter_cold["tokens_saved_pct"],
            "warm_tokens_saved_pct": cinter_warm["tokens_saved_pct"],
            "warm_cache_hit": cinter_warm["cache_hit"],
        },
    }
