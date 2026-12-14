"""CLI entry point for Cinter — Top 100 AI Compression Cooling Platform."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

import uvicorn

from cinter.benchmark import render_vc_benchmark_markdown, run_ablation_suite, run_paired_benchmark
from cinter.compression import CinterToggles
from cinter.db import CinterDB, DEFAULT_DB_PATH
from cinter.devices import autodetect_device, query_devices, query_hardware_analytics
from cinter.gateway import dispatch_ai, list_enriched_integrations, save_provider_config


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="cinter",
        description="Cinter — Compression Cooling Technology (WZV) · Top 100 AI Universal Platform",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_serve = sub.add_parser("serve", help="Run the Cinter web app, universal proxy, and local terminal server")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8100)

    p_bench = sub.add_parser("benchmark", help="Run Plain/Pure vs. Cinter A/B benchmark and save VC baseline report")
    p_bench.add_argument("--plain", action="store_true", help="Run with all 4 toggles OFF (Plain/Pure control check)")
    p_bench.add_argument("--ablation", action="store_true", help="Run full 6-mode toggle ablation matrix")
    p_bench.add_argument("--save-md", default="", help="Optional path to write Markdown baseline report")

    sub.add_parser("report", help="Print the latest VC/Talent Markdown baseline report")

    p_prov = sub.add_parser("providers", help="List and filter the Top 100 AI integrations")
    p_prov.add_argument("--category", default="", help="Filter by category name")
    p_prov.add_argument("--search", default="", help="Search keyword")
    p_prov.add_argument("--json", action="store_true", help="Output raw JSON")

    p_disp = sub.add_parser("dispatch", help="Dispatch a prompt to any of the Top 100 AIs via Cinter")
    p_disp.add_argument("provider", help="Provider ID (e.g. openai, anthropic, google-gemini, deepseek, ollama)")
    p_disp.add_argument("prompt", help="Prompt text to send")
    p_disp.add_argument("--plain", action="store_true", help="Disable all 4 Cinter toggles (Plain/Pure)")
    p_disp.add_argument("--live", action="store_true", help="Use live upstream API / local CLI when configured")

    p_cfg = sub.add_parser("config", help="Configure local credentials or overrides for any Top 100 AI")
    p_cfg.add_argument("provider", help="Provider ID")
    p_cfg.add_argument("--api-key", default=None, help="API key (stored locally in SQLite)")
    p_cfg.add_argument("--base-url", default=None, help="Custom base URL override")
    p_cfg.add_argument("--model", default=None, help="Default model override")
    p_cfg.add_argument("--clear-key", action="store_true", help="Remove saved API key")

    p_dev = sub.add_parser("devices", help="Query the Top 100 Devices & Top 5 OS SQL database or run host autodetect")
    p_dev.add_argument("--type", default="", help="Filter by phone, tablet, laptop, or desktop")
    p_dev.add_argument("--os", default="", help="Filter by macos, windows, ios, android, or linux")
    p_dev.add_argument("--make", default="", help="Filter by manufacturer make")
    p_dev.add_argument("--min-ram", type=int, default=0, help="Minimum RAM in GB")
    p_dev.add_argument("--search", default="", help="Search keyword (model, chip, CPU, GPU)")
    p_dev.add_argument("--autodetect", action="store_true", help="Auto-detect local host hardware")
    p_dev.add_argument("--analytics", action="store_true", help="Print SQL hardware analytics summary")
    p_dev.add_argument("--json", action="store_true", help="Output raw JSON")

    args = parser.parse_args()
    db = CinterDB(DEFAULT_DB_PATH)

    if args.cmd == "serve":
        uvicorn.run("cinter.app:app", host=args.host, port=args.port, log_level="info")
    elif args.cmd == "benchmark":
        if args.ablation:
            res = run_ablation_suite(db)
        else:
            toggles = (
                CinterToggles(tier0_cache=False, context_compaction=False, tool_dedup=False, ecore_cool=False)
                if args.plain
                else CinterToggles()
            )
            res = run_paired_benchmark(db, toggles)
        print(json.dumps(res, indent=2))
        if args.save_md:
            out = Path(args.save_md)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(render_vc_benchmark_markdown(db), encoding="utf-8")
    elif args.cmd == "report":
        print(render_vc_benchmark_markdown(db))
    elif args.cmd == "providers":
        data = list_enriched_integrations(db, category=args.category or None, search=args.search or None)
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            print(f"Cinter Top 100 AI Registry ({data['filtered_count']}/{data['total_registry']} shown):")
            for it in data["integrations"]:
                print(
                    f"  #{it['rank']:03d}  {it['id']:<22} {it['name']:<26} [{it['status']:<13}] "
                    f"${it['input_cost_per_1m']:<5.2f}/1M  {it['category']}"
                )
    elif args.cmd == "dispatch":
        toggles = (
            CinterToggles(tier0_cache=False, context_compaction=False, tool_dedup=False, ecore_cool=False)
            if args.plain
            else CinterToggles()
        )
        res = asyncio.run(
            dispatch_ai(
                db,
                provider_id=args.provider,
                messages=[{"role": "user", "content": args.prompt}],
                toggles=toggles,
                channel="cli",
                prefer_live=args.live,
            )
        )
        print(json.dumps(res, indent=2))
    elif args.cmd == "config":
        updated = save_provider_config(
            db,
            args.provider,
            api_key=args.api_key,
            base_url=args.base_url,
            model_override=args.model,
            clear_api_key=args.clear_key,
        )
        print(json.dumps(updated, indent=2))
    elif args.cmd == "devices":
        if args.autodetect:
            print(json.dumps(autodetect_device(db, client_hints={}, persist=True), indent=2))
        elif args.analytics:
            print(json.dumps(query_hardware_analytics(db), indent=2))
        else:
            data = query_devices(
                db,
                device_type=args.type or None,
                os_id=args.os or None,
                make=args.make or None,
                min_ram_gb=args.min_ram or None,
                search=args.search or None,
            )
            if args.json:
                print(json.dumps(data, indent=2))
            else:
                print(f"Cinter Top 100 Devices DB ({data['filtered_count']}/{data['total_registry']} shown):")
                for d in data["devices"]:
                    print(
                        f"  #{d['rank']:03d} [{d['device_type']:<7}] {d['make']:<14} {d['model']:<32} "
                        f"{d['os_name']:<12} {d['chip_name']:<26} {d['ram_gb']}GB/{d['storage_gb']}GB"
                    )


if __name__ == "__main__":
    main()
