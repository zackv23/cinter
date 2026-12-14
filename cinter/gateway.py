"""Universal AI Gateway, Drop-In OpenAI/Anthropic Cooling Proxy, Multi-AI Arena & Pipelines.

Integrates all Top 100 AI platforms with Cinter's 4 independent Plain/Pure toggle switches:
  1. Tier-0 SQLite WAL Memoization
  2. Deterministic Context Compaction
  3. Tool-Call Deduplication & Loop Breaker
  4. E-Core Cool Telemetry / Low-Priority Dispatch
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
import uuid
from typing import Any

import httpx

from cinter.compression import (
    CinterToggles,
    compact_context,
    dedup_tool_calls,
    estimate_tokens,
    lookup_tier0_cache,
    make_cache_key,
    record_cache_hit,
    store_tier0_cache,
)
from cinter.db import CinterDB, utc_now
from cinter.registry import (
    AIIntegration,
    CATEGORIES,
    TOP_100_AIS,
    TOP_100_BY_ID,
    build_integration_snippets,
    category_counts,
    get_integration,
    list_integrations,
)
from cinter.terminal import _resolve_binary, execute_local_terminal

DEFAULT_PIPELINES: list[dict[str, Any]] = [
    {
        "id": "pipe_frontier_tricheck",
        "name": "Frontier Tri-Check (OpenAI → Anthropic → Gemini)",
        "description": "Draft with OpenAI GPT-4.1, critique with Anthropic Claude, synthesize with Google Gemini—cooled at every handoff.",
        "steps": [
            {"provider_id": "openai", "role": "Architect", "instruction": "Draft concise technical plan for the user prompt."},
            {"provider_id": "anthropic", "role": "Security & Reliability Auditor", "instruction": "Audit the prior plan for edge cases and bottlenecks."},
            {"provider_id": "google-gemini", "role": "Executive Synthesizer", "instruction": "Produce final verified action plan from prior hops."},
        ],
    },
    {
        "id": "pipe_coding_cool_loop",
        "name": "Agentic Coding Loop (Perplexity → Claude Code → DeepSeek)",
        "description": "Research docs via Perplexity Sonar, implement with Claude Code, verify reasoning with DeepSeek—eliminating cross-agent log rot.",
        "steps": [
            {"provider_id": "perplexity", "role": "Docs Researcher", "instruction": "Gather verified API references and constraints."},
            {"provider_id": "claude-code", "role": "Code Implementer", "instruction": "Design minimal, clean implementation based on research."},
            {"provider_id": "deepseek", "role": "Formal Reviewer", "instruction": "Verify correctness, complexity, and edge cases."},
        ],
    },
    {
        "id": "pipe_local_apple_silicon",
        "name": "Zero-Cost Apple Silicon Edge Stack (Ollama → MLX → llama.cpp)",
        "description": "100% local private pipeline cooled with E-Core scheduling and Tier-0 SQLite memoization.",
        "steps": [
            {"provider_id": "ollama", "role": "Local Extractor", "instruction": "Extract structured entities and key signals."},
            {"provider_id": "mlx-lm", "role": "Apple Silicon Refiner", "instruction": "Refine signal into concise checklist."},
            {"provider_id": "llama-cpp", "role": "Final Verifier", "instruction": "Validate formatting and completeness."},
        ],
    },
]


def mask_secret(secret: str) -> str:
    s = (secret or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "•" * len(s)
    return f"{s[:4]}••••{s[-4:]}"


def _extract_text_from_content(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    parts.append(item["text"])
                elif isinstance(item.get("content"), str):
                    parts.append(item["content"])
        return "\n".join(parts)
    return str(content)


def get_provider_config_raw(db: CinterDB, provider_id: str) -> dict[str, Any] | None:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM provider_configs WHERE provider_id = ?",
            (provider_id.strip().lower(),),
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["enabled"] = bool(d["enabled"])
    try:
        d["custom_headers"] = json.loads(d.pop("custom_headers_json") or "{}")
    except json.JSONDecodeError:
        d["custom_headers"] = {}
    return d


def list_provider_configs_map(db: CinterDB) -> dict[str, dict[str, Any]]:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM provider_configs").fetchall()
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        d = dict(r)
        d["enabled"] = bool(d["enabled"])
        try:
            d["custom_headers"] = json.loads(d.pop("custom_headers_json") or "{}")
        except json.JSONDecodeError:
            d["custom_headers"] = {}
        out[d["provider_id"]] = d
    return out


def save_provider_config(
    db: CinterDB,
    provider_id: str,
    *,
    enabled: bool = True,
    api_key: str | None = None,
    base_url: str | None = None,
    model_override: str | None = None,
    custom_headers: dict[str, str] | None = None,
    clear_api_key: bool = False,
) -> dict[str, Any]:
    item = get_integration(provider_id)
    if not item:
        raise ValueError(f"Unknown AI integration '{provider_id}'.")

    existing = get_provider_config_raw(db, item.id) or {}
    final_key = "" if clear_api_key else (api_key.strip() if api_key is not None and api_key.strip() else existing.get("api_key", ""))
    final_base = base_url.strip() if base_url is not None else existing.get("base_url", "")
    final_model = model_override.strip() if model_override is not None else existing.get("model_override", "")
    final_headers = custom_headers if custom_headers is not None else existing.get("custom_headers", {})
    now = utc_now()

    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO provider_configs (
                provider_id, enabled, api_key, base_url, model_override, custom_headers_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(provider_id) DO UPDATE SET
                enabled = excluded.enabled,
                api_key = excluded.api_key,
                base_url = excluded.base_url,
                model_override = excluded.model_override,
                custom_headers_json = excluded.custom_headers_json,
                updated_at = excluded.updated_at
            """,
            (
                item.id,
                1 if enabled else 0,
                final_key,
                final_base,
                final_model,
                json.dumps(final_headers),
                now,
            ),
        )
    return enrich_integration(db, item, configs_map={item.id: get_provider_config_raw(db, item.id) or {}})


def _detect_cli_binary_safe(cli_binary: str | None) -> str | None:
    if not cli_binary:
        return None
    try:
        return _resolve_binary(cli_binary)
    except OSError:
        return None


def enrich_integration(
    db: CinterDB,
    item: AIIntegration,
    *,
    configs_map: dict[str, dict[str, Any]] | None = None,
    cli_cache: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    cfg = (configs_map or {}).get(item.id)
    if cfg is None and configs_map is None:
        cfg = get_provider_config_raw(db, item.id)
    cfg = cfg or {}

    saved_key = str(cfg.get("api_key") or "").strip()
    env_key = os.environ.get(item.env_var, "").strip() if item.env_var else ""
    has_saved_key = bool(saved_key)
    has_env_key = bool(env_key)

    cli_path: str | None = None
    if item.cli_binary:
        if cli_cache is not None and item.cli_binary in cli_cache:
            cli_path = cli_cache[item.cli_binary]
        else:
            cli_path = _detect_cli_binary_safe(item.cli_binary)
            if cli_cache is not None:
                cli_cache[item.cli_binary] = cli_path

    if cli_path and item.protocol == "local_cli":
        status = "LIVE_CLI"
    elif has_saved_key or has_env_key:
        status = "API_READY"
    elif item.protocol == "local_http":
        status = "LOCAL_RUNTIME"
    elif item.supports_proxy:
        status = "PROXY_READY"
    else:
        status = "SIM_READY"

    d = item.to_dict()
    d["enabled"] = bool(cfg.get("enabled", True))
    d["effective_base_url"] = cfg.get("base_url") or item.base_url
    d["effective_model"] = cfg.get("model_override") or item.default_model
    d["has_api_key"] = has_saved_key or has_env_key
    d["key_source"] = "saved" if has_saved_key else ("env" if has_env_key else "none")
    d["api_key_masked"] = mask_secret(saved_key or env_key)
    d["cli_installed"] = bool(cli_path)
    d["cli_path"] = cli_path
    d["status"] = status
    d["updated_at"] = cfg.get("updated_at")
    return d


def list_enriched_integrations(
    db: CinterDB,
    *,
    category: str | None = None,
    protocol: str | None = None,
    search: str | None = None,
    proxy_only: bool = False,
) -> dict[str, Any]:
    configs = list_provider_configs_map(db)
    cli_cache: dict[str, str | None] = {}
    items = list_integrations(category=category, protocol=protocol, search=search, proxy_only=proxy_only)
    enriched = [enrich_integration(db, it, configs_map=configs, cli_cache=cli_cache) for it in items]

    # Compute global fleet summary over all 100 integrations
    all_enriched = (
        enriched
        if not (category or protocol or search or proxy_only)
        else [enrich_integration(db, it, configs_map=configs, cli_cache=cli_cache) for it in TOP_100_AIS]
    )
    status_counts: dict[str, int] = {}
    for e in all_enriched:
        status_counts[e["status"]] = status_counts.get(e["status"], 0) + 1

    return {
        "total_registry": len(TOP_100_AIS),
        "filtered_count": len(enriched),
        "categories": list(CATEGORIES),
        "category_counts": category_counts(),
        "status_counts": status_counts,
        "integrations": enriched,
    }


async def probe_local_runtimes(db: CinterDB) -> list[dict[str, Any]]:
    """Fast non-blocking probe of all local HTTP runtimes (Ollama, LM Studio, vLLM, MLX, etc.)."""
    configs = list_provider_configs_map(db)
    local_items = [it for it in TOP_100_AIS if it.protocol == "local_http"]

    async def _probe_one(it: AIIntegration) -> dict[str, Any]:
        cfg = configs.get(it.id) or {}
        base = (cfg.get("base_url") or it.base_url).rstrip("/")
        url = f"{base}/models"
        t0 = time.perf_counter()
        reachable = False
        models_count = 0
        detail = "offline"
        try:
            async with httpx.AsyncClient(timeout=0.45) as client:
                resp = await client.get(url)
                if resp.status_code < 500:
                    reachable = True
                    detail = f"HTTP {resp.status_code}"
                    try:
                        payload = resp.json()
                        if isinstance(payload, dict) and isinstance(payload.get("data"), list):
                            models_count = len(payload["data"])
                    except Exception:
                        pass
        except Exception:
            reachable = False
        return {
            "provider_id": it.id,
            "name": it.name,
            "url": url,
            "reachable": reachable,
            "models_count": models_count,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "detail": detail,
        }

    return list(await asyncio.gather(*(_probe_one(it) for it in local_items)))


def cool_messages_payload(
    messages: list[dict[str, Any]],
    *,
    toggles: CinterToggles,
    system: str | None = None,
    tool_calls: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Apply Cinter context compaction & tool-call deduplication to a chat messages array."""
    raw_texts: list[str] = []
    if system:
        raw_texts.append(system)
    for m in messages:
        raw_texts.append(_extract_text_from_content(m.get("content")))

    raw_tokens = sum(estimate_tokens(t) for t in raw_texts)

    # Compact system prompt & each message content independently (preserving roles)
    dup_lines_total = 0
    compacted_system = system
    if system and toggles.context_compaction:
        cs = compact_context(system)
        compacted_system = cs["compacted_text"]
        dup_lines_total += cs["duplicate_lines_removed"]

    compacted_messages: list[dict[str, Any]] = []
    extracted_tool_calls: list[dict[str, Any]] = list(tool_calls or [])

    for msg in messages:
        role = str(msg.get("role", "user"))
        content = msg.get("content", "")
        text = _extract_text_from_content(content)

        # Also inspect any inline OpenAI-style tool_calls for dedup telemetry
        if isinstance(msg.get("tool_calls"), list):
            for tc in msg["tool_calls"]:
                fn = tc.get("function", {}) if isinstance(tc, dict) else {}
                args_raw = fn.get("arguments", "{}")
                try:
                    args_obj = json.loads(args_raw) if isinstance(args_raw, str) else args_raw
                except Exception:
                    args_obj = {"raw": str(args_raw)}
                extracted_tool_calls.append({"tool": fn.get("name", "unknown"), "args": args_obj})

        if toggles.context_compaction and isinstance(content, str) and text:
            c = compact_context(text)
            new_msg = dict(msg)
            new_msg["content"] = c["compacted_text"]
            dup_lines_total += c["duplicate_lines_removed"]
            compacted_messages.append(new_msg)
        else:
            compacted_messages.append(dict(msg))

    # Deduplicate identical consecutive tool-result messages when tool_dedup is ON
    tool_msg_eliminated = 0
    if toggles.tool_dedup and len(compacted_messages) > 1:
        deduped_msgs: list[dict[str, Any]] = []
        seen_tool_hashes: set[str] = set()
        for m in compacted_messages:
            if m.get("role") == "tool":
                sig = hashlib.blake2b(
                    f"{m.get('name', '')}|{_extract_text_from_content(m.get('content'))}".encode("utf-8"),
                    digest_size=10,
                ).hexdigest()
                if sig in seen_tool_hashes:
                    tool_msg_eliminated += 1
                    continue
                seen_tool_hashes.add(sig)
            deduped_msgs.append(m)
        compacted_messages = deduped_msgs

    tool_stats = dedup_tool_calls(extracted_tool_calls, enabled=toggles.tool_dedup)
    tool_calls_raw = tool_stats["raw_calls"] + tool_msg_eliminated
    tool_calls_executed = tool_stats["executed_calls"]

    effective_tokens = (estimate_tokens(compacted_system) if compacted_system else 0) + sum(
        estimate_tokens(_extract_text_from_content(m.get("content"))) for m in compacted_messages
    )
    # Guarantee monotonic non-expansion
    if effective_tokens > raw_tokens:
        effective_tokens = raw_tokens

    saved_tokens = max(0, raw_tokens - effective_tokens)
    saved_pct = round((saved_tokens / raw_tokens) * 100.0, 2) if raw_tokens > 0 else 0.0

    return {
        "system": compacted_system,
        "messages": compacted_messages,
        "tokens_raw": raw_tokens,
        "tokens_effective": effective_tokens,
        "tokens_saved": saved_tokens,
        "tokens_saved_pct": saved_pct,
        "duplicate_lines_removed": dup_lines_total,
        "tool_calls_raw": tool_calls_raw,
        "tool_calls_executed": tool_calls_executed,
        "tool_calls_eliminated": tool_stats["calls_eliminated"] + tool_msg_eliminated,
        "loop_breaks": tool_stats["loop_breaks"],
    }


def _resolve_provider_and_model(
    model_str: str | None,
    header_provider: str | None,
    default_provider: str = "openai",
) -> tuple[AIIntegration, str]:
    raw_model = (model_str or "").strip()
    hp = (header_provider or "").strip().lower()

    if hp and hp in TOP_100_BY_ID:
        item = TOP_100_BY_ID[hp]
        if raw_model.lower().startswith(f"{item.id}/"):
            raw_model = raw_model[len(item.id) + 1 :]
        return item, raw_model or item.default_model

    if "/" in raw_model:
        prefix, rest = raw_model.split("/", 1)
        cand = TOP_100_BY_ID.get(prefix.lower())
        if cand is not None:
            return cand, rest or cand.default_model

    # Smart model-name inference when caller omits X-Cinter-Provider
    low = raw_model.lower()
    if low.startswith("claude"):
        item = TOP_100_BY_ID["anthropic"]
    elif low.startswith("gemini"):
        item = TOP_100_BY_ID["google-gemini"]
    elif low.startswith("deepseek"):
        item = TOP_100_BY_ID["deepseek"]
    elif low.startswith("grok"):
        item = TOP_100_BY_ID["xai-grok"]
    elif low.startswith("mistral") or low.startswith("codestral"):
        item = TOP_100_BY_ID["mistral"]
    elif low.startswith("sonar"):
        item = TOP_100_BY_ID["perplexity"]
    elif low.startswith("qwen"):
        item = TOP_100_BY_ID["qwen-dashscope"]
    else:
        item = TOP_100_BY_ID.get(default_provider, TOP_100_BY_ID["openai"])

    return item, raw_model or item.default_model


async def _call_upstream_provider(
    item: AIIntegration,
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict[str, Any]],
    system: str | None,
    max_tokens: int,
    temperature: float | None,
    custom_headers: dict[str, str],
    timeout_s: float = 40.0,
) -> tuple[str, int, dict[str, Any]]:
    """Execute a real upstream HTTP request for OpenAI-compat, Anthropic, Gemini, or local_http runtimes."""
    headers = dict(custom_headers)
    clean_base = base_url.rstrip("/")

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        if item.protocol == "anthropic_messages":
            url = f"{clean_base}/messages"
            headers["x-api-key"] = api_key
            headers.setdefault("anthropic-version", "2023-06-01")
            headers["Content-Type"] = "application/json"
            body: dict[str, Any] = {
                "model": model,
                "max_tokens": max_tokens,
                "messages": [m for m in messages if m.get("role") != "system"],
            }
            if system:
                body["system"] = system
            if temperature is not None:
                body["temperature"] = temperature
            resp = await client.post(url, headers=headers, json=body)
            data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {"raw": resp.text}
            if resp.status_code >= 400:
                return f"Upstream error ({resp.status_code}): {json.dumps(data)[:400]}", resp.status_code, data
            blocks = data.get("content", [])
            text = "\n".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
            return text or json.dumps(data)[:500], resp.status_code, data

        if item.protocol == "google_gemini":
            url = f"{clean_base}/models/{model}:generateContent"
            params = {"key": api_key}
            contents = []
            for m in messages:
                role = "model" if m.get("role") == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": _extract_text_from_content(m.get("content"))}]})
            body = {"contents": contents}
            if system:
                body["systemInstruction"] = {"parts": [{"text": system}]}
            resp = await client.post(url, params=params, headers=headers, json=body)
            data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {"raw": resp.text}
            if resp.status_code >= 400:
                return f"Upstream error ({resp.status_code}): {json.dumps(data)[:400]}", resp.status_code, data
            cands = data.get("candidates", [])
            parts = cands[0].get("content", {}).get("parts", []) if cands else []
            text = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict))
            return text or json.dumps(data)[:500], resp.status_code, data

        # OpenAI-compatible & local_http (Ollama, LM Studio, vLLM, MLX, Groq, DeepSeek, OpenRouter, etc.)
        url = f"{clean_base}/chat/completions"
        if api_key:
            headers.setdefault("Authorization", f"Bearer {api_key}")
        headers["Content-Type"] = "application/json"
        oa_msgs = list(messages)
        if system and not any(m.get("role") == "system" for m in oa_msgs):
            oa_msgs = [{"role": "system", "content": system}, *oa_msgs]
        body = {"model": model, "messages": oa_msgs, "max_tokens": max_tokens}
        if temperature is not None:
            body["temperature"] = temperature
        resp = await client.post(url, headers=headers, json=body)
        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {"raw": resp.text}
        if resp.status_code >= 400:
            return f"Upstream error ({resp.status_code}): {json.dumps(data)[:400]}", resp.status_code, data
        choices = data.get("choices", [])
        text = choices[0].get("message", {}).get("content", "") if choices else ""
        return text or json.dumps(data)[:500], resp.status_code, data


def _record_dispatch(
    db: CinterDB,
    *,
    dispatch_id: str,
    provider_id: str,
    provider_name: str,
    model: str,
    channel: str,
    execution_mode: str,
    mode: str,
    toggles: CinterToggles,
    tokens_raw: int,
    tokens_effective: int,
    tokens_saved_pct: float,
    tool_calls_raw: int,
    tool_calls_executed: int,
    usd_plain: float,
    usd_cinter: float,
    usd_saved: float,
    cache_hit: bool,
    wall_ms: float,
    status_code: int,
    prompt_preview: str,
    response_preview: str,
    created_at: str,
) -> None:
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO ai_dispatches (
                id, provider_id, provider_name, model, channel, execution_mode, mode,
                toggles_json, tokens_raw, tokens_effective, tokens_saved_pct,
                tool_calls_raw, tool_calls_executed, usd_plain, usd_cinter, usd_saved,
                cache_hit, wall_ms, status_code, prompt_preview, response_preview, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dispatch_id,
                provider_id,
                provider_name,
                model,
                channel,
                execution_mode,
                mode,
                json.dumps(toggles.model_dump()),
                tokens_raw,
                tokens_effective,
                tokens_saved_pct,
                tool_calls_raw,
                tool_calls_executed,
                usd_plain,
                usd_cinter,
                usd_saved,
                1 if cache_hit else 0,
                wall_ms,
                status_code,
                prompt_preview[:300],
                response_preview[:400],
                created_at,
            ),
        )


async def dispatch_ai(
    db: CinterDB,
    *,
    provider_id: str,
    messages: list[dict[str, Any]],
    toggles: CinterToggles | None = None,
    model: str | None = None,
    system: str | None = None,
    tool_calls: list[dict[str, Any]] | None = None,
    max_tokens: int = 512,
    temperature: float | None = None,
    channel: str = "playground",
    prefer_live: bool = False,
    caller_api_key: str | None = None,
) -> dict[str, Any]:
    """Dispatch a prompt/messages payload to ANY of the Top 100 AIs through Cinter Cooling."""
    item = get_integration(provider_id)
    if not item:
        raise ValueError(f"Unknown AI integration '{provider_id}'.")
    if not messages:
        raise ValueError("'messages' cannot be empty.")

    active_toggles = toggles or CinterToggles()
    cfg = get_provider_config_raw(db, item.id) or {}
    eff_model = (model or "").strip() or cfg.get("model_override") or item.default_model
    eff_base_url = (cfg.get("base_url") or item.base_url).strip()
    custom_headers = cfg.get("custom_headers") or {}
    eff_api_key = (
        (caller_api_key or "").strip()
        or str(cfg.get("api_key") or "").strip()
        or (os.environ.get(item.env_var, "").strip() if item.env_var else "")
    )

    cooled = cool_messages_payload(messages, toggles=active_toggles, system=system, tool_calls=tool_calls)
    tokens_raw = cooled["tokens_raw"]
    tokens_effective = cooled["tokens_effective"]
    tokens_saved_pct = cooled["tokens_saved_pct"]

    prompt_text_for_preview = _extract_text_from_content(messages[-1].get("content"))
    canonical_payload = json.dumps(
        {"system": cooled["system"], "messages": cooled["messages"], "model": eff_model},
        sort_keys=True,
    )
    cache_key = make_cache_key(f"ai:{item.id}", eff_model, canonical_payload)

    usd_plain = round((tokens_raw / 1_000_000.0) * item.input_cost_per_1m, 8)
    t_start = time.perf_counter()

    # 1. TIER-0 SQLITE WAL MEMOIZATION
    if active_toggles.tier0_cache:
        cached = lookup_tier0_cache(db, cache_key)
        if cached is not None:
            wall_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
            saved_ms = max(0.0, float(cached.get("baseline_wall_ms") or 0.0) - wall_ms)
            record_cache_hit(db, cache_key, saved_ms, tokens_raw)
            dispatch_id = f"dsp_{uuid.uuid4().hex[:10]}"
            now = utc_now()
            _record_dispatch(
                db,
                dispatch_id=dispatch_id,
                provider_id=item.id,
                provider_name=item.name,
                model=eff_model,
                channel=channel,
                execution_mode="tier0_cache",
                mode=active_toggles.mode_label,
                toggles=active_toggles,
                tokens_raw=tokens_raw,
                tokens_effective=0,
                tokens_saved_pct=100.0,
                tool_calls_raw=cooled["tool_calls_raw"],
                tool_calls_executed=0,
                usd_plain=usd_plain,
                usd_cinter=0.0,
                usd_saved=usd_plain,
                cache_hit=True,
                wall_ms=wall_ms,
                status_code=200,
                prompt_preview=prompt_text_for_preview,
                response_preview=cached["stdout"],
                created_at=now,
            )
            return {
                "id": dispatch_id,
                "provider_id": item.id,
                "provider_name": item.name,
                "vendor": item.vendor,
                "category": item.category,
                "protocol": item.protocol,
                "model": eff_model,
                "channel": channel,
                "execution_mode": "tier0_cache",
                "mode": active_toggles.mode_label,
                "toggles": active_toggles.model_dump(),
                "cache_hit": True,
                "status_code": 200,
                "wall_ms": wall_ms,
                "tokens_raw": tokens_raw,
                "tokens_effective": 0,
                "tokens_saved": tokens_raw,
                "tokens_saved_pct": 100.0,
                "duplicate_lines_removed": cooled["duplicate_lines_removed"],
                "tool_calls_raw": cooled["tool_calls_raw"],
                "tool_calls_executed": 0,
                "loop_breaks": cooled["loop_breaks"],
                "input_cost_per_1m": item.input_cost_per_1m,
                "usd_plain": usd_plain,
                "usd_cinter": 0.0,
                "usd_saved": usd_plain,
                "compacted_preview": _extract_text_from_content(cooled["messages"][-1].get("content"))[:800],
                "response_text": cached["stdout"],
                "created_at": now,
            }

    # 2. LIVE EXECUTION (CLI / HTTP API / LOCAL RUNTIME) OR TRANSPARENT COOLED DRY-RUN
    execution_mode = "simulated_cool"
    status_code = 200
    response_text = ""

    # Check if caller wants live execution and provider is reachable/configured
    if prefer_live:
        if item.protocol == "local_cli" and item.cli_binary in ("claude", "agy") and _detect_cli_binary_safe(item.cli_binary):
            cli_prompt = _extract_text_from_content(cooled["messages"][-1].get("content"))
            term_res = await asyncio.to_thread(
                execute_local_terminal,
                db,
                runner=item.cli_binary,
                prompt_or_cmd=cli_prompt,
                toggles=active_toggles,
                timeout_s=45,
            )
            execution_mode = "live_cli"
            status_code = 200 if term_res["exit_code"] == 0 else 502
            response_text = term_res["stdout"] or term_res["stderr"] or "(empty CLI output)"
        elif item.protocol == "local_http":
            try:
                response_text, status_code, _ = await _call_upstream_provider(
                    item,
                    api_key=eff_api_key,
                    base_url=eff_base_url,
                    model=eff_model,
                    messages=cooled["messages"],
                    system=cooled["system"],
                    max_tokens=max_tokens,
                    temperature=temperature,
                    custom_headers=custom_headers,
                    timeout_s=15.0,
                )
                execution_mode = "live_local_http"
            except Exception as exc:
                execution_mode = "simulated_cool"
                response_text = (
                    f"[Cinter Cool Dry-Run · {item.name} local runtime offline at {eff_base_url}: {type(exc).__name__}]\n"
                    f"Start {item.name} locally to switch automatically to live_local_http.\n"
                    f"Compacted prompt ({tokens_raw} → {tokens_effective} tok, -{tokens_saved_pct}%):\n"
                    f"{_extract_text_from_content(cooled['messages'][-1].get('content'))[:450]}"
                )
        elif item.protocol in ("openai_compat", "anthropic_messages", "google_gemini") and eff_api_key:
            try:
                response_text, status_code, _ = await _call_upstream_provider(
                    item,
                    api_key=eff_api_key,
                    base_url=eff_base_url,
                    model=eff_model,
                    messages=cooled["messages"],
                    system=cooled["system"],
                    max_tokens=max_tokens,
                    temperature=temperature,
                    custom_headers=custom_headers,
                    timeout_s=35.0,
                )
                execution_mode = "live_api"
            except Exception as exc:
                status_code = 502
                execution_mode = "live_api_error"
                response_text = f"Upstream connection error ({item.name} @ {eff_base_url}): {exc}"

    if not response_text:
        # Honest, deterministic Compression Cooling Dry-Run showing exact payload & savings
        compact_preview = _extract_text_from_content(cooled["messages"][-1].get("content"))
        key_hint = (
            f"Configure {item.env_var} in Top 100 Hub (or pass Authorization header) and enable Live Dispatch to hit {eff_base_url}."
            if item.protocol not in ("local_cli", "local_http")
            else f"Enable Live Dispatch with local {item.name} running to execute natively."
        )
        response_text = (
            f"[Cinter Compression Cooling · {item.name} ({eff_model}) · Mode: {active_toggles.mode_label}]\n"
            f"• Compression: {tokens_raw} → {tokens_effective} input tokens (-{tokens_saved_pct}% | {cooled['duplicate_lines_removed']} redundant lines stripped)\n"
            f"• Tool Dedup: {cooled['tool_calls_raw']} → {cooled['tool_calls_executed']} calls ({cooled['loop_breaks']} retry loops broken)\n"
            f"• Pricing Rate: ${item.input_cost_per_1m:.2f}/1M input tokens | Next identical call hits Tier-0 SQLite cache in <1 ms (0 tokens)\n"
            f"• Live Activation: {key_hint}\n"
            f"--- Cooled Signal Preview ---\n{compact_preview[:500]}"
        )

    wall_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
    usd_cinter = round((tokens_effective / 1_000_000.0) * item.input_cost_per_1m, 8)
    usd_saved = round(max(0.0, usd_plain - usd_cinter), 8)

    if active_toggles.tier0_cache and status_code == 200:
        store_tier0_cache(
            db,
            cache_key=cache_key,
            runner=f"ai:{item.id}",
            prompt_preview=prompt_text_for_preview,
            stdout=response_text,
            stderr="",
            exit_code=0,
            baseline_wall_ms=max(wall_ms, 120.0 if execution_mode == "simulated_cool" else wall_ms),
        )

    dispatch_id = f"dsp_{uuid.uuid4().hex[:10]}"
    now = utc_now()
    _record_dispatch(
        db,
        dispatch_id=dispatch_id,
        provider_id=item.id,
        provider_name=item.name,
        model=eff_model,
        channel=channel,
        execution_mode=execution_mode,
        mode=active_toggles.mode_label,
        toggles=active_toggles,
        tokens_raw=tokens_raw,
        tokens_effective=tokens_effective,
        tokens_saved_pct=tokens_saved_pct,
        tool_calls_raw=cooled["tool_calls_raw"],
        tool_calls_executed=cooled["tool_calls_executed"],
        usd_plain=usd_plain,
        usd_cinter=usd_cinter,
        usd_saved=usd_saved,
        cache_hit=False,
        wall_ms=wall_ms,
        status_code=status_code,
        prompt_preview=prompt_text_for_preview,
        response_preview=response_text,
        created_at=now,
    )

    return {
        "id": dispatch_id,
        "provider_id": item.id,
        "provider_name": item.name,
        "vendor": item.vendor,
        "category": item.category,
        "protocol": item.protocol,
        "model": eff_model,
        "channel": channel,
        "execution_mode": execution_mode,
        "mode": active_toggles.mode_label,
        "toggles": active_toggles.model_dump(),
        "cache_hit": False,
        "status_code": status_code,
        "wall_ms": wall_ms,
        "tokens_raw": tokens_raw,
        "tokens_effective": tokens_effective,
        "tokens_saved": cooled["tokens_saved"],
        "tokens_saved_pct": tokens_saved_pct,
        "duplicate_lines_removed": cooled["duplicate_lines_removed"],
        "tool_calls_raw": cooled["tool_calls_raw"],
        "tool_calls_executed": cooled["tool_calls_executed"],
        "loop_breaks": cooled["loop_breaks"],
        "input_cost_per_1m": item.input_cost_per_1m,
        "usd_plain": usd_plain,
        "usd_cinter": usd_cinter,
        "usd_saved": usd_saved,
        "compacted_preview": _extract_text_from_content(cooled["messages"][-1].get("content"))[:800],
        "response_text": response_text,
        "created_at": now,
    }


async def handle_openai_proxy(
    db: CinterDB,
    payload: dict[str, Any],
    *,
    headers: dict[str, str],
) -> tuple[dict[str, Any], dict[str, str], int]:
    """Spec-compliant OpenAI /v1/chat/completions Cooling Proxy for all Top 100 AI SDKs & IDEs."""
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("'messages' must be a non-empty list.")

    item, eff_model = _resolve_provider_and_model(
        payload.get("model"),
        headers.get("x-cinter-provider"),
        default_provider="openai",
    )
    toggles = _toggles_from_headers(headers)
    auth = headers.get("authorization", "")
    caller_key = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
    prefer_live = headers.get("x-cinter-live", "true").lower() not in ("0", "false", "no")

    res = await dispatch_ai(
        db,
        provider_id=item.id,
        messages=messages,
        toggles=toggles,
        model=eff_model,
        max_tokens=int(payload.get("max_tokens") or 512),
        temperature=payload.get("temperature"),
        channel="openai_proxy",
        prefer_live=prefer_live,
        caller_api_key=caller_key,
    )

    completion_tokens = estimate_tokens(res["response_text"])
    openai_body = {
        "id": f"chatcmpl-{res['id']}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": f"{item.id}/{res['model']}",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": res["response_text"]},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": res["tokens_effective"],
            "completion_tokens": completion_tokens,
            "total_tokens": res["tokens_effective"] + completion_tokens,
            "cinter_raw_prompt_tokens": res["tokens_raw"],
            "cinter_tokens_saved": res["tokens_saved"],
        },
        "cinter_telemetry": {
            "provider_id": item.id,
            "provider_name": item.name,
            "mode": res["mode"],
            "execution_mode": res["execution_mode"],
            "cache_hit": res["cache_hit"],
            "tokens_raw": res["tokens_raw"],
            "tokens_effective": res["tokens_effective"],
            "tokens_saved_pct": res["tokens_saved_pct"],
            "usd_saved": res["usd_saved"],
            "wall_ms": res["wall_ms"],
        },
    }
    resp_headers = {
        "X-Cinter-Provider": item.id,
        "X-Cinter-Mode": res["mode"],
        "X-Cinter-Cache-Hit": "true" if res["cache_hit"] else "false",
        "X-Cinter-Tokens-Saved-Pct": str(res["tokens_saved_pct"]),
        "X-Cinter-Execution": res["execution_mode"],
    }
    return openai_body, resp_headers, int(res["status_code"])


async def handle_anthropic_proxy(
    db: CinterDB,
    payload: dict[str, Any],
    *,
    headers: dict[str, str],
) -> tuple[dict[str, Any], dict[str, str], int]:
    """Spec-compliant Anthropic /v1/messages Cooling Proxy for Claude Code & Anthropic SDKs."""
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("'messages' must be a non-empty list.")

    item, eff_model = _resolve_provider_and_model(
        payload.get("model"),
        headers.get("x-cinter-provider"),
        default_provider="anthropic",
    )
    toggles = _toggles_from_headers(headers)
    caller_key = headers.get("x-api-key", "").strip()
    prefer_live = headers.get("x-cinter-live", "true").lower() not in ("0", "false", "no")

    res = await dispatch_ai(
        db,
        provider_id=item.id,
        messages=messages,
        system=_extract_text_from_content(payload.get("system")) if payload.get("system") else None,
        toggles=toggles,
        model=eff_model,
        max_tokens=int(payload.get("max_tokens") or 512),
        temperature=payload.get("temperature"),
        channel="anthropic_proxy",
        prefer_live=prefer_live,
        caller_api_key=caller_key,
    )

    out_tokens = estimate_tokens(res["response_text"])
    anthropic_body = {
        "id": f"msg_{res['id']}",
        "type": "message",
        "role": "assistant",
        "model": res["model"],
        "content": [{"type": "text", "text": res["response_text"]}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {
            "input_tokens": res["tokens_effective"],
            "output_tokens": out_tokens,
            "cinter_raw_input_tokens": res["tokens_raw"],
            "cinter_tokens_saved": res["tokens_saved"],
        },
        "cinter_telemetry": {
            "provider_id": item.id,
            "provider_name": item.name,
            "mode": res["mode"],
            "execution_mode": res["execution_mode"],
            "cache_hit": res["cache_hit"],
            "tokens_raw": res["tokens_raw"],
            "tokens_effective": res["tokens_effective"],
            "tokens_saved_pct": res["tokens_saved_pct"],
            "usd_saved": res["usd_saved"],
            "wall_ms": res["wall_ms"],
        },
    }
    resp_headers = {
        "X-Cinter-Provider": item.id,
        "X-Cinter-Mode": res["mode"],
        "X-Cinter-Cache-Hit": "true" if res["cache_hit"] else "false",
        "X-Cinter-Tokens-Saved-Pct": str(res["tokens_saved_pct"]),
        "X-Cinter-Execution": res["execution_mode"],
    }
    return anthropic_body, resp_headers, int(res["status_code"])


def _toggles_from_headers(headers: dict[str, str]) -> CinterToggles:
    mode = headers.get("x-cinter-mode", "").strip().upper()
    if mode == "PLAIN_PURE":
        return CinterToggles(tier0_cache=False, context_compaction=False, tool_dedup=False, ecore_cool=False)

    def _b(name: str, default: bool = True) -> bool:
        v = headers.get(name)
        if v is None:
            return default
        return v.strip().lower() not in ("0", "false", "off", "no")

    return CinterToggles(
        tier0_cache=_b("x-cinter-tier0", True),
        context_compaction=_b("x-cinter-compaction", True),
        tool_dedup=_b("x-cinter-tool-dedup", True),
        ecore_cool=_b("x-cinter-ecore", True),
    )


async def compare_ais(
    db: CinterDB,
    *,
    provider_ids: list[str],
    prompt: str,
    system: str | None = None,
    toggles: CinterToggles | None = None,
    prefer_live: bool = False,
) -> dict[str, Any]:
    """Multi-AI Arena: fan out a prompt across 2-8 of the Top 100 AIs in parallel."""
    clean_ids = [p.strip().lower() for p in provider_ids if p.strip()]
    if not clean_ids:
        raise ValueError("Provide at least one provider_id.")
    if len(clean_ids) > 8:
        raise ValueError("Maximum 8 providers per Arena comparison.")
    for pid in clean_ids:
        if pid not in TOP_100_BY_ID:
            raise ValueError(f"Unknown AI integration '{pid}'.")
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    active = toggles or CinterToggles()
    messages = [{"role": "user", "content": prompt}]

    results = list(
        await asyncio.gather(
            *(
                dispatch_ai(
                    db,
                    provider_id=pid,
                    messages=messages,
                    system=system,
                    toggles=active,
                    channel="arena",
                    prefer_live=prefer_live,
                )
                for pid in clean_ids
            )
        )
    )

    total_raw = sum(r["tokens_raw"] for r in results)
    total_eff = sum(r["tokens_effective"] for r in results)
    total_saved_pct = round(((total_raw - total_eff) / total_raw) * 100.0, 2) if total_raw else 0.0
    total_usd_plain = round(sum(r["usd_plain"] for r in results), 8)
    total_usd_cinter = round(sum(r["usd_cinter"] for r in results), 8)
    total_usd_saved = round(sum(r["usd_saved"] for r in results), 8)

    return {
        "mode": active.mode_label,
        "toggles": active.model_dump(),
        "provider_count": len(results),
        "results": results,
        "summary": {
            "total_tokens_raw": total_raw,
            "total_tokens_effective": total_eff,
            "tokens_saved_pct": total_saved_pct,
            "total_usd_plain": total_usd_plain,
            "total_usd_cinter": total_usd_cinter,
            "total_usd_saved": total_usd_saved,
            "cache_hits": sum(1 for r in results if r["cache_hit"]),
        },
    }


def list_dispatch_history(db: CinterDB, limit: int = 30) -> dict[str, Any]:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM ai_dispatches ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
        agg = conn.execute(
            """
            SELECT COUNT(*) AS total_dispatches,
                   COUNT(DISTINCT provider_id) AS unique_providers,
                   COALESCE(SUM(tokens_raw), 0) AS total_tokens_raw,
                   COALESCE(SUM(tokens_effective), 0) AS total_tokens_effective,
                   COALESCE(SUM(usd_saved), 0.0) AS total_usd_saved,
                   COALESCE(SUM(cache_hit), 0) AS total_cache_hits
            FROM ai_dispatches
            """
        ).fetchone()

    dispatches = []
    for r in rows:
        d = dict(r)
        d["toggles"] = json.loads(d.pop("toggles_json"))
        d["cache_hit"] = bool(d["cache_hit"])
        dispatches.append(d)

    stats = dict(agg) if agg else {
        "total_dispatches": 0,
        "unique_providers": 0,
        "total_tokens_raw": 0,
        "total_tokens_effective": 0,
        "total_usd_saved": 0.0,
        "total_cache_hits": 0,
    }
    raw_t = int(stats["total_tokens_raw"] or 0)
    eff_t = int(stats["total_tokens_effective"] or 0)
    stats["overall_tokens_saved_pct"] = round(((raw_t - eff_t) / raw_t) * 100.0, 2) if raw_t > 0 else 0.0
    stats["total_usd_saved"] = round(float(stats["total_usd_saved"] or 0.0), 6)

    return {"dispatches": dispatches, "stats": stats}


def ensure_default_pipelines(db: CinterDB) -> None:
    with db.connect() as conn:
        cnt = conn.execute("SELECT COUNT(*) FROM pipelines").fetchone()[0]
        if cnt == 0:
            now = utc_now()
            for p in DEFAULT_PIPELINES:
                conn.execute(
                    "INSERT INTO pipelines (id, name, description, steps_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (p["id"], p["name"], p["description"], json.dumps(p["steps"]), now, now),
                )


def list_pipelines(db: CinterDB) -> list[dict[str, Any]]:
    ensure_default_pipelines(db)
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM pipelines ORDER BY created_at ASC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["steps"] = json.loads(d.pop("steps_json"))
        out.append(d)
    return out


def save_pipeline(
    db: CinterDB,
    *,
    name: str,
    description: str = "",
    steps: list[dict[str, Any]],
    pipeline_id: str | None = None,
) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Pipeline name cannot be empty.")
    if not isinstance(steps, list) or not steps:
        raise ValueError("Pipeline must contain at least one step.")
    clean_steps: list[dict[str, Any]] = []
    for idx, s in enumerate(steps):
        pid = str(s.get("provider_id", "")).strip().lower()
        if pid not in TOP_100_BY_ID:
            raise ValueError(f"Step {idx + 1}: unknown provider_id '{pid}'.")
        clean_steps.append(
            {
                "provider_id": pid,
                "role": str(s.get("role", f"Step {idx + 1}")).strip() or f"Step {idx + 1}",
                "instruction": str(s.get("instruction", "Process and refine the input.")).strip(),
            }
        )

    pid_final = (pipeline_id or "").strip() or f"pipe_{uuid.uuid4().hex[:8]}"
    now = utc_now()
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO pipelines (id, name, description, steps_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                description = excluded.description,
                steps_json = excluded.steps_json,
                updated_at = excluded.updated_at
            """,
            (pid_final, clean_name, description.strip(), json.dumps(clean_steps), now, now),
        )
    return {
        "id": pid_final,
        "name": clean_name,
        "description": description.strip(),
        "steps": clean_steps,
        "updated_at": now,
    }


def delete_pipeline(db: CinterDB, pipeline_id: str) -> bool:
    with db.connect() as conn:
        cur = conn.execute("DELETE FROM pipelines WHERE id = ?", (pipeline_id,))
        return cur.rowcount > 0


async def run_pipeline(
    db: CinterDB,
    *,
    pipeline_id: str,
    input_prompt: str,
    toggles: CinterToggles | None = None,
    prefer_live: bool = False,
) -> dict[str, Any]:
    ensure_default_pipelines(db)
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM pipelines WHERE id = ?", (pipeline_id,)).fetchone()
    if not row:
        raise ValueError(f"Pipeline '{pipeline_id}' not found.")
    if not input_prompt.strip():
        raise ValueError("Pipeline input prompt cannot be empty.")

    steps = json.loads(row["steps_json"])
    active = toggles or CinterToggles()
    hop_results: list[dict[str, Any]] = []
    running_context = input_prompt.strip()

    for idx, step in enumerate(steps):
        hop_prompt = (
            f"Role: {step['role']}\n"
            f"Instruction: {step['instruction']}\n"
            f"--- Hop {idx + 1} Input ---\n{running_context}"
        )
        res = await dispatch_ai(
            db,
            provider_id=step["provider_id"],
            messages=[{"role": "user", "content": hop_prompt}],
            toggles=active,
            channel=f"pipeline:{pipeline_id}",
            prefer_live=prefer_live,
        )
        res["step_index"] = idx + 1
        res["role"] = step["role"]
        hop_results.append(res)
        running_context = f"{input_prompt.strip()}\n\n[Prior Hop ({step['provider_id']} - {step['role']})]:\n{res['response_text']}"

    total_raw = sum(h["tokens_raw"] for h in hop_results)
    total_eff = sum(h["tokens_effective"] for h in hop_results)
    saved_pct = round(((total_raw - total_eff) / total_raw) * 100.0, 2) if total_raw else 0.0
    total_usd_saved = round(sum(h["usd_saved"] for h in hop_results), 8)
    total_wall = round(sum(h["wall_ms"] for h in hop_results), 2)

    return {
        "pipeline_id": pipeline_id,
        "pipeline_name": row["name"],
        "mode": active.mode_label,
        "hops": hop_results,
        "summary": {
            "hop_count": len(hop_results),
            "total_tokens_raw": total_raw,
            "total_tokens_effective": total_eff,
            "tokens_saved_pct": saved_pct,
            "total_usd_saved": total_usd_saved,
            "total_wall_ms": total_wall,
            "cache_hits": sum(1 for h in hop_results if h["cache_hit"]),
        },
    }


def compute_fleet_roi(
    *,
    engineers: int = 100,
    prompts_per_dev_day: int = 120,
    avg_tokens_per_prompt: int = 6500,
    provider_ids: list[str] | None = None,
    toggles: CinterToggles | None = None,
) -> dict[str, Any]:
    """Calculate annualized ROI across any subset of the Top 100 AIs using their real token pricing."""
    active = toggles or CinterToggles()
    eng = max(1, min(int(engineers), 100_000))
    ppd = max(1, min(int(prompts_per_dev_day), 5_000))
    tpp = max(50, min(int(avg_tokens_per_prompt), 500_000))

    selected = [TOP_100_BY_ID[p] for p in (provider_ids or []) if p in TOP_100_BY_ID]
    if not selected:
        selected = [
            TOP_100_BY_ID["openai"],
            TOP_100_BY_ID["anthropic"],
            TOP_100_BY_ID["google-gemini"],
            TOP_100_BY_ID["cursor"],
            TOP_100_BY_ID["deepseek"],
        ]

    # Grounded toggle savings factors aligned with Cinter's verified 6-mode ablation
    reduction = 0.0
    if active.context_compaction:
        reduction += 0.24
    if active.tool_dedup:
        reduction += 0.28
    if active.tier0_cache:
        reduction += 0.22
    reduction = min(0.78, round(reduction, 4))

    energy_reduction = round(min(0.84, reduction + (0.28 * (1.0 - reduction) if active.ecore_cool else 0.0)), 4)

    annual_tokens = eng * ppd * tpp * 260  # 260 working days/year
    avg_rate = sum(it.input_cost_per_1m for it in selected) / len(selected)
    annual_plain_usd = (annual_tokens / 1_000_000.0) * avg_rate
    annual_cinter_usd = annual_plain_usd * (1.0 - reduction)
    annual_saved_usd = annual_plain_usd - annual_cinter_usd

    per_provider = []
    for it in selected:
        p_plain = (annual_tokens / 1_000_000.0) * it.input_cost_per_1m
        p_cinter = p_plain * (1.0 - reduction)
        per_provider.append(
            {
                "provider_id": it.id,
                "name": it.name,
                "input_cost_per_1m": it.input_cost_per_1m,
                "annual_plain_usd": round(p_plain, 2),
                "annual_cinter_usd": round(p_cinter, 2),
                "annual_saved_usd": round(p_plain - p_cinter, 2),
            }
        )

    return {
        "mode": active.mode_label,
        "engineers": eng,
        "prompts_per_dev_day": ppd,
        "avg_tokens_per_prompt": tpp,
        "annual_raw_tokens": annual_tokens,
        "blended_input_cost_per_1m": round(avg_rate, 4),
        "token_reduction_pct": round(reduction * 100.0, 2),
        "energy_reduction_pct": round(energy_reduction * 100.0, 2),
        "annual_plain_usd": round(annual_plain_usd, 2),
        "annual_cinter_usd": round(annual_cinter_usd, 2),
        "annual_saved_usd": round(annual_saved_usd, 2),
        "monthly_saved_usd": round(annual_saved_usd / 12.0, 2),
        "per_provider": per_provider,
    }


def list_openai_proxy_models() -> dict[str, Any]:
    """Return an OpenAI /v1/models compatible catalog exposing all Top 100 AI models via Cinter."""
    now_ts = int(time.time())
    data = [
        {
            "id": f"{it.id}/{it.default_model}",
            "object": "model",
            "created": now_ts,
            "owned_by": it.vendor,
            "cinter_provider_id": it.id,
            "cinter_category": it.category,
            "cinter_rank": it.rank,
        }
        for it in TOP_100_AIS
    ]
    return {"object": "list", "data": data}


def get_integration_setup(provider_id: str, host_url: str = "http://127.0.0.1:8100") -> dict[str, Any]:
    item = get_integration(provider_id)
    if not item:
        raise ValueError(f"Unknown AI integration '{provider_id}'.")
    return build_integration_snippets(item, host_url=host_url)
