"""Cinter Compression Cooling Primitives — 4 Independent Plain/Pure Toggle Switches.

Every optimization can be toggled ON or OFF cleanly so engineers and VCs can
measure Pure/Plain baseline vs. Cinter side-by-side with zero black-box magic.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from pydantic import BaseModel

from cinter.db import CinterDB, utc_now

MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
BLANK_LINES_RE = re.compile(r"\n{3,}")
SEPARATOR_LINE_RE = re.compile(r"^[\s=\-_~*#]{8,}$")
STRUCTURAL_TOKENS = frozenset({"{", "}", "},", "[", "]", "],", "(", ")", "),", ");", "};", "end", "else:", "pass", "break", "continue", "return"})
READ_ONLY_TOOLS = frozenset({"read_file", "grep", "list_dir", "sql_select", "http_get", "git_status", "git_diff"})


class CinterToggles(BaseModel):
    tier0_cache: bool = True         # Exact/content-hash memoization (0 tokens, <1ms on repeat)
    context_compaction: bool = True  # Strips duplicate log/chat bloat & collapses noise before model call
    tool_dedup: bool = True          # Coalesces duplicate read-only tool calls & breaks retry loops
    ecore_cool: bool = True          # Low-priority nice/E-core scheduling for lower thermal watts

    @property
    def is_pure_plain(self) -> bool:
        return not (self.tier0_cache or self.context_compaction or self.tool_dedup or self.ecore_cool)

    @property
    def mode_label(self) -> str:
        if self.is_pure_plain:
            return "PLAIN_PURE"
        if self.tier0_cache and self.context_compaction and self.tool_dedup and self.ecore_cool:
            return "CINTER_FULL"
        return "CINTER_CUSTOM"


def estimate_tokens(text: str) -> int:
    """Fast deterministic token estimator (~4 chars per token, minimum 1 for non-empty)."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def compact_context(raw_text: str) -> dict[str, Any]:
    """Deterministically compress long-chat / log / copy context rot while preserving unique signal."""
    if not raw_text:
        return {
            "compacted_text": "",
            "raw_tokens": 0,
            "compacted_tokens": 0,
            "tokens_saved": 0,
            "tokens_saved_pct": 0.0,
            "duplicate_lines_removed": 0,
        }

    raw_tokens = estimate_tokens(raw_text)
    seen_hashes: dict[str, int] = {}
    kept_lines: list[str] = []
    dup_count = 0
    in_code_fence = False

    for line in raw_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            kept_lines.append(line)
            continue
        # Preserve fenced code blocks verbatim so compaction never breaks syntax or indentation
        if in_code_fence:
            kept_lines.append(line)
            continue
        if not stripped:
            if kept_lines and kept_lines[-1] != "":
                kept_lines.append("")
            continue
        if SEPARATOR_LINE_RE.match(stripped):
            dup_count += 1
            continue
        # Never drop short structural syntax lines (e.g. '}', '],', 'return')
        if len(stripped) <= 4 or stripped.lower() in STRUCTURAL_TOKENS:
            kept_lines.append(line)
            continue
        norm = MULTI_SPACE_RE.sub(" ", stripped)
        h = hashlib.blake2b(norm.lower().encode("utf-8"), digest_size=8).hexdigest()
        seen_hashes[h] = seen_hashes.get(h, 0) + 1
        if seen_hashes[h] == 1:
            kept_lines.append(norm)
        else:
            dup_count += 1

    compacted = BLANK_LINES_RE.sub("\n\n", "\n".join(kept_lines)).strip()
    if dup_count > 0:
        annotated = f"{compacted}\n[cinter: compacted {dup_count} redundant lines]"
        if estimate_tokens(annotated) < raw_tokens:
            compacted = annotated

    comp_tokens = estimate_tokens(compacted)
    # Guarantee monotonic non-expansion: never return a larger payload than raw input
    if comp_tokens >= raw_tokens:
        return {
            "compacted_text": raw_text,
            "raw_tokens": raw_tokens,
            "compacted_tokens": raw_tokens,
            "tokens_saved": 0,
            "tokens_saved_pct": 0.0,
            "duplicate_lines_removed": 0,
        }

    saved = raw_tokens - comp_tokens
    saved_pct = round((saved / raw_tokens) * 100.0, 2) if raw_tokens > 0 else 0.0

    return {
        "compacted_text": compacted,
        "raw_tokens": raw_tokens,
        "compacted_tokens": comp_tokens,
        "tokens_saved": saved,
        "tokens_saved_pct": saved_pct,
        "duplicate_lines_removed": dup_count,
    }


def dedup_tool_calls(tool_calls: list[dict[str, Any]], *, enabled: bool = True) -> dict[str, Any]:
    """Coalesce duplicate read-only tool calls and break runaway identical retry loops."""
    if not enabled:
        return {
            "raw_calls": len(tool_calls),
            "executed_calls": len(tool_calls),
            "calls_eliminated": 0,
            "eliminated_pct": 0.0,
            "loop_breaks": 0,
            "kept": list(tool_calls),
        }

    memo_seen: set[str] = set()
    kept: list[dict[str, Any]] = []
    eliminated = 0
    loop_breaks = 0
    last_sig = None
    consecutive_same = 0

    for call in tool_calls:
        tool = str(call.get("tool", "unknown"))
        args_canon = json.dumps(call.get("args", {}), sort_keys=True)
        sig = hashlib.blake2b(f"{tool}:{args_canon}".encode("utf-8"), digest_size=10).hexdigest()

        if sig == last_sig:
            consecutive_same += 1
        else:
            last_sig = sig
            consecutive_same = 1

        # Read-only memoization: never re-run identical read calls within the same session window
        if tool in READ_ONLY_TOOLS and sig in memo_seen:
            eliminated += 1
            continue

        # Loop breaker: stop >2 identical consecutive non-cached calls (e.g., failing retries)
        if consecutive_same > 2:
            eliminated += 1
            loop_breaks += 1
            continue

        if tool in READ_ONLY_TOOLS:
            memo_seen.add(sig)
        kept.append(call)

    total = len(tool_calls)
    return {
        "raw_calls": total,
        "executed_calls": len(kept),
        "calls_eliminated": eliminated,
        "eliminated_pct": round((eliminated / total) * 100.0, 2) if total > 0 else 0.0,
        "loop_breaks": loop_breaks,
        "kept": kept,
    }


def make_cache_key(runner: str, cwd: str, effective_input: str) -> str:
    return hashlib.blake2b(f"{runner}|{cwd}|{effective_input.strip()}".encode("utf-8"), digest_size=16).hexdigest()


def lookup_tier0_cache(db: CinterDB, cache_key: str) -> dict[str, Any] | None:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM tier0_cache WHERE cache_key = ?", (cache_key,)).fetchone()
        return dict(row) if row else None


def store_tier0_cache(
    db: CinterDB,
    *,
    cache_key: str,
    runner: str,
    prompt_preview: str,
    stdout: str,
    stderr: str,
    exit_code: int,
    baseline_wall_ms: float = 0.0,
) -> None:
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO tier0_cache (
                cache_key, runner, prompt_preview, stdout, stderr, exit_code, baseline_wall_ms, hits, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                stdout = excluded.stdout,
                stderr = excluded.stderr,
                exit_code = excluded.exit_code,
                baseline_wall_ms = excluded.baseline_wall_ms
            """,
            (cache_key, runner, prompt_preview[:160], stdout, stderr, exit_code, round(baseline_wall_ms, 2), utc_now()),
        )


def delete_tier0_cache_key(db: CinterDB, cache_key: str) -> None:
    with db.connect() as conn:
        conn.execute("DELETE FROM tier0_cache WHERE cache_key = ?", (cache_key,))


def record_cache_hit(db: CinterDB, cache_key: str, saved_ms: float, saved_tokens: int) -> None:
    with db.connect() as conn:
        conn.execute(
            """
            UPDATE tier0_cache
            SET hits = hits + 1,
                saved_ms_total = saved_ms_total + ?,
                saved_tokens_total = saved_tokens_total + ?,
                last_hit_at = ?
            WHERE cache_key = ?
            """,
            (round(saved_ms, 2), int(saved_tokens), utc_now(), cache_key),
        )
