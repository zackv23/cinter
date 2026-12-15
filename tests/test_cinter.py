"""Comprehensive unit, integration, fuzz, timeout, and concurrency tests for Cinter (WZV)."""

from __future__ import annotations

import concurrent.futures
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from starlette.testclient import TestClient

from cinter.app import create_app
from cinter.benchmark import run_paired_benchmark
from cinter.compression import CinterToggles, compact_context, dedup_tool_calls
from cinter.db import CinterDB
from cinter.terminal import build_argv, execute_local_terminal


class TestCinterComprehensive(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_cinter.db"
        self.app = create_app(db_path=self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    # --- 1. COMPRESSION & CODE SAFETY ---
    def test_01_context_compaction_reduces_duplicate_rot(self) -> None:
        bloated = "\n".join(
            [
                "========================================",
                "INFO: boot shard 1",
                "WARN: retrying pool check",
                "WARN: retrying pool check",
                "WARN: retrying pool check",
                "WARN: retrying pool check",
                "----------------------------------------",
                "OK: shard 1 ready",
            ]
        )
        res = compact_context(bloated)
        self.assertGreater(res["tokens_saved_pct"], 30.0)
        self.assertGreaterEqual(res["duplicate_lines_removed"], 4)
        self.assertIn("OK: shard 1 ready", res["compacted_text"])

    def test_02_compaction_preserves_fenced_code_verbatim(self) -> None:
        payload = (
            "WARN: repeated header log line for testing compaction\n" * 6
            + "```python\ndef foo(x):\n    if x:\n        return 1\n    return 1\n```\n"
            + "WARN: repeated header log line for testing compaction\n" * 4
        )
        res = compact_context(payload)
        self.assertGreater(res["tokens_saved_pct"], 25.0)
        # Both indented 'return 1' lines inside fenced block MUST survive verbatim
        self.assertEqual(res["compacted_text"].count("return 1"), 2)
        self.assertIn("    if x:\n        return 1", res["compacted_text"])

    def test_03_compaction_preserves_structural_json_braces(self) -> None:
        payload = (
            "INFO: duplicate status line alpha beta gamma\n" * 8
            + "{\n  \"a\": {\n    \"b\": 1\n  },\n  \"c\": {\n    \"d\": 2\n  }\n}\n"
        )
        res = compact_context(payload)
        self.assertEqual(res["compacted_text"].count("}"), 3)
        self.assertEqual(res["compacted_text"].count("{"), 3)

    def test_04_compaction_monotonic_non_expansion_on_tiny_inputs(self) -> None:
        for tiny in ["", "   ", "--version", "hello\nhello", "a\nb\na"]:
            res = compact_context(tiny)
            self.assertLessEqual(res["compacted_tokens"], res["raw_tokens"])
            self.assertGreaterEqual(res["tokens_saved_pct"], 0.0)

    def test_05_tool_dedup_and_loop_breaker_preserves_writes(self) -> None:
        calls = [
            {"tool": "read_file", "args": {"path": "/a.py"}},
            {"tool": "read_file", "args": {"path": "/a.py"}},
            {"tool": "read_file", "args": {"path": "/a.py"}},
            {"tool": "run_command", "args": {"cmd": "flaky"}},
            {"tool": "run_command", "args": {"cmd": "flaky"}},
            {"tool": "run_command", "args": {"cmd": "flaky"}},
            {"tool": "run_command", "args": {"cmd": "flaky"}},
            {"tool": "edit_file", "args": {"path": "/a.py", "line": 1}},
            {"tool": "edit_file", "args": {"path": "/b.py", "line": 2}},
        ]
        plain = dedup_tool_calls(calls, enabled=False)
        self.assertEqual(plain["executed_calls"], 9)
        self.assertEqual(plain["calls_eliminated"], 0)

        cool = dedup_tool_calls(calls, enabled=True)
        self.assertEqual(cool["executed_calls"], 5)
        self.assertEqual(cool["loop_breaks"], 2)
        self.assertEqual([c["tool"] for c in cool["kept"]].count("edit_file"), 2)

    def test_06_toggle_mode_labels(self) -> None:
        self.assertEqual(CinterToggles(tier0_cache=False, context_compaction=False, tool_dedup=False, ecore_cool=False).mode_label, "PLAIN_PURE")
        self.assertEqual(CinterToggles().mode_label, "CINTER_FULL")
        self.assertEqual(CinterToggles(tier0_cache=False).mode_label, "CINTER_CUSTOM")

    # --- 2. BRANDING, HEALTH & ASSETS ---
    def test_07_health_ui_brand_assets_and_zero_orange(self) -> None:
        r_index = self.client.get("/")
        self.assertEqual(r_index.status_code, 200)
        self.assertIn("CINTER", r_index.text)
        self.assertIn("Compression Cooling Technology", r_index.text)
        self.assertIn("#0088FF", r_index.text)
        # Ensure zero orange brand colors crept into CSS
        for banned_orange in ("#ff6", "#ff7", "#f97", "#ff8c", "orange"):
            self.assertNotIn(banned_orange, r_index.text.lower())

        r_svg = self.client.get("/assets/cinter_logo.svg")
        self.assertEqual(r_svg.status_code, 200)
        self.assertIn("image/svg+xml", r_svg.headers["content-type"])

        r_jpg = self.client.get("/assets/cinter_logo.jpg")
        self.assertEqual(r_jpg.status_code, 200)
        self.assertGreater(len(r_jpg.content), 10_000)

        r_brochure = self.client.get("/brochure")
        self.assertEqual(r_brochure.status_code, 200)
        self.assertIn("Verified 6-Mode Ablation Matrix", r_brochure.text)
        self.assertIn("$20,334.24/yr", r_brochure.text)

        r_verify = self.client.get("/verify")
        self.assertEqual(r_verify.status_code, 200)
        self.assertIn("$5 / mo Consumer Tier", r_verify.text)
        self.assertIn("Top 10 Local AI Models", r_verify.text)
        self.assertIn("iPhone 18 Pro Max", r_verify.text)
        self.assertIn("iPhone 18 Fold", r_verify.text)
        for banned_orange in ("#ff6", "#ff7", "#f97", "#ff8c", "orange"):
            self.assertNotIn(banned_orange, r_verify.text.lower())

        r_pdf = self.client.get("/brochure.pdf")
        self.assertEqual(r_pdf.status_code, 200)
        self.assertIn("application/pdf", r_pdf.headers["content-type"])
        self.assertTrue(r_pdf.content.startswith(b"%PDF-"))

        r_health = self.client.get("/api/health")
        self.assertEqual(r_health.status_code, 200)
        data = r_health.json()
        self.assertTrue(data["runners"]["agy"]["available"])
        self.assertTrue(data["runners"]["claude"]["available"])
        self.assertTrue(data["runners"]["shell"]["available"])

    # --- 3. PAIRED A/B BENCHMARK & 6-MODE ABLATION ---
    def test_08_ablation_suite_proves_every_toggle_attribution(self) -> None:
        r = self.client.post("/api/benchmarks/ablation")
        self.assertEqual(r.status_code, 200)
        runs = r.json()["runs"]
        self.assertEqual(len(runs), 6)

        plain, tier0, comp, dedup, ecore, full = runs

        # 1. Plain control must be exact 0.0% across all savings
        self.assertEqual(plain["mode"], "PLAIN_PURE")
        self.assertEqual(plain["tokens_saved_pct"], 0.0)
        self.assertEqual(plain["tool_calls_saved_pct"], 0.0)
        self.assertEqual(plain["energy_saved_pct"], 0.0)
        self.assertEqual(plain["speedup_x"], 1.0)

        # 2. Each individual toggle strictly improves its target metric
        self.assertGreater(tier0["tool_calls_saved_pct"], 10.0)
        self.assertGreater(tier0["speedup_x"], 1.4)
        self.assertGreater(comp["tokens_saved_pct"], 10.0)
        self.assertGreater(dedup["tool_calls_saved_pct"], 45.0)
        self.assertGreater(dedup["tokens_saved_pct"], 50.0)
        self.assertGreater(ecore["energy_saved_pct"], 25.0)
        self.assertEqual(ecore["tokens_saved_pct"], 0.0)

        # 3. Cinter Full strictly outperforms every single-toggle run
        self.assertEqual(full["mode"], "CINTER_FULL")
        for single in (tier0, comp, dedup, ecore):
            self.assertGreater(full["energy_saved_pct"], single["energy_saved_pct"])
            self.assertGreaterEqual(full["tokens_saved_pct"], single["tokens_saved_pct"])

    def test_09_vc_markdown_and_json_report_exports(self) -> None:
        self.client.post("/api/benchmarks/run", json={"toggles": CinterToggles().model_dump()})
        r_md = self.client.get("/api/benchmarks/report.md")
        self.assertEqual(r_md.status_code, 200)
        self.assertIn("Cinter (WZV) — Compression Cooling Technology Baseline Report", r_md.text)
        self.assertIn("6-Mode Ablation Matrix", r_md.text)
        self.assertIn("Plain / Pure (ALL OFF)", r_md.text)
        self.assertIn("Cinter Full (ALL ON)", r_md.text)

        r_json = self.client.get("/api/benchmarks/report.json")
        self.assertEqual(r_json.status_code, 200)
        self.assertEqual(r_json.json()["mode"], "CINTER_FULL")

    # --- 4. LOCAL TERMINAL (`claude`, `agy`, `shell`) & CACHE ---
    def test_10_argv_builder_routes_subcommands_and_ecore_nice(self) -> None:
        full = CinterToggles()
        plain = CinterToggles(tier0_cache=False, context_compaction=False, tool_dedup=False, ecore_cool=False)

        argv_agy_sub = build_argv("agy", "models", plain)
        self.assertNotIn("-p", argv_agy_sub)
        self.assertEqual(argv_agy_sub[-1], "models")

        argv_agy_prompt = build_argv("agy", "explain compression cooling", plain)
        self.assertIn("-p", argv_agy_prompt)

        argv_claude_prompt = build_argv("claude", "hello world", full)
        self.assertEqual(argv_claude_prompt[:3], ["/usr/bin/nice", "-n", "10"])
        self.assertIn("-p", argv_claude_prompt)

    def test_11_local_terminal_claude_agy_and_measured_tier0_cache(self) -> None:
        r_cl = self.client.post(
            "/api/terminal/exec",
            json={"runner": "claude", "input": "--version", "toggles": CinterToggles().model_dump()},
        )
        self.assertEqual(r_cl.status_code, 200)
        cl = r_cl.json()
        self.assertEqual(cl["exit_code"], 0)
        self.assertFalse(cl["cache_hit"])
        self.assertIn("Claude", cl["stdout"])

        r_cl2 = self.client.post(
            "/api/terminal/exec",
            json={"runner": "claude", "input": "--version", "toggles": CinterToggles().model_dump()},
        )
        cl2 = r_cl2.json()
        self.assertTrue(cl2["cache_hit"])
        self.assertEqual(cl2["tokens_effective"], 0)
        self.assertLess(cl2["wall_ms"], 25.0)

        r_agy = self.client.post(
            "/api/terminal/exec",
            json={"runner": "agy", "input": "--version", "toggles": CinterToggles().model_dump()},
        )
        self.assertEqual(r_agy.status_code, 200)
        self.assertEqual(r_agy.json()["exit_code"], 0)

        hist = self.client.get("/api/terminal/history?limit=10").json()
        self.assertEqual(hist["cache"]["total_hits"], 1)
        self.assertGreater(hist["cache"]["saved_ms_total"], 0.0)

        r_clear = self.client.post("/api/cache/clear")
        self.assertEqual(r_clear.status_code, 200)
        self.assertGreaterEqual(r_clear.json()["cleared_entries"], 2)

    def test_12_nonzero_exit_code_is_never_cached(self) -> None:
        payload = {"runner": "shell", "input": "echo boom_err >&2; exit 7", "toggles": CinterToggles().model_dump()}
        r1 = self.client.post("/api/terminal/exec", json=payload).json()
        r2 = self.client.post("/api/terminal/exec", json=payload).json()
        self.assertEqual(r1["exit_code"], 7)
        self.assertFalse(r1["cache_hit"])
        self.assertEqual(r2["exit_code"], 7)
        self.assertFalse(r2["cache_hit"])

    def test_13_live_ab_evicts_target_key_for_honest_cold_run(self) -> None:
        payload = {
            "runner": "shell",
            "input": "echo cinter_honest_cold_test",
            "toggles": CinterToggles().model_dump(),
        }
        # Run Live A/B TWICE back-to-back; second run MUST STILL have cold_cache_hit=False!
        ab1 = self.client.post("/api/terminal/ab", json=payload).json()
        ab2 = self.client.post("/api/terminal/ab", json=payload).json()
        for ab in (ab1, ab2):
            self.assertEqual(ab["plain"]["mode"], "PLAIN_PURE")
            self.assertFalse(ab["plain"]["cache_hit"])
            self.assertFalse(ab["summary"]["cold_cache_hit"])
            self.assertTrue(ab["summary"]["warm_cache_hit"])
            self.assertGreater(ab["summary"]["warm_speedup_x"], 2.0)

    def test_14_timeout_returns_124_and_not_cached(self) -> None:
        r = self.client.post(
            "/api/terminal/exec",
            json={
                "runner": "shell",
                "input": "sleep 5",
                "timeout_s": 2,
                "toggles": CinterToggles().model_dump(),
            },
        )
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["exit_code"], 124)
        self.assertIn("timed out", d["stderr"].lower())
        self.assertFalse(d["cache_hit"])

    # --- 5. API VALIDATION & FUZZING ---
    def test_15_api_fuzz_returns_400_never_500(self) -> None:
        # Malformed JSON
        r1 = self.client.post("/api/terminal/exec", content="{bad json", headers={"Content-Type": "application/json"})
        self.assertEqual(r1.status_code, 400)

        # JSON list instead of object
        r2 = self.client.post("/api/terminal/exec", json=["not", "an", "object"])
        self.assertEqual(r2.status_code, 400)

        # Empty command
        r3 = self.client.post("/api/terminal/exec", json={"runner": "shell", "input": "   "})
        self.assertEqual(r3.status_code, 400)

        # Unsupported runner
        r4 = self.client.post("/api/terminal/exec", json={"runner": "nonexistent_cli", "input": "hi"})
        self.assertEqual(r4.status_code, 400)

        # Invalid toggles type
        r5 = self.client.post("/api/benchmarks/run", json={"toggles": "not_a_dict"})
        self.assertEqual(r5.status_code, 400)

        # Bad query limit
        r6 = self.client.get("/api/terminal/history?limit=abc")
        self.assertEqual(r6.status_code, 400)
        r7 = self.client.get("/api/benchmarks/history?limit=xyz")
        self.assertEqual(r7.status_code, 400)

        # Non-existent cwd safely falls back instead of crashing
        r8 = self.client.post(
            "/api/terminal/exec",
            json={"runner": "shell", "input": "pwd", "cwd": "/nonexistent/path/for/cinter/test"},
        )
        self.assertEqual(r8.status_code, 200)
        self.assertEqual(r8.json()["exit_code"], 0)

    # --- 6. CONCURRENT SQLITE WAL STRESS TEST ---
    def test_16_concurrent_wal_stress_no_locking_errors(self) -> None:
        db = CinterDB(self.db_path)

        def worker(idx: int) -> tuple[int, str]:
            if idx % 2 == 0:
                res = execute_local_terminal(
                    db,
                    runner="shell",
                    prompt_or_cmd=f"echo worker_{idx % 3}",
                    toggles=CinterToggles(),
                )
                return res["exit_code"], res["id"]
            b = run_paired_benchmark(db, CinterToggles())
            return 0, b["id"]

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futs = [pool.submit(worker, i) for i in range(16)]
            results = [f.result() for f in futs]

        self.assertEqual(len(results), 16)
        self.assertTrue(all(code == 0 for code, _ in results))

    # --- 7. END-TO-END CLI SUBPROCESS VERIFICATION ---
    def test_17_cli_ablation_and_report_commands(self) -> None:
        md_out = Path(self.tmp.name) / "cli_baseline.md"
        env = dict(os.environ)
        env["CINTER_DB_PATH"] = str(self.db_path)
        proc = subprocess.run(
            [sys.executable, "-m", "cinter.cli", "benchmark", "--ablation", "--save-md", str(md_out)],
            cwd="/Users/zack/developer/cinter",
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertTrue(md_out.exists())
        text = md_out.read_text(encoding="utf-8")
        self.assertIn("6-Mode Ablation Matrix", text)
        self.assertIn("-74.02%", text)

        proc_rep = subprocess.run(
            [sys.executable, "-m", "cinter.cli", "report"],
            cwd="/Users/zack/developer/cinter",
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        self.assertEqual(proc_rep.returncode, 0, msg=proc_rep.stderr)
        self.assertIn("Cinter (WZV)", proc_rep.stdout)

    # --- 8. TOP 100 AI REGISTRY, CONFIG VAULT & SETUP SNIPPETS ---
    def test_18_top_100_registry_complete_and_filterable(self) -> None:
        r = self.client.get("/api/integrations")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["total_registry"], 100)
        self.assertEqual(d["filtered_count"], 100)
        self.assertEqual(len(d["integrations"]), 100)
        self.assertEqual(len(d["categories"]), 8)

        ranks = [it["rank"] for it in d["integrations"]]
        ids = [it["id"] for it in d["integrations"]]
        self.assertEqual(ranks, list(range(1, 101)))
        self.assertEqual(len(set(ids)), 100)

        # Spot-check major Top 100 leaders across categories
        for required_id in (
            "openai", "anthropic", "google-gemini", "xai-grok", "deepseek",
            "openrouter", "groq", "perplexity", "ollama", "mlx-lm",
            "claude-code", "antigravity-agy", "cursor", "windsurf", "langchain",
            "crewai", "n8n-ai", "elevenlabs", "tavily", "langsmith",
        ):
            self.assertIn(required_id, ids)

        # Filter by search and category
        r_search = self.client.get("/api/integrations?search=deepseek")
        self.assertEqual(r_search.status_code, 200)
        self.assertGreaterEqual(r_search.json()["filtered_count"], 1)
        self.assertTrue(any(it["id"] == "deepseek" for it in r_search.json()["integrations"]))

        r_cat = self.client.get("/api/integrations?category=Local+Runtimes+%26+Edge")
        self.assertEqual(r_cat.status_code, 200)
        self.assertEqual(r_cat.json()["filtered_count"], 10)

    def test_19_provider_config_masks_secrets_and_generates_setup_snippets(self) -> None:
        secret = "sk-cinter-super-secret-token-998877"
        r_save = self.client.post(
            "/api/integrations/openai/config",
            json={
                "enabled": True,
                "api_key": secret,
                "model_override": "gpt-4.1-mini",
            },
        )
        self.assertEqual(r_save.status_code, 200)
        body = r_save.json()
        self.assertTrue(body["has_api_key"])
        self.assertEqual(body["status"], "API_READY")
        self.assertEqual(body["effective_model"], "gpt-4.1-mini")
        # Raw secret MUST NEVER leak back in API responses
        self.assertNotIn(secret, r_save.text)
        self.assertIn("••••", body["api_key_masked"])

        # Setup snippets endpoint
        r_snip = self.client.get("/api/integrations/cursor/config")
        self.assertEqual(r_snip.status_code, 200)
        snip = r_snip.json()
        self.assertIn("/v1/chat/completions", snip["proxy_openai_url"])
        self.assertIn("OPENAI_BASE_URL", snip["shell"])
        self.assertIn("X-Cinter-Provider", snip["ide_json"])

        # Clear key
        r_clr = self.client.post("/api/integrations/openai/config", json={"clear_api_key": True})
        self.assertEqual(r_clr.status_code, 200)
        self.assertNotIn(secret, r_clr.text)

    # --- 9. DROP-IN OPENAI & ANTHROPIC COOLING PROXIES ---
    def test_20_openai_and_anthropic_proxies_cool_and_cache(self) -> None:
        r_models = self.client.get("/v1/models")
        self.assertEqual(r_models.status_code, 200)
        self.assertEqual(len(r_models.json()["data"]), 100)

        bloated = "\n".join(
            [
                "========================================",
                "WARN: retrying upstream socket timeout",
                "WARN: retrying upstream socket timeout",
                "WARN: retrying upstream socket timeout",
                "WARN: retrying upstream socket timeout",
                "----------------------------------------",
                "Summarize the timeout issue.",
            ]
        )
        payload = {"model": "deepseek/deepseek-reasoner", "messages": [{"role": "user", "content": bloated}]}
        headers = {"X-Cinter-Live": "false"}

        # Cold call: context compaction reduces tokens
        r1 = self.client.post("/v1/chat/completions", json=payload, headers=headers)
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertEqual(d1["object"], "chat.completion")
        self.assertEqual(r1.headers["x-cinter-provider"], "deepseek")
        self.assertEqual(r1.headers["x-cinter-cache-hit"], "false")
        self.assertGreater(d1["cinter_telemetry"]["tokens_saved_pct"], 25.0)

        # Warm repeat call: Tier-0 SQLite cache hit -> 0 effective tokens, 100% saved
        r2 = self.client.post("/v1/chat/completions", json=payload, headers=headers)
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()
        self.assertTrue(d2["cinter_telemetry"]["cache_hit"])
        self.assertEqual(d2["cinter_telemetry"]["tokens_effective"], 0)
        self.assertEqual(d2["cinter_telemetry"]["tokens_saved_pct"], 100.0)
        self.assertEqual(r2.headers["x-cinter-cache-hit"], "true")

        # Plain/Pure bypass header: 0% reduction, no cache hit
        r_plain = self.client.post(
            "/v1/chat/completions",
            json=payload,
            headers={"X-Cinter-Live": "false", "X-Cinter-Mode": "PLAIN_PURE"},
        )
        self.assertEqual(r_plain.status_code, 200)
        self.assertEqual(r_plain.json()["cinter_telemetry"]["tokens_saved_pct"], 0.0)
        self.assertFalse(r_plain.json()["cinter_telemetry"]["cache_hit"])

        # Anthropic /v1/messages drop-in proxy
        r_anth = self.client.post(
            "/v1/messages",
            json={"model": "claude-sonnet-4-6", "max_tokens": 256, "messages": [{"role": "user", "content": bloated}]},
            headers={"X-Cinter-Live": "false"},
        )
        self.assertEqual(r_anth.status_code, 200)
        da = r_anth.json()
        self.assertEqual(da["type"], "message")
        self.assertEqual(da["cinter_telemetry"]["provider_id"], "anthropic")
        self.assertGreater(da["cinter_telemetry"]["tokens_saved_pct"], 25.0)

    # --- 10. MULTI-AI ARENA, PIPELINES, ROI & CLI PROVIDERS ---
    def test_21_arena_pipelines_roi_and_cli_providers(self) -> None:
        # Multi-AI Arena parallel fan-out
        r_arena = self.client.post(
            "/api/ai/compare",
            json={
                "provider_ids": ["openai", "anthropic", "google-gemini", "deepseek", "ollama"],
                "prompt": "WARN: duplicate log line alpha\n" * 6 + "Give a 1-line summary.",
                "prefer_live": False,
            },
        )
        self.assertEqual(r_arena.status_code, 200)
        ar = r_arena.json()
        self.assertEqual(ar["provider_count"], 5)
        self.assertGreater(ar["summary"]["tokens_saved_pct"], 25.0)
        self.assertGreater(ar["summary"]["total_usd_saved"], 0.0)

        # Pipelines: default 3 seeded + custom create + run + delete
        r_pipes = self.client.get("/api/pipelines")
        self.assertEqual(r_pipes.status_code, 200)
        self.assertGreaterEqual(len(r_pipes.json()["pipelines"]), 3)

        r_new = self.client.post(
            "/api/pipelines",
            json={
                "name": "Test Custom 2-Hop",
                "description": "Perplexity -> Groq verification",
                "steps": [
                    {"provider_id": "perplexity", "role": "Search", "instruction": "Find facts."},
                    {"provider_id": "groq", "role": "Fast Synth", "instruction": "Summarize fast."},
                ],
            },
        )
        self.assertEqual(r_new.status_code, 200)
        pipe_id = r_new.json()["id"]

        r_run = self.client.post(
            f"/api/pipelines/{pipe_id}/run",
            json={"prompt": "INFO: boot\n" * 5 + "Analyze multi-AI cooling.", "prefer_live": False},
        )
        self.assertEqual(r_run.status_code, 200)
        self.assertEqual(r_run.json()["summary"]["hop_count"], 2)

        r_del = self.client.delete(f"/api/pipelines/{pipe_id}")
        self.assertEqual(r_del.status_code, 200)

        # Fleet ROI calculator
        r_roi = self.client.post(
            "/api/roi/calculate",
            json={"engineers": 50, "prompts_per_dev_day": 100, "avg_tokens_per_prompt": 5000, "provider_ids": ["openai", "anthropic", "cursor"]},
        )
        self.assertEqual(r_roi.status_code, 200)
        roi = r_roi.json()
        self.assertGreater(roi["annual_saved_usd"], 1000.0)
        self.assertEqual(len(roi["per_provider"]), 3)

        # History reflects dispatches
        r_hist = self.client.get("/api/ai/history?limit=20")
        self.assertEqual(r_hist.status_code, 200)
        self.assertGreaterEqual(r_hist.json()["stats"]["total_dispatches"], 7)

        # CLI `providers` command
        env = dict(os.environ)
        env["CINTER_DB_PATH"] = str(self.db_path)
        proc = subprocess.run(
            [sys.executable, "-m", "cinter.cli", "providers", "--search", "cursor"],
            cwd="/Users/zack/developer/cinter",
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Cursor IDE", proc.stdout)

    # --- 11. TOP 100 DEVICES, TOP 5 OS, SQL QUERIES, AUTO-DETECT & MANUAL OVERRIDE ---
    def test_22_top_100_devices_and_top_5_os_sql_tables(self) -> None:
        r_os = self.client.get("/api/os")
        self.assertEqual(r_os.status_code, 200)
        os_list = r_os.json()["operating_systems"]
        self.assertEqual(len(os_list), 5)
        self.assertEqual({o["id"] for o in os_list}, {"macos", "windows", "ios", "android", "linux"})
        self.assertEqual(sum(o["device_count"] for o in os_list), 205)

        r_chips = self.client.get("/api/chips")
        self.assertEqual(r_chips.status_code, 200)
        self.assertGreaterEqual(r_chips.json()["count"], 36)

        r_devs = self.client.get("/api/devices?limit=250")
        self.assertEqual(r_devs.status_code, 200)
        d = r_devs.json()
        self.assertEqual(d["total_registry"], 205)
        self.assertEqual(d["filtered_count"], 205)
        self.assertEqual(d["type_counts"]["phone"], 65)
        self.assertEqual(d["type_counts"]["tablet"], 40)
        self.assertEqual(d["type_counts"]["laptop"], 60)
        self.assertEqual(d["type_counts"]["desktop"], 40)

        # Verify joined hardware columns exist on every device
        sample = d["devices"][0]
        for field in ("make", "model", "os_id", "os_name", "chip_name", "cpu", "gpu", "ram_gb", "storage_gb", "display_spec"):
            self.assertIn(field, sample)
            self.assertTrue(sample[field])

        # SQL multi-filter query: Desktops with RAM >= 128 GB sorted by RAM DESC
        r_q = self.client.get("/api/devices?device_type=desktop&min_ram_gb=128&sort_by=ram_gb&order=desc")
        self.assertEqual(r_q.status_code, 200)
        q_devs = r_q.json()["devices"]
        self.assertGreaterEqual(len(q_devs), 5)
        self.assertTrue(all(x["device_type"] == "desktop" and x["ram_gb"] >= 128 for x in q_devs))
        self.assertGreaterEqual(q_devs[0]["ram_gb"], q_devs[-1]["ram_gb"])

        # SQL analytics endpoint
        r_an = self.client.get("/api/devices/analytics")
        self.assertEqual(r_an.status_code, 200)
        an = r_an.json()
        self.assertEqual(len(an["by_type"]), 4)
        self.assertEqual(len(an["by_os"]), 5)
        self.assertEqual(len(an["top_local_ai_devices"]), 10)

    def test_23_device_autodetect_across_form_factors_and_manual_override(self) -> None:
        # 1. Simulate iPhone UA auto-detection
        r_ios = self.client.post(
            "/api/devices/autodetect",
            json={
                "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15",
                "platform": "iPhone",
                "screen_width": 430,
                "screen_height": 932,
                "max_touch_points": 5,
                "gpu_renderer": "Apple GPU",
                "is_local_host": False,
                "persist": True,
            },
        )
        self.assertEqual(r_ios.status_code, 200)
        ios_d = r_ios.json()
        self.assertEqual(ios_d["detected_os_id"], "ios")
        self.assertEqual(ios_d["detected_device_type"], "phone")
        self.assertEqual(ios_d["matched_device"]["os_id"], "ios")
        self.assertEqual(ios_d["matched_device"]["device_type"], "phone")

        # 2. Simulate Android tablet UA auto-detection
        r_and = self.client.post(
            "/api/devices/autodetect",
            json={
                "user_agent": "Mozilla/5.0 (Linux; Android 15; Samsung Galaxy Tab S10 Ultra) AppleWebKit/537.36",
                "platform": "Linux armv8l",
                "screen_width": 1480,
                "screen_height": 924,
                "max_touch_points": 10,
                "is_local_host": False,
                "persist": False,
            },
        )
        self.assertEqual(r_and.status_code, 200)
        self.assertEqual(r_and.json()["detected_os_id"], "android")
        self.assertEqual(r_and.json()["detected_device_type"], "tablet")

        # 3. Save detailed manual override (custom RAM, storage, chip, CPU, GPU, OS, layout)
        r_ov = self.client.post(
            "/api/devices/profile",
            json={
                "selection_mode": "manual",
                "device_id": "apple-mac-studio-m4-max",
                "os_id": "macos",
                "make_override": "Custom Apple",
                "model_override": "Mac Studio Lab Rig",
                "chip_override": "Apple M4 Max Custom",
                "cpu_override": "16-core (12P+4E) @ 4.6GHz",
                "gpu_override": "40-core Metal GPU",
                "ram_gb_override": 192,
                "storage_gb_override": 8192,
                "max_context_tokens": 200000,
                "max_concurrent_arena": 8,
                "cache_cap_mb": 4096,
                "ui_layout": "desktop",
                "power_mode": "performance",
            },
        )
        self.assertEqual(r_ov.status_code, 200)
        ov = r_ov.json()
        self.assertEqual(ov["selection_mode"], "manual")
        self.assertEqual(ov["effective_specs"]["make"], "Custom Apple")
        self.assertEqual(ov["effective_specs"]["ram_gb"], 192)
        self.assertEqual(ov["effective_specs"]["storage_gb"], 8192)
        self.assertEqual(ov["cooling_config"]["max_context_tokens"], 200000)
        self.assertEqual(ov["cooling_config"]["power_mode"], "performance")

        # Manual override persists on GET /api/devices/profile
        r_get = self.client.get("/api/devices/profile")
        self.assertEqual(r_get.status_code, 200)
        self.assertEqual(r_get.json()["effective_specs"]["ram_gb"], 192)

        # CLI `devices` command works cleanly
        env = dict(os.environ)
        env["CINTER_DB_PATH"] = str(self.db_path)
        proc = subprocess.run(
            [sys.executable, "-m", "cinter.cli", "devices", "--type", "phone", "--os", "ios"],
            cwd="/Users/zack/developer/cinter",
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("iPhone", proc.stdout)

    def test_24_3600_device_configs_manual_override_and_exact_downloads(self) -> None:
        r_sum = self.client.get("/api/configs/summary")
        self.assertEqual(r_sum.status_code, 200)
        s = r_sum.json()
        self.assertEqual(s["total_devices"], 205)
        self.assertEqual(s["phones_and_tablets"], 105)
        self.assertEqual(s["laptops_and_gaming_desktops"], 100)
        self.assertEqual(s["total_configs"], 3690)

        # Verify all 5 iPhone 18 models and their 90 exact configs exist
        r_i18 = self.client.get("/api/devices?search=iPhone+18&limit=250")
        i18_ids = {x["id"] for x in r_i18.json()["devices"]}
        for expected in (
            "apple-iphone-18",
            "apple-iphone-18-air",
            "apple-iphone-18-pro",
            "apple-iphone-18-pro-max",
            "apple-iphone-18-fold",
        ):
            self.assertIn(expected, i18_ids)
        r_i18_cfgs = self.client.get("/api/configs?search=iPhone+18&limit=200")
        self.assertEqual(r_i18_cfgs.json()["matching_count"], 90)

        # Query mobile group & gaming desktop group
        r_mob = self.client.get("/api/devices?device_type=mobile&limit=250")
        self.assertEqual(r_mob.json()["filtered_count"], 105)
        r_dt = self.client.get("/api/devices?device_type=desktop_laptop&limit=250")
        self.assertEqual(r_dt.json()["filtered_count"], 100)

        # Fetch exact config for a gaming desktop & apply manual override
        r_cfg = self.client.get("/api/configs?device_id=nzxt-player-three-prime-5090&runtime=llama_cpp&power_profile=max_turbo")
        self.assertEqual(r_cfg.status_code, 200)
        cfg = r_cfg.json()["configs"][0]
        self.assertFalse(cfg["is_custom_override"])

        r_ov = self.client.post(
            "/api/configs/override",
            json={
                "config_id": cfg["id"],
                "quantization": "Q8_0",
                "ctx_window": 131072,
                "gpu_layers": 99,
                "tier0_cache_mb": 4096,
                "nice_level": 5,
            },
        )
        self.assertEqual(r_ov.status_code, 200)
        ov = r_ov.json()
        self.assertTrue(ov["is_custom_override"])
        self.assertEqual(ov["ctx_window"], 131072)
        self.assertIn("131072", ov["config_json"])
        self.assertIn("ctx_window = 131072", ov["config_toml"])
        self.assertIn("export CINTER_CTX_WINDOW=131072", ov["env_script"])

        # Download exact .json, .toml, and .env config files
        for fmt, needle in (("json", '"ctx_window": 131072'), ("toml", "ctx_window = 131072"), ("env", "CINTER_CTX_WINDOW=131072")):
            r_dl = self.client.get(f"/api/configs/{cfg['id']}/download?format={fmt}")
            self.assertEqual(r_dl.status_code, 200)
            self.assertIn(needle, r_dl.text)

    def test_25_landing_page_google_apple_signin_and_5_dollar_subscription(self) -> None:
        r_land = self.client.get("/landing")
        self.assertEqual(r_land.status_code, 200)
        for must_have in (
            "67.3× Faster Loading!",
            "74.3%",
            "67.04%",
            "80.74%",
            "MacBook Air M5",
            "Claude Sonnet 5.5",
            "Results may vary.",
            "33.78 ms",
            "0.502 ms",
            "Sign in with Google",
            "Sign in with Apple",
            "$5",
            "WZV Compression Cooling",
            "Live Before vs. After Flow",
            "BEFORE · Plain / Pure AI Stack",
            "AFTER · Cinter WZV Compression Cooling",
            "playLiveFlowComparison()",
        ):
            self.assertIn(must_have, r_land.text)
        for banned_orange in ("#ff6", "#ff7", "#f97", "#ff8c", "orange"):
            self.assertNotIn(banned_orange, r_land.text.lower())

        # Unauthenticated subscription attempt returns 401
        self.assertEqual(self.client.post("/api/billing/subscribe", json={}).status_code, 401)

        # Sign in with Google
        r_g = self.client.post(
            "/api/auth/login",
            json={"provider": "google", "email": "founder@cinter.ai", "display_name": "Zack WZV"},
        )
        self.assertEqual(r_g.status_code, 200)
        self.assertTrue(r_g.json()["authenticated"])
        self.assertEqual(r_g.json()["user"]["provider"], "google")
        self.assertFalse(r_g.json()["user"]["is_pro"])

        # Subscribe to $5/mo Pro plan
        r_sub = self.client.post("/api/billing/subscribe", json={"billing_provider": "cinter_direct"})
        self.assertEqual(r_sub.status_code, 200)
        sub = r_sub.json()
        self.assertEqual(sub["price_monthly_usd"], 5.0)
        self.assertEqual(sub["status"], "active")
        self.assertTrue(sub["user"]["is_pro"])

        # Session persists on /api/auth/me
        r_me = self.client.get("/api/auth/me")
        self.assertTrue(r_me.json()["authenticated"])
        self.assertTrue(r_me.json()["user"]["is_pro"])

        # Logout clears session; Sign in with Apple works identically
        self.client.post("/api/auth/logout")
        self.assertFalse(self.client.get("/api/auth/me").json()["authenticated"])

        r_a = self.client.post(
            "/api/auth/login",
            json={"provider": "apple", "email": "zack@icloud.com", "display_name": "Zack"},
        )
        self.assertEqual(r_a.status_code, 200)
        self.assertEqual(r_a.json()["user"]["provider"], "apple")

    def test_26_passwordless_github_free_benchmark_and_optional_biometrics(self) -> None:
        # 1. Strictly passwordless UI: zero password inputs & zero email-typing modal
        r_land = self.client.get("/landing")
        self.assertEqual(r_land.status_code, 200)
        self.assertNotIn('type="password"', r_land.text.lower())
        self.assertNotIn('id="authModal"', r_land.text)
        self.assertIn("instantSignIn('google')", r_land.text)
        self.assertIn("📱 iPhone 18 (All 5)", r_land.text)
        self.assertIn("Sign in with GitHub", r_land.text)
        self.assertIn("Optional 2FA Biometrics", r_land.text)
        self.assertIn("Free Benchmark", r_land.text)

        # Providers metadata confirms passwordless + optional biometrics + github
        prov = self.client.get("/api/auth/providers").json()
        self.assertTrue(prov["passwordless_only"])
        self.assertTrue(prov["biometric_2fa_optional"])
        self.assertIn("github", prov)

        # 2. Free benchmark gated behind free passwordless account
        self.assertEqual(self.client.post("/api/benchmarks/free", json={}).status_code, 401)

        # 3. Passwordless GitHub sign-in unlocks Free Benchmark (no $5 upgrade required)
        r_gh = self.client.post(
            "/api/auth/login",
            json={"provider": "github", "email": "dev@github.com", "display_name": "Octo Dev"},
        )
        self.assertEqual(r_gh.status_code, 200)
        self.assertEqual(r_gh.json()["user"]["provider"], "github")
        self.assertTrue(r_gh.json()["user"]["passwordless"])
        self.assertFalse(r_gh.json()["user"]["biometric_2fa_enabled"])

        r_fb = self.client.post("/api/benchmarks/free", json={})
        self.assertEqual(r_fb.status_code, 200)
        fb = r_fb.json()
        self.assertEqual(fb["tier"], "free")
        self.assertEqual(fb["user"]["free_benchmarks_run"], 1)
        self.assertGreater(fb["benchmark"]["tokens_saved_pct"], 70.0)

        # 4. Optional 2FA Biometrics WebAuthn challenge -> register -> verify -> toggle off
        ch_reg = self.client.post("/api/auth/biometric/challenge", json={"purpose": "register"}).json()
        self.assertTrue(ch_reg["challenge"])

        r_reg = self.client.post(
            "/api/auth/biometric/register",
            json={
                "challenge": ch_reg["challenge"],
                "credential_id": "cred_touchid_macbook_m5",
                "public_key_b64": "cHVibGljLWtleS10b3VjaGlkLW01",
                "label": "MacBook Air M5 Touch ID",
            },
        )
        self.assertEqual(r_reg.status_code, 200)
        self.assertTrue(r_reg.json()["user"]["biometric_2fa_enabled"])
        self.assertEqual(len(r_reg.json()["user"]["biometric_credentials"]), 1)

        # Verify assertion against fresh verify challenge
        ch_ver = self.client.post("/api/auth/biometric/challenge", json={"purpose": "verify"}).json()
        r_ver = self.client.post(
            "/api/auth/biometric/verify",
            json={"challenge": ch_ver["challenge"], "credential_id": "cred_touchid_macbook_m5"},
        )
        self.assertEqual(r_ver.status_code, 200)
        self.assertTrue(r_ver.json()["verified"])

        # Toggle optional biometrics OFF cleanly
        r_off = self.client.post("/api/auth/biometric/toggle", json={"enabled": False})
        self.assertEqual(r_off.status_code, 200)
        self.assertFalse(r_off.json()["biometric_2fa_enabled"])

    def test_27_qr_code_passkey_generation_and_cross_device_enrollment(self) -> None:
        # Unauthenticated QR start rejected with 401
        self.assertEqual(self.client.post("/api/auth/passkey/qr/start").status_code, 401)

        # Sign in passwordless via Apple
        r_in = self.client.post(
            "/api/auth/login",
            json={"provider": "apple", "email": "iphone18@icloud.com", "display_name": "Zack"},
        )
        self.assertEqual(r_in.status_code, 200)

        # Start QR passkey session and verify valid SVG QR code returned
        r_qr = self.client.post("/api/auth/passkey/qr/start")
        self.assertEqual(r_qr.status_code, 200)
        qr = r_qr.json()
        self.assertEqual(qr["status"], "pending")
        self.assertIn("/passkey/qr/pkqr_", qr["enroll_url"])
        self.assertIn("<svg ", qr["qr_svg"])
        self.assertIn('shape-rendering="crispEdges"', qr["qr_svg"])
        self.assertGreater(qr["qr_svg"].count("<rect "), 100)

        # Mobile enrollment page loads cleanly
        r_page = self.client.get(f"/passkey/qr/{qr['session_id']}")
        self.assertEqual(r_page.status_code, 200)
        self.assertIn("Create Passkey with Face ID / Touch ID", r_page.text)

        # Status starts pending
        r_st1 = self.client.get(f"/api/auth/passkey/qr/{qr['session_id']}/status")
        self.assertEqual(r_st1.status_code, 200)
        self.assertEqual(r_st1.json()["status"], "pending")

        # Complete QR passkey enrollment from phone
        r_done = self.client.post(
            f"/api/auth/passkey/qr/{qr['session_id']}/complete",
            json={
                "credential_id": "qrpk_iphone18_pro_max",
                "public_key_b64": "cHVibGljLWtleS1pcGhvbmUxOC1xci1wYXNza2V5",
                "device_label": "iPhone 18 Pro Max · Face ID",
            },
        )
        self.assertEqual(r_done.status_code, 200)
        done = r_done.json()
        self.assertEqual(done["status"], "completed")
        self.assertTrue(done["user"]["biometric_2fa_enabled"])
        self.assertEqual(done["user"]["biometric_credentials"][0]["authenticator_type"], "cross-platform-qr")

        # Replay of completed QR session is cleanly rejected with 400
        r_replay = self.client.post(
            f"/api/auth/passkey/qr/{qr['session_id']}/complete",
            json={"credential_id": "qrpk_replay", "public_key_b64": "cmVwbGF5"},
        )
        self.assertEqual(r_replay.status_code, 400)

        # Desktop polling sees completed state with enrolled passkey
        r_st2 = self.client.get(f"/api/auth/passkey/qr/{qr['session_id']}/status")
        self.assertEqual(r_st2.json()["status"], "completed")
        self.assertTrue(r_st2.json()["user"]["biometric_2fa_enabled"])

    def test_28_stripe_checkout_status_and_hmac_webhook_lifecycle(self) -> None:
        import json as _json
        from cinter.stripe_billing import compute_stripe_signature

        # 1. Status endpoint detects installed Stripe CLI and masks secrets
        r_st = self.client.get("/api/billing/status")
        self.assertEqual(r_st.status_code, 200)
        st = r_st.json()
        self.assertEqual(st["price_monthly_usd"], 5.0)
        self.assertEqual(st["webhook_endpoint"], "/api/billing/webhook")
        self.assertTrue(st["stripe_cli_installed"])

        # 2. Unauthenticated checkout rejected with 401
        self.assertEqual(self.client.post("/api/billing/checkout").status_code, 401)

        # 3. Sign in passwordless via Google
        r_in = self.client.post(
            "/api/auth/login",
            json={"provider": "google", "email": "stripebuyer@cinter.ai", "display_name": "Stripe Buyer"},
        )
        self.assertEqual(r_in.status_code, 200)
        user_id = r_in.json()["user"]["id"]
        self.assertFalse(r_in.json()["user"]["is_pro"])

        # 4. Signed Stripe webhook lifecycle (checkout.session.completed -> customer.subscription.deleted)
        old_wh = os.environ.get("STRIPE_WEBHOOK_SECRET")
        test_wh_secret = "whsec_cinter_unit_test_secret_123456"
        os.environ["STRIPE_WEBHOOK_SECRET"] = test_wh_secret
        try:
            ev_complete = _json.dumps(
                {
                    "id": "evt_test_1",
                    "type": "checkout.session.completed",
                    "data": {
                        "object": {
                            "id": "cs_test_cinter_001",
                            "client_reference_id": user_id,
                            "customer_email": "stripebuyer@cinter.ai",
                            "customer": "cus_cinter_001",
                            "subscription": "sub_cinter_001",
                        }
                    },
                }
            ).encode("utf-8")

            # Tampered signature MUST be rejected with 400
            r_bad = self.client.post(
                "/api/billing/webhook",
                content=ev_complete,
                headers={"Stripe-Signature": "t=123,v1=deadbeef"},
            )
            self.assertEqual(r_bad.status_code, 400)

            # Valid HMAC-SHA256 Stripe signature activates $5/mo Pro
            sig_ok = compute_stripe_signature(ev_complete, test_wh_secret)
            r_ok = self.client.post(
                "/api/billing/webhook",
                content=ev_complete,
                headers={"Stripe-Signature": sig_ok},
            )
            self.assertEqual(r_ok.status_code, 200)
            self.assertTrue(r_ok.json()["handled"])
            self.assertTrue(r_ok.json()["user"]["is_pro"])
            self.assertEqual(self.client.get("/api/auth/me").json()["user"]["price_monthly_usd"], 5.0)

            # Subscription cancellation webhook revokes Pro cleanly
            ev_del = _json.dumps(
                {
                    "id": "evt_test_2",
                    "type": "customer.subscription.deleted",
                    "data": {"object": {"id": "sub_cinter_001", "customer": "cus_cinter_001"}},
                }
            ).encode("utf-8")
            sig_del = compute_stripe_signature(ev_del, test_wh_secret)
            r_del = self.client.post(
                "/api/billing/webhook",
                content=ev_del,
                headers={"Stripe-Signature": sig_del},
            )
            self.assertEqual(r_del.status_code, 200)
            self.assertEqual(r_del.json()["new_status"], "canceled")
            self.assertFalse(self.client.get("/api/auth/me").json()["user"]["is_pro"])
        finally:
            if old_wh is None:
                os.environ.pop("STRIPE_WEBHOOK_SECRET", None)
            else:
                os.environ["STRIPE_WEBHOOK_SECRET"] = old_wh

    def test_29_60_agent_3_tier_swarm_and_giant_20500_mlx_ollama_db(self) -> None:
        # 1. 60-Agent 3-Tier Swarm in one call (WZV cooled vs Plain)
        r_sw = self.client.post(
            "/api/swarm/dispatch",
            json={
                "prompt": "Optimize MLX and Ollama configs across MacBook Air M5 and iPhone 18 Pro Max",
                "total_agents": 60,
                "toggles": CinterToggles().model_dump(),
            },
        )
        self.assertEqual(r_sw.status_code, 200)
        sw = r_sw.json()
        self.assertEqual(sw["total_agents"], 60)
        self.assertEqual(sw["tiers"], {"tier_1": 3, "tier_2": 12, "tier_3": 45})
        self.assertEqual(len(sw["hierarchy"]["tier_1_command"]), 3)
        self.assertEqual(len(sw["hierarchy"]["tier_2_leads"]), 12)
        self.assertEqual(len(sw["hierarchy"]["tier_3_workers"]), 45)
        self.assertGreater(sw["tokens_saved_pct"], 75.0)
        self.assertGreater(sw["energy_saved_pct"], 80.0)
        self.assertGreater(sw["tool_calls_eliminated"], 40)

        # Plain mode control check = 0% savings
        r_plain = self.client.post(
            "/api/swarm/dispatch",
            json={
                "prompt": "Plain swarm control test",
                "total_agents": 60,
                "toggles": {"tier0_cache": False, "context_compaction": False, "tool_dedup": False, "ecore_cool": False},
            },
        )
        self.assertEqual(r_plain.status_code, 200)
        self.assertEqual(r_plain.json()["tokens_saved_pct"], 0.0)
        self.assertEqual(r_plain.json()["energy_saved_pct"], 0.0)

        r_hist = self.client.get("/api/swarm/history?limit=10")
        self.assertGreaterEqual(len(r_hist.json()["runs"]), 2)

        # 2. Giant Database: 120 AI Models × 205 Devices × 100 Configs/Device = 20,500 exact MLX & Ollama configs
        r_gsum = self.client.get("/api/giant/summary")
        self.assertEqual(r_gsum.status_code, 200)
        gs = r_gsum.json()
        self.assertEqual(gs["total_ai_models"], 120)
        self.assertEqual(gs["total_devices"], 205)
        self.assertEqual(gs["total_giant_configs"], 20500)
        self.assertEqual(gs["configs_per_device"], 100)
        self.assertGreater(gs["by_engine"]["mlx"], 2000)
        self.assertGreater(gs["by_engine"]["ollama"], 10000)

        # 3. Verify 100 exact configs exist for iPhone 18 Pro Max & generate live Ollama Modelfile + MLX command
        r_i18 = self.client.get("/api/giant/configs?device_id=apple-iphone-18-pro-max&limit=120")
        self.assertEqual(r_i18.status_code, 200)
        self.assertEqual(r_i18.json()["total_matching"], 100)
        sample_cid = r_i18.json()["configs"][0]["id"]

        r_tune = self.client.get(f"/api/giant/configs/{sample_cid}/tune")
        self.assertEqual(r_tune.status_code, 200)
        t = r_tune.json()
        self.assertIn("FROM ", t["ollama_modelfile"])
        self.assertIn("PARAMETER num_ctx", t["ollama_modelfile"])
        self.assertIn("mlx_lm.server --model", t["mlx_command"])
        self.assertIn("OLLAMA_FLASH_ATTENTION=", t["ollama_command"])

        # 4. Landing page exposes both Swarm and MLX/Ollama Giant DB sections
        r_land = self.client.get("/landing")
        self.assertIn("60 Generative AI Agents", r_land.text)
        self.assertIn("3-Tier Hierarchy", r_land.text)
        self.assertIn("MLX &amp; Ollama", r_land.text)
        self.assertIn("20,500 Configs", r_land.text)

    def test_30_queen_bee_web_app_pwa_and_live_hive_bridge(self) -> None:
        r_q = self.client.get("/queen")
        self.assertEqual(r_q.status_code, 200)
        self.assertIn("QUEEN BEE", r_q.text)
        self.assertIn("apple-mobile-web-app-capable", r_q.text)
        self.assertIn("/queen/manifest.json", r_q.text)

        r_man = self.client.get("/queen/manifest.json")
        self.assertEqual(r_man.status_code, 200)
        self.assertEqual(r_man.json()["short_name"], "Queen Bee")
        self.assertEqual(r_man.json()["display"], "standalone")

        r_pulse = self.client.get("/api/queen/pulse")
        self.assertEqual(r_pulse.status_code, 200)
        p = r_pulse.json()
        self.assertIn("health", p)
        self.assertIn("total_bees", p)

        r_bees = self.client.get("/api/queen/bees?limit=60")
        self.assertEqual(r_bees.status_code, 200)
        self.assertIn("bees", r_bees.json())

    def test_31_waitlist_signup_validation_and_dedupe(self) -> None:
        bad = self.client.post("/api/waitlist", json={"email": "not-an-email"})
        self.assertEqual(bad.status_code, 400)
        ok = self.client.post("/api/waitlist", json={"email": "Fan@Example.com"})
        self.assertEqual(ok.status_code, 201)
        self.assertFalse(ok.json()["duplicate"])
        dup = self.client.post("/api/waitlist", json={"email": "fan@example.com"})
        self.assertEqual(dup.status_code, 200)
        self.assertTrue(dup.json()["duplicate"])
        with CinterDB(self.db_path).connect() as conn:
            n = conn.execute("SELECT COUNT(*) FROM waitlist_leads").fetchone()[0]
        self.assertEqual(n, 1)


if __name__ == "__main__":
    unittest.main()
