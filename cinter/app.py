"""Cinter — Compression Cooling Technology (WZV) Full-Stack Top 100 AI Application."""

from __future__ import annotations

import json
import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from starlette.routing import Route

from cinter import __version__
from cinter.auth import (
    SESSION_COOKIE_NAME,
    complete_qr_passkey_session,
    get_current_user,
    get_oauth_provider_status,
    get_qr_passkey_session,
    issue_biometric_challenge,
    login_with_provider,
    logout_session,
    record_free_benchmark_usage,
    register_biometric_credential,
    set_biometric_2fa_enabled,
    start_qr_passkey_session,
    subscribe_pro_5,
    verify_biometric_assertion,
)
from cinter.benchmark import (
    list_benchmarks,
    render_vc_benchmark_markdown,
    run_ablation_suite,
    run_paired_benchmark,
)
from cinter.compression import CinterToggles
from cinter.db import CinterDB, DEFAULT_DB_PATH
from cinter.device_configs import (
    ensure_200_devices_and_configs_seeded,
    get_configs_summary,
    get_device_config_by_id,
    query_device_configs,
    save_config_override,
)
from cinter.devices import (
    autodetect_device,
    ensure_devices_seeded,
    get_active_device_profile,
    query_chips,
    query_device_makes,
    query_devices,
    query_hardware_analytics,
    query_operating_systems,
    save_active_device_profile,
)
from cinter.gateway import (
    compare_ais,
    compute_fleet_roi,
    delete_pipeline,
    dispatch_ai,
    get_integration_setup,
    handle_anthropic_proxy,
    handle_openai_proxy,
    list_dispatch_history,
    list_enriched_integrations,
    list_openai_proxy_models,
    list_pipelines,
    probe_local_runtimes,
    run_pipeline,
    save_pipeline,
    save_provider_config,
)
from cinter.giant_db import (
    ensure_giant_database_seeded,
    get_giant_summary,
    query_ai_models,
    query_giant_configs,
    render_mlx_ollama_tuning_bundle,
)
from cinter.queen_bridge import list_queen_bees, read_queen_hive_pulse
from cinter.registry import TOP_100_AIS
from cinter.stripe_billing import (
    create_stripe_checkout_session,
    create_stripe_portal_session,
    get_stripe_config,
    handle_stripe_webhook_event,
)
from cinter.swarm import dispatch_swarm, list_swarm_history
from cinter.terminal import (
    clear_tier0_cache,
    detect_local_runners,
    execute_local_terminal,
    list_terminal_history,
    run_live_ab_terminal,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_INDEX = Path(__file__).resolve().parent / "web" / "index.html"
WEB_LANDING = Path(__file__).resolve().parent / "web" / "landing.html"
WEB_QUEEN = Path(__file__).resolve().parent / "web" / "queen.html"
WEB_PASSKEY_QR = Path(__file__).resolve().parent / "web" / "passkey_qr.html"
WEB_VERIFY = Path(__file__).resolve().parent / "web" / "verify.html"
WEB_BROCHURE = Path(__file__).resolve().parent / "web" / "brochure.html"
BROCHURE_PDF = ROOT_DIR / "Cinter_One_Page_Brochure.pdf"
ASSETS_DIR = ROOT_DIR / "assets"


async def _parse_json_object(request: Request, *, allow_empty: bool = False) -> dict[str, Any]:
    raw = await request.body()
    if not raw.strip():
        if allow_empty:
            return {}
        raise ValueError("Request body must be a JSON object.")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON body: {exc.msg}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("Request body must be a JSON object.")
    return parsed


def _parse_toggles(raw_toggles: Any) -> CinterToggles:
    if raw_toggles is None:
        return CinterToggles()
    if not isinstance(raw_toggles, dict):
        raise ValueError("'toggles' must be a JSON object.")
    try:
        return CinterToggles(**raw_toggles)
    except ValidationError as exc:
        raise ValueError(f"Invalid toggles payload: {exc.errors()[0]['msg']}") from exc


def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> Starlette:
    db = CinterDB(db_path)

    async def waitlist_join(request: Request) -> Response:
        import re as _re

        try:
            body = await request.json()
        except Exception:
            body = {}
        email = str((body or {}).get("email", "")).strip().lower() if isinstance(body, dict) else ""
        if len(email) > 254 or not _re.fullmatch(r"[a-z0-9._%+\-]+@[a-z0-9\-]+(\.[a-z0-9\-]+)*\.[a-z]{2,}", email):
            return JSONResponse({"ok": False, "error": "invalid_email"}, status_code=400)
        created = db.add_waitlist_lead(email, str(body.get("source", "web")))
        return JSONResponse({"ok": True, "duplicate": not created}, status_code=201 if created else 200)
    ensure_devices_seeded(db)
    ensure_200_devices_and_configs_seeded(db)
    ensure_giant_database_seeded(db)

    # --- PAGES & BRAND ASSETS ---
    async def index(_request: Request) -> HTMLResponse:
        return HTMLResponse(WEB_INDEX.read_text(encoding="utf-8"))

    async def landing_page(_request: Request) -> HTMLResponse:
        return HTMLResponse(WEB_LANDING.read_text(encoding="utf-8"))

    async def queen_page(_request: Request) -> HTMLResponse:
        return HTMLResponse(WEB_QUEEN.read_text(encoding="utf-8"))

    async def queen_manifest(_request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "name": "Queen Bee — Cinter WZV 60-Agent Hive",
                "short_name": "Queen Bee",
                "start_url": "/queen",
                "display": "standalone",
                "background_color": "#070A10",
                "theme_color": "#0088FF",
                "icons": [
                    {"src": "/assets/cinter_logo.jpg", "sizes": "512x512", "type": "image/jpeg"},
                ],
            }
        )

    async def passkey_qr_page(_request: Request) -> HTMLResponse:
        return HTMLResponse(WEB_PASSKEY_QR.read_text(encoding="utf-8"))

    async def verify_page(_request: Request) -> HTMLResponse:
        return HTMLResponse(WEB_VERIFY.read_text(encoding="utf-8"))

    async def brochure(_request: Request) -> HTMLResponse:
        return HTMLResponse(WEB_BROCHURE.read_text(encoding="utf-8"))

    async def brochure_pdf(_request: Request) -> FileResponse:
        return FileResponse(BROCHURE_PDF, media_type="application/pdf", filename="Cinter_One_Page_Brochure.pdf")

    async def asset_svg(_request: Request) -> FileResponse:
        return FileResponse(ASSETS_DIR / "cinter_logo.svg", media_type="image/svg+xml")

    async def asset_jpg(_request: Request) -> FileResponse:
        return FileResponse(ASSETS_DIR / "cinter_logo.jpg", media_type="image/jpeg")

    # --- HEALTH & SYSTEM OVERVIEW ---
    async def health(_request: Request) -> JSONResponse:
        history = list_terminal_history(db, limit=1)
        ai_hist = list_dispatch_history(db, limit=1)
        catalog = list_enriched_integrations(db)
        active_dev = get_active_device_profile(db)
        return JSONResponse(
            {
                "service": "Cinter — Compression Cooling Technology (Top 100 AI & Top 100 Devices Platform)",
                "monogram": "WZV",
                "version": __version__,
                "db_path": str(db.db_path),
                "runners": detect_local_runners(),
                "cache": history["cache"],
                "top_100": {
                    "total": len(TOP_100_AIS),
                    "status_counts": catalog["status_counts"],
                    "dispatch_stats": ai_hist["stats"],
                },
                "active_device": {
                    "selection_mode": active_dev["selection_mode"],
                    "device_id": active_dev["device_id"],
                    "device_type": active_dev["device_type"],
                    "os_id": active_dev["os_id"],
                    "os_name": active_dev["os_name"],
                    "make": active_dev["effective_specs"]["make"],
                    "model": active_dev["effective_specs"]["model"],
                    "chip": active_dev["effective_specs"]["chip"],
                    "ram_gb": active_dev["effective_specs"]["ram_gb"],
                    "storage_gb": active_dev["effective_specs"]["storage_gb"],
                    "ui_layout": active_dev["cooling_config"]["ui_layout"],
                },
                "proxy_endpoints": {
                    "openai_chat": "/v1/chat/completions",
                    "openai_models": "/v1/models",
                    "anthropic_messages": "/v1/messages",
                },
            }
        )

    # --- TOP 100 DEVICES, TOP 5 OS, CHIPS & AUTO-DETECT ---
    async def os_list(_request: Request) -> JSONResponse:
        os_rows = query_operating_systems(db)
        return JSONResponse({"count": len(os_rows), "operating_systems": os_rows})

    async def chips_list(request: Request) -> JSONResponse:
        vendor = request.query_params.get("vendor")
        rows = query_chips(db, vendor=vendor)
        return JSONResponse({"count": len(rows), "chips": rows})

    async def devices_makes(_request: Request) -> JSONResponse:
        rows = query_device_makes(db)
        return JSONResponse({"count": len(rows), "makes": rows})

    async def devices_analytics(_request: Request) -> JSONResponse:
        return JSONResponse(query_hardware_analytics(db))

    async def devices_list(request: Request) -> JSONResponse:
        qp = request.query_params
        try:
            min_ram = int(qp["min_ram_gb"]) if qp.get("min_ram_gb") else None
            min_storage = int(qp["min_storage_gb"]) if qp.get("min_storage_gb") else None
            limit = int(qp.get("limit", "250"))
        except ValueError:
            return JSONResponse({"error": "Invalid numeric query parameter (min_ram_gb, min_storage_gb, or limit)."}, status_code=400)
        res = query_devices(
            db,
            device_type=qp.get("device_type"),
            os_id=qp.get("os_id"),
            make=qp.get("make"),
            chip_id=qp.get("chip_id"),
            min_ram_gb=min_ram,
            min_storage_gb=min_storage,
            search=qp.get("search"),
            sort_by=qp.get("sort_by", "rank"),
            order=qp.get("order", "asc"),
            limit=limit,
        )
        return JSONResponse(res)

    async def devices_autodetect(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request, allow_empty=True)
            persist = bool(payload.get("persist", True))
            result = autodetect_device(db, client_hints=payload, persist=persist)
            result["active_profile"] = get_active_device_profile(db)
            return JSONResponse(result)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def devices_profile_get(_request: Request) -> JSONResponse:
        return JSONResponse(get_active_device_profile(db))

    async def devices_profile_save(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            updated = save_active_device_profile(db, payload)
            return JSONResponse(updated)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- 3,600+ EXACT DEVICE CONFIG FILES & MANUAL OVERRIDES ---
    async def configs_summary(_request: Request) -> JSONResponse:
        return JSONResponse(get_configs_summary(db))

    async def configs_list(request: Request) -> JSONResponse:
        qp = request.query_params
        try:
            limit = int(qp.get("limit", "50"))
        except ValueError:
            return JSONResponse({"error": "Invalid 'limit' query parameter."}, status_code=400)
        res = query_device_configs(
            db,
            device_id=qp.get("device_id"),
            device_group=qp.get("device_group"),
            runtime=qp.get("runtime"),
            power_profile=qp.get("power_profile"),
            search=qp.get("search"),
            limit=limit,
        )
        return JSONResponse(res)

    async def config_override_save(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            updated = save_config_override(db, payload)
            return JSONResponse(updated)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def config_download(request: Request) -> Response:
        cfg_id = request.path_params["config_id"]
        fmt = request.query_params.get("format", "json").strip().lower()
        cfg = get_device_config_by_id(db, cfg_id)
        if not cfg:
            return JSONResponse({"error": f"Config '{cfg_id}' not found."}, status_code=404)
        if fmt == "toml":
            return PlainTextResponse(
                cfg["config_toml"],
                media_type="application/toml; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{cfg_id}.toml"'},
            )
        if fmt == "env":
            return PlainTextResponse(
                cfg["env_script"],
                media_type="text/plain; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{cfg_id}.env"'},
            )
        return PlainTextResponse(
            cfg["config_json"],
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{cfg_id}.json"'},
        )

    # --- GOOGLE & APPLE SIGN-IN + $5/MO CONSUMER SUBSCRIPTION ---
    async def auth_providers(request: Request) -> JSONResponse:
        host_url = f"{request.url.scheme}://{request.url.netloc}"
        return JSONResponse(get_oauth_provider_status(host_url=host_url))

    async def auth_me(request: Request) -> JSONResponse:
        token = request.cookies.get(SESSION_COOKIE_NAME)
        user = get_current_user(db, token)
        return JSONResponse({"authenticated": bool(user), "user": user})

    async def auth_login(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            res = login_with_provider(
                db,
                provider=str(payload.get("provider", "")),
                email=str(payload.get("email", "")),
                display_name=payload.get("display_name"),
            )
            resp = JSONResponse({"authenticated": True, "user": res["user"]})
            resp.set_cookie(
                SESSION_COOKIE_NAME,
                res["token"],
                httponly=True,
                samesite="lax",
                max_age=30 * 24 * 3600,
                path="/",
            )
            return resp
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def auth_logout(request: Request) -> JSONResponse:
        token = request.cookies.get(SESSION_COOKIE_NAME)
        logout_session(db, token)
        resp = JSONResponse({"authenticated": False, "logged_out": True})
        resp.delete_cookie(SESSION_COOKIE_NAME, path="/")
        return resp

    async def billing_subscribe(request: Request) -> JSONResponse:
        token = request.cookies.get(SESSION_COOKIE_NAME)
        user = get_current_user(db, token)
        if not user:
            return JSONResponse({"error": "Sign in with Google, Apple, or GitHub first to activate the $5/mo plan."}, status_code=401)
        try:
            payload = await _parse_json_object(request, allow_empty=True)
            billing_provider = str(payload.get("billing_provider") or "cinter_direct").strip()[:40]
            sub = subscribe_pro_5(db, user["id"], billing_provider=billing_provider)
            return JSONResponse(sub)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- STRIPE CHECKOUT ($5/MO), BILLING PORTAL & HMAC-VERIFIED WEBHOOKS ---
    async def billing_status(_request: Request) -> JSONResponse:
        return JSONResponse(get_stripe_config())

    async def billing_checkout(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse(
                {"error": "Sign in passwordless with Google, Apple, or GitHub first to start $5/mo Stripe Checkout."},
                status_code=401,
            )
        try:
            host_url = f"{request.url.scheme}://{request.url.netloc}"
            res = await create_stripe_checkout_session(user=user, host_url=host_url)
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def billing_portal(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse({"error": "Sign in first to open the Stripe Billing Portal."}, status_code=401)
        try:
            host_url = f"{request.url.scheme}://{request.url.netloc}"
            res = await create_stripe_portal_session(db, user=user, host_url=host_url)
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def billing_webhook(request: Request) -> JSONResponse:
        raw_body = await request.body()
        sig_header = request.headers.get("stripe-signature", "")
        try:
            res = handle_stripe_webhook_event(db, raw_body, sig_header)
            return JSONResponse(res)
        except PermissionError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- OPTIONAL 2FA BIOMETRICS (WEBAUTHN / TOUCH ID / FACE ID PASSKEY) ---
    async def biometric_challenge(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse({"error": "Sign in first to configure optional 2FA biometrics."}, status_code=401)
        try:
            payload = await _parse_json_object(request, allow_empty=True)
            purpose = str(payload.get("purpose", "register")).strip().lower()
            res = issue_biometric_challenge(db, user["id"], purpose=purpose)
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def biometric_register(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse({"error": "Sign in first to register a biometric passkey."}, status_code=401)
        try:
            payload = await _parse_json_object(request)
            res = register_biometric_credential(
                db,
                user_id=user["id"],
                challenge=str(payload.get("challenge", "")),
                credential_id=str(payload.get("credential_id", "")),
                public_key_b64=str(payload.get("public_key_b64", "")),
                label=str(payload.get("label") or "Touch ID / Face ID Passkey"),
                authenticator_type=str(payload.get("authenticator_type") or "platform"),
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def biometric_verify(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse({"error": "Sign in first to verify 2FA biometrics."}, status_code=401)
        try:
            payload = await _parse_json_object(request)
            res = verify_biometric_assertion(
                db,
                user_id=user["id"],
                challenge=str(payload.get("challenge", "")),
                credential_id=str(payload.get("credential_id", "")),
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def biometric_toggle(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse({"error": "Sign in first to change optional 2FA biometrics."}, status_code=401)
        try:
            payload = await _parse_json_object(request)
            enabled = bool(payload.get("enabled", False))
            updated = set_biometric_2fa_enabled(db, user["id"], enabled)
            return JSONResponse({"biometric_2fa_enabled": updated["biometric_2fa_enabled"], "user": updated})
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- CROSS-DEVICE QR CODE PASSKEY ENROLLMENT ---
    async def passkey_qr_start(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse({"error": "Sign in first to generate a Passkey QR code."}, status_code=401)
        host_url = f"{request.url.scheme}://{request.url.netloc}"
        res = start_qr_passkey_session(db, user["id"], host_url=host_url)
        return JSONResponse(res)

    async def passkey_qr_status(request: Request) -> JSONResponse:
        session_id = request.path_params["session_id"]
        sess = get_qr_passkey_session(db, session_id)
        if not sess:
            return JSONResponse({"error": f"QR passkey session '{session_id}' not found."}, status_code=404)
        return JSONResponse(sess)

    async def passkey_qr_complete(request: Request) -> JSONResponse:
        session_id = request.path_params["session_id"]
        try:
            payload = await _parse_json_object(request)
            res = complete_qr_passkey_session(
                db,
                session_id=session_id,
                credential_id=str(payload.get("credential_id", "")),
                public_key_b64=str(payload.get("public_key_b64", "")),
                device_label=str(payload.get("device_label") or "Mobile Phone Passkey (QR)"),
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- FREE ACCOUNT BENCHMARK (HERO LANDING PAGE) ---
    async def benchmark_free(request: Request) -> JSONResponse:
        user = get_current_user(db, request.cookies.get(SESSION_COOKIE_NAME))
        if not user:
            return JSONResponse(
                {"error": "Create a free passwordless account with Google, Apple, or GitHub to run your Free Benchmark."},
                status_code=401,
            )
        try:
            payload = await _parse_json_object(request, allow_empty=True)
            toggles = _parse_toggles(payload.get("toggles"))
            bench = run_paired_benchmark(db, toggles)
            updated_user = record_free_benchmark_usage(db, user["id"])
            active_dev = get_active_device_profile(db)
            return JSONResponse(
                {
                    "tier": "pro" if updated_user["is_pro"] else "free",
                    "benchmark": bench,
                    "device": f"{active_dev['effective_specs']['make']} {active_dev['effective_specs']['model']}",
                    "user": updated_user,
                }
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- 60-AGENT 3-TIER GENERATIVE AI SWARM (1 CALL) ---
    async def swarm_dispatch(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            prompt = str(payload.get("prompt", "")).strip()
            total_agents = int(payload.get("total_agents", 60))
            toggles = _parse_toggles(payload.get("toggles"))
            active_dev = get_active_device_profile(db)
            dev_name = str(payload.get("device_name") or f"{active_dev['effective_specs']['make']} {active_dev['effective_specs']['model']}")
            res = dispatch_swarm(
                db,
                prompt=prompt,
                total_agents=total_agents,
                toggles=toggles,
                device_name=dev_name,
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def swarm_history(request: Request) -> JSONResponse:
        try:
            limit = int(request.query_params.get("limit", "20"))
        except ValueError:
            return JSONResponse({"error": "Invalid 'limit' query parameter."}, status_code=400)
        return JSONResponse({"runs": list_swarm_history(db, limit=limit)})

    # --- QUEEN BEE (QUEENIE) LIVE HIVE BRIDGE ---
    async def queen_pulse(_request: Request) -> JSONResponse:
        return JSONResponse(read_queen_hive_pulse(db))

    async def queen_bees(request: Request) -> JSONResponse:
        qp = request.query_params
        try:
            limit = int(qp.get("limit", "60"))
        except ValueError:
            return JSONResponse({"error": "Invalid 'limit' query parameter."}, status_code=400)
        return JSONResponse(list_queen_bees(venture=qp.get("venture"), search=qp.get("search"), limit=limit))

    # --- GIANT DATABASE (120 AI MODELS × 205 DEVICES × 100 CONFIGS/DEVICE = 20,500 MLX/OLLAMA CONFIGS) ---
    async def giant_summary(_request: Request) -> JSONResponse:
        return JSONResponse(get_giant_summary(db))

    async def giant_models(request: Request) -> JSONResponse:
        qp = request.query_params
        try:
            max_p = float(qp["max_params_b"]) if qp.get("max_params_b") else None
            limit = int(qp.get("limit", "120"))
        except ValueError:
            return JSONResponse({"error": "Invalid numeric query parameter."}, status_code=400)
        mlx_only = qp.get("mlx_only", "").lower() in ("1", "true", "yes")
        return JSONResponse(
            query_ai_models(
                db,
                family=qp.get("family"),
                modality=qp.get("modality"),
                mlx_only=mlx_only,
                max_params_b=max_p,
                search=qp.get("search"),
                limit=limit,
            )
        )

    async def giant_configs(request: Request) -> JSONResponse:
        qp = request.query_params
        try:
            limit = int(qp.get("limit", "60"))
        except ValueError:
            return JSONResponse({"error": "Invalid 'limit' query parameter."}, status_code=400)
        fits_only = qp.get("fits_only", "").lower() in ("1", "true", "yes")
        return JSONResponse(
            query_giant_configs(
                db,
                device_id=qp.get("device_id"),
                model_id=qp.get("model_id"),
                engine=qp.get("engine"),
                fits_only=fits_only,
                search=qp.get("search"),
                limit=limit,
            )
        )

    async def giant_config_tune(request: Request) -> JSONResponse:
        cid = request.path_params["config_id"]
        bundle = render_mlx_ollama_tuning_bundle(db, cid)
        if not bundle:
            return JSONResponse({"error": f"Giant config '{cid}' not found."}, status_code=404)
        return JSONResponse(bundle)

    # --- TOP 100 AI REGISTRY & CONFIGURATION ---
    async def integrations_list(request: Request) -> JSONResponse:
        qp = request.query_params
        proxy_only = qp.get("proxy_only", "").lower() in ("1", "true", "yes")
        data = list_enriched_integrations(
            db,
            category=qp.get("category"),
            protocol=qp.get("protocol"),
            search=qp.get("search"),
            proxy_only=proxy_only,
        )
        return JSONResponse(data)

    async def integrations_probe(_request: Request) -> JSONResponse:
        results = await probe_local_runtimes(db)
        return JSONResponse(
            {
                "probed": len(results),
                "online_count": sum(1 for r in results if r["reachable"]),
                "runtimes": results,
            }
        )

    async def integration_get_config(request: Request) -> JSONResponse:
        provider_id = request.path_params["provider_id"]
        try:
            host_url = f"{request.url.scheme}://{request.url.netloc}"
            snippets = get_integration_setup(provider_id, host_url=host_url)
            return JSONResponse(snippets)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=404)

    async def integration_save_config(request: Request) -> JSONResponse:
        provider_id = request.path_params["provider_id"]
        try:
            payload = await _parse_json_object(request)
            custom_headers = payload.get("custom_headers")
            if custom_headers is not None and not isinstance(custom_headers, dict):
                raise ValueError("'custom_headers' must be a JSON object.")
            updated = save_provider_config(
                db,
                provider_id,
                enabled=bool(payload.get("enabled", True)),
                api_key=payload.get("api_key"),
                base_url=payload.get("base_url"),
                model_override=payload.get("model_override"),
                custom_headers=custom_headers,
                clear_api_key=bool(payload.get("clear_api_key", False)),
            )
            return JSONResponse(updated)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- UNIVERSAL AI DISPATCH, MULTI-AI ARENA & HISTORY ---
    async def ai_dispatch(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            provider_id = str(payload.get("provider_id", "openai")).strip().lower()
            toggles = _parse_toggles(payload.get("toggles"))
            messages = payload.get("messages")
            if messages is None:
                prompt = str(payload.get("prompt", "")).strip()
                if not prompt:
                    raise ValueError("Provide either 'prompt' or non-empty 'messages'.")
                messages = [{"role": "user", "content": prompt}]
            elif not isinstance(messages, list) or not messages:
                raise ValueError("'messages' must be a non-empty list.")

            res = await dispatch_ai(
                db,
                provider_id=provider_id,
                messages=messages,
                toggles=toggles,
                model=payload.get("model"),
                system=payload.get("system"),
                tool_calls=payload.get("tool_calls"),
                max_tokens=int(payload.get("max_tokens", 512)),
                temperature=payload.get("temperature"),
                channel=str(payload.get("channel", "playground")),
                prefer_live=bool(payload.get("prefer_live", False)),
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def ai_compare(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            providers = payload.get("provider_ids")
            if not isinstance(providers, list) or not providers:
                raise ValueError("'provider_ids' must be a non-empty list of AI integration IDs.")
            prompt = str(payload.get("prompt", "")).strip()
            toggles = _parse_toggles(payload.get("toggles"))
            res = await compare_ais(
                db,
                provider_ids=[str(p) for p in providers],
                prompt=prompt,
                system=payload.get("system"),
                toggles=toggles,
                prefer_live=bool(payload.get("prefer_live", False)),
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def ai_history(request: Request) -> JSONResponse:
        try:
            limit = int(request.query_params.get("limit", "30"))
        except ValueError:
            return JSONResponse({"error": "Invalid 'limit' query parameter."}, status_code=400)
        return JSONResponse(list_dispatch_history(db, limit=max(1, min(limit, 150))))

    # --- MULTI-AI COMPRESSION PIPELINES ---
    async def pipelines_list(_request: Request) -> JSONResponse:
        return JSONResponse({"pipelines": list_pipelines(db)})

    async def pipelines_save(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            res = save_pipeline(
                db,
                name=str(payload.get("name", "")),
                description=str(payload.get("description", "")),
                steps=payload.get("steps") or [],
                pipeline_id=payload.get("id"),
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def pipelines_delete(request: Request) -> JSONResponse:
        pid = request.path_params["pipeline_id"]
        deleted = delete_pipeline(db, pid)
        if not deleted:
            return JSONResponse({"error": f"Pipeline '{pid}' not found."}, status_code=404)
        return JSONResponse({"deleted": True, "id": pid})

    async def pipelines_run(request: Request) -> JSONResponse:
        pid = request.path_params["pipeline_id"]
        try:
            payload = await _parse_json_object(request)
            toggles = _parse_toggles(payload.get("toggles"))
            res = await run_pipeline(
                db,
                pipeline_id=pid,
                input_prompt=str(payload.get("prompt", "")),
                toggles=toggles,
                prefer_live=bool(payload.get("prefer_live", False)),
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- TOP 100 FLEET ROI CALCULATOR ---
    async def roi_calculate(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request, allow_empty=True)
            toggles = _parse_toggles(payload.get("toggles"))
            res = compute_fleet_roi(
                engineers=int(payload.get("engineers", 100)),
                prompts_per_dev_day=int(payload.get("prompts_per_dev_day", 120)),
                avg_tokens_per_prompt=int(payload.get("avg_tokens_per_prompt", 6500)),
                provider_ids=payload.get("provider_ids"),
                toggles=toggles,
            )
            return JSONResponse(res)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    # --- DROP-IN OPENAI & ANTHROPIC UNIVERSAL COOLING PROXY ---
    async def proxy_models(_request: Request) -> JSONResponse:
        return JSONResponse(list_openai_proxy_models())

    async def proxy_openai_chat(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            headers_lower = {k.lower(): v for k, v in request.headers.items()}
            body, resp_headers, status_code = await handle_openai_proxy(db, payload, headers=headers_lower)
            return JSONResponse(body, status_code=status_code, headers=resp_headers)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": {"message": str(exc), "type": "invalid_request_error"}}, status_code=400)

    async def proxy_anthropic_messages(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            headers_lower = {k.lower(): v for k, v in request.headers.items()}
            body, resp_headers, status_code = await handle_anthropic_proxy(db, payload, headers=headers_lower)
            return JSONResponse(body, status_code=status_code, headers=resp_headers)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"type": "error", "error": {"type": "invalid_request_error", "message": str(exc)}}, status_code=400)

    # --- LOCAL TERMINAL (`claude`, `agy`, `shell`, + detected AI CLIs) ---
    async def terminal_exec(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            runner = str(payload.get("runner", "shell")).strip().lower()
            cmd = str(payload.get("input", "")).strip()
            cwd = payload.get("cwd")
            timeout_s = int(payload.get("timeout_s", 45))
            toggles = _parse_toggles(payload.get("toggles"))
            result = execute_local_terminal(
                db,
                runner=runner,
                prompt_or_cmd=cmd,
                cwd=cwd,
                toggles=toggles,
                timeout_s=timeout_s,
            )
            return JSONResponse(result)
        except (ValueError, TypeError, FileNotFoundError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def terminal_ab(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request)
            runner = str(payload.get("runner", "shell")).strip().lower()
            cmd = str(payload.get("input", "")).strip()
            cwd = payload.get("cwd")
            toggles = _parse_toggles(payload.get("toggles"))
            result = run_live_ab_terminal(
                db,
                runner=runner,
                prompt_or_cmd=cmd,
                cwd=cwd,
                toggles=toggles,
            )
            return JSONResponse(result)
        except (ValueError, TypeError, FileNotFoundError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def terminal_history(request: Request) -> JSONResponse:
        try:
            limit = int(request.query_params.get("limit", "25"))
        except ValueError:
            return JSONResponse({"error": "Invalid 'limit' query parameter."}, status_code=400)
        return JSONResponse(list_terminal_history(db, limit=max(1, min(limit, 100))))

    async def cache_clear(_request: Request) -> JSONResponse:
        deleted = clear_tier0_cache(db)
        return JSONResponse({"cleared_entries": deleted})

    # --- PAIRED A/B BENCHMARKS & VC REPORTS ---
    async def benchmarks_run(request: Request) -> JSONResponse:
        try:
            payload = await _parse_json_object(request, allow_empty=True)
            toggles = _parse_toggles(payload.get("toggles"))
            result = run_paired_benchmark(db, toggles)
            return JSONResponse(result)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def benchmarks_ablation(_request: Request) -> JSONResponse:
        matrix = run_ablation_suite(db)
        return JSONResponse({"runs": matrix, "count": len(matrix)})

    async def benchmarks_history(request: Request) -> JSONResponse:
        try:
            limit = int(request.query_params.get("limit", "20"))
        except ValueError:
            return JSONResponse({"error": "Invalid 'limit' query parameter."}, status_code=400)
        return JSONResponse({"runs": list_benchmarks(db, limit=max(1, min(limit, 100)))})

    async def benchmarks_report_md(_request: Request) -> PlainTextResponse:
        md = render_vc_benchmark_markdown(db)
        return PlainTextResponse(
            md,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'inline; filename="cinter_vc_baseline.md"'},
        )

    async def benchmarks_report_json(_request: Request) -> JSONResponse:
        runs = list_benchmarks(db, limit=1)
        latest = runs[0] if runs else run_paired_benchmark(db, CinterToggles())
        return JSONResponse(latest)

    routes = [
        Route("/", index, methods=["GET"]),
        Route("/landing", landing_page, methods=["GET"]),
        Route("/queen", queen_page, methods=["GET"]),
        Route("/queen/manifest.json", queen_manifest, methods=["GET"]),
        Route("/passkey/qr/{session_id}", passkey_qr_page, methods=["GET"]),
        Route("/verify", verify_page, methods=["GET"]),
        Route("/brochure", brochure, methods=["GET"]),
        Route("/brochure.pdf", brochure_pdf, methods=["GET"]),
        Route("/assets/cinter_logo.svg", asset_svg, methods=["GET"]),
        Route("/assets/cinter_logo.jpg", asset_jpg, methods=["GET"]),
        Route("/api/health", health, methods=["GET"]),
        Route("/api/waitlist", waitlist_join, methods=["POST"]),
        # Passwordless Google, Apple & GitHub Sign-In + Optional 2FA Biometrics + Free Benchmark + $5/mo Pro
        Route("/api/auth/providers", auth_providers, methods=["GET"]),
        Route("/api/auth/me", auth_me, methods=["GET"]),
        Route("/api/auth/login", auth_login, methods=["POST"]),
        Route("/api/auth/logout", auth_logout, methods=["POST"]),
        Route("/api/auth/biometric/challenge", biometric_challenge, methods=["POST"]),
        Route("/api/auth/biometric/register", biometric_register, methods=["POST"]),
        Route("/api/auth/biometric/verify", biometric_verify, methods=["POST"]),
        Route("/api/auth/biometric/toggle", biometric_toggle, methods=["POST"]),
        Route("/api/auth/passkey/qr/start", passkey_qr_start, methods=["POST"]),
        Route("/api/auth/passkey/qr/{session_id}/status", passkey_qr_status, methods=["GET"]),
        Route("/api/auth/passkey/qr/{session_id}/complete", passkey_qr_complete, methods=["POST"]),
        Route("/api/billing/status", billing_status, methods=["GET"]),
        Route("/api/billing/checkout", billing_checkout, methods=["POST"]),
        Route("/api/billing/portal", billing_portal, methods=["POST"]),
        Route("/api/billing/webhook", billing_webhook, methods=["POST"]),
        Route("/api/billing/subscribe", billing_subscribe, methods=["POST"]),
        Route("/api/benchmarks/free", benchmark_free, methods=["POST"]),
        # 60-Agent 3-Tier Generative AI Swarm & Queen Bee Live Hive
        Route("/api/swarm/dispatch", swarm_dispatch, methods=["POST"]),
        Route("/api/swarm/history", swarm_history, methods=["GET"]),
        Route("/api/queen/pulse", queen_pulse, methods=["GET"]),
        Route("/api/queen/bees", queen_bees, methods=["GET"]),
        # Giant Database: 120 AI Models × 205 Devices × 100 Configs/Device (20,500 MLX/Ollama Configs)
        Route("/api/giant/summary", giant_summary, methods=["GET"]),
        Route("/api/giant/models", giant_models, methods=["GET"]),
        Route("/api/giant/configs", giant_configs, methods=["GET"]),
        Route("/api/giant/configs/{config_id}/tune", giant_config_tune, methods=["GET"]),
        # Top 200 Devices (100 Phones/Tablets + 100 Laptops/Gaming Desktops), Top 5 OS, Chips & 3,600 Configs
        Route("/api/os", os_list, methods=["GET"]),
        Route("/api/chips", chips_list, methods=["GET"]),
        Route("/api/devices", devices_list, methods=["GET"]),
        Route("/api/devices/makes", devices_makes, methods=["GET"]),
        Route("/api/devices/analytics", devices_analytics, methods=["GET"]),
        Route("/api/devices/autodetect", devices_autodetect, methods=["POST"]),
        Route("/api/devices/profile", devices_profile_get, methods=["GET"]),
        Route("/api/devices/profile", devices_profile_save, methods=["POST"]),
        Route("/api/configs/summary", configs_summary, methods=["GET"]),
        Route("/api/configs", configs_list, methods=["GET"]),
        Route("/api/configs/override", config_override_save, methods=["POST"]),
        Route("/api/configs/{config_id}/download", config_download, methods=["GET"]),
        # Top 100 AI Integrations
        Route("/api/integrations", integrations_list, methods=["GET"]),
        Route("/api/integrations/probe", integrations_probe, methods=["GET"]),
        Route("/api/integrations/{provider_id}/config", integration_get_config, methods=["GET"]),
        Route("/api/integrations/{provider_id}/config", integration_save_config, methods=["POST"]),
        # Universal Dispatch, Arena & History
        Route("/api/ai/dispatch", ai_dispatch, methods=["POST"]),
        Route("/api/ai/compare", ai_compare, methods=["POST"]),
        Route("/api/ai/history", ai_history, methods=["GET"]),
        # Multi-AI Pipelines & Fleet ROI
        Route("/api/pipelines", pipelines_list, methods=["GET"]),
        Route("/api/pipelines", pipelines_save, methods=["POST"]),
        Route("/api/pipelines/{pipeline_id}", pipelines_delete, methods=["DELETE"]),
        Route("/api/pipelines/{pipeline_id}/run", pipelines_run, methods=["POST"]),
        Route("/api/roi/calculate", roi_calculate, methods=["POST"]),
        # Drop-In OpenAI & Anthropic Universal Cooling Proxy
        Route("/v1/models", proxy_models, methods=["GET"]),
        Route("/v1/chat/completions", proxy_openai_chat, methods=["POST"]),
        Route("/v1/messages", proxy_anthropic_messages, methods=["POST"]),
        # Local Terminal & Tier-0 Cache
        Route("/api/terminal/exec", terminal_exec, methods=["POST"]),
        Route("/api/terminal/ab", terminal_ab, methods=["POST"]),
        Route("/api/terminal/history", terminal_history, methods=["GET"]),
        Route("/api/cache/clear", cache_clear, methods=["POST"]),
        # Paired A/B Benchmarks
        Route("/api/benchmarks/run", benchmarks_run, methods=["POST"]),
        Route("/api/benchmarks/ablation", benchmarks_ablation, methods=["POST"]),
        Route("/api/benchmarks/history", benchmarks_history, methods=["GET"]),
        Route("/api/benchmarks/report.md", benchmarks_report_md, methods=["GET"]),
        Route("/api/benchmarks/report.json", benchmarks_report_json, methods=["GET"]),
    ]

    rate_limit_rpm = int(os.environ.get("CINTER_RATE_LIMIT_RPM", "360"))
    rate_buckets: dict[str, deque[float]] = defaultdict(deque)

    class _CinterSecurityMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next: Any) -> Response:
            cl = request.headers.get("content-length")
            if cl and cl.isdigit() and int(cl) > 524288:
                return JSONResponse({"error": "Payload exceeds 512 KiB security cap"}, status_code=413)
            if rate_limit_rpm > 0 and request.url.path != "/api/health":
                ip = request.client.host if request.client else "local"
                now_m = time.monotonic()
                q = rate_buckets[ip]
                while q and (now_m - q[0]) > 60.0:
                    q.popleft()
                if len(q) >= rate_limit_rpm:
                    return JSONResponse({"error": "Rate limit exceeded"}, status_code=429, headers={"Retry-After": "60"})
                q.append(now_m)
            resp = await call_next(request)
            resp.headers["X-WZV-Entity"] = "WZV"
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["X-Frame-Options"] = "DENY"
            resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
            resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
            return resp

    app = Starlette(debug=False, routes=routes)
    app.add_middleware(_CinterSecurityMiddleware)
    app.state.db = db
    return app


app = create_app()
