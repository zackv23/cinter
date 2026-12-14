"""Real Stripe Checkout, Billing Portal, and HMAC-SHA256 Webhook Engine for Cinter ($5/mo).

Loads optional `.env` from `/Users/zack/developer/cinter/.env` without ever logging secrets.
Uses direct `httpx` REST calls to `https://api.stripe.com/v1/*` and strict constant-time
HMAC-SHA256 signature verification (`Stripe-Signature: t=...,v1=...`).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

from cinter.auth import PRO_PLAN_ID, PRO_PRICE_MONTHLY_USD, _load_user_with_biometrics
from cinter.db import CinterDB, utc_now

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"
STRIPE_API_BASE = "https://api.stripe.com/v1"


def load_cinter_dotenv() -> None:
    """Safely load KEY=VALUE pairs from repo `.env` into os.environ (does not overwrite existing env)."""
    if not ENV_FILE.exists():
        return
    for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def get_stripe_config() -> dict[str, Any]:
    load_cinter_dotenv()
    secret = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    pub = os.environ.get("STRIPE_PUBLISHABLE_KEY", "").strip()
    price_id = os.environ.get("STRIPE_PRICE_ID", "").strip()
    wh_secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip()
    checkout_link = os.environ.get("CINTER_STRIPE_CHECKOUT_URL", "").strip()

    if secret.startswith("sk_live_"):
        mode = "live"
    elif secret.startswith("sk_test_") or secret.startswith("rk_test_"):
        mode = "test"
    elif secret:
        mode = "custom"
    else:
        mode = "not_configured"

    stripe_bin = shutil.which("stripe", path="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin")
    return {
        "configured": bool(secret and price_id),
        "mode": mode,
        "has_secret_key": bool(secret),
        "has_publishable_key": bool(pub),
        "has_price_id": bool(price_id),
        "price_id": price_id or None,
        "has_webhook_secret": bool(wh_secret),
        "payment_link_url": checkout_link or None,
        "price_monthly_usd": PRO_PRICE_MONTHLY_USD,
        "currency": "usd",
        "stripe_cli_installed": bool(stripe_bin),
        "stripe_cli_path": stripe_bin,
        "webhook_endpoint": "/api/billing/webhook",
    }


def _stripe_secret() -> str:
    load_cinter_dotenv()
    return os.environ.get("STRIPE_SECRET_KEY", "").strip()


def _stripe_webhook_secret() -> str:
    load_cinter_dotenv()
    return os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip()


def _stripe_price_id() -> str:
    load_cinter_dotenv()
    return os.environ.get("STRIPE_PRICE_ID", "").strip()


def compute_stripe_signature(payload_bytes: bytes, secret: str, timestamp: int | None = None) -> str:
    """Compute a valid Stripe-Signature header (`t=<ts>,v1=<hex>`) for signing/testing."""
    ts = int(timestamp if timestamp is not None else time.time())
    signed_payload = f"{ts}.".encode("utf-8") + payload_bytes
    sig = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def verify_stripe_signature(
    payload_bytes: bytes,
    sig_header: str,
    secret: str,
    *,
    tolerance_seconds: int = 300,
) -> bool:
    """Verify official Stripe HMAC-SHA256 webhook signature with replay-window check."""
    if not sig_header or not secret:
        return False
    parts: dict[str, list[str]] = {}
    for item in sig_header.split(","):
        if "=" not in item:
            continue
        k, v = item.split("=", 1)
        parts.setdefault(k.strip(), []).append(v.strip())
    ts_list = parts.get("t") or []
    v1_list = parts.get("v1") or []
    if not ts_list or not v1_list or not ts_list[0].isdigit():
        return False
    ts = int(ts_list[0])
    if abs(int(time.time()) - ts) > tolerance_seconds:
        return False

    signed_payload = f"{ts}.".encode("utf-8") + payload_bytes
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, cand) for cand in v1_list)


async def create_stripe_checkout_session(
    *,
    user: dict[str, Any],
    host_url: str,
    http_client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Create a live/test Stripe Checkout Session for Cinter Pro ($5/mo recurring)."""
    secret = _stripe_secret()
    price_id = _stripe_price_id()
    cfg = get_stripe_config()

    if not secret or not price_id:
        if cfg["payment_link_url"]:
            return {
                "mode": "payment_link",
                "configured": True,
                "checkout_url": cfg["payment_link_url"],
                "session_id": None,
            }
        return {
            "mode": "not_configured",
            "configured": False,
            "checkout_url": None,
            "message": (
                "Stripe API keys not yet configured in /Users/zack/developer/cinter/.env. "
                "Run `stripe login` then `./scripts/setup_stripe_cinter.sh` to create the $5/mo price, webhook, and keys."
            ),
            "setup_script": str(ROOT_DIR / "scripts" / "setup_stripe_cinter.sh"),
        }

    base = host_url.rstrip("/")
    form_data = {
        "mode": "subscription",
        "line_items[0][price]": price_id,
        "line_items[0][quantity]": "1",
        "customer_email": user["email"],
        "client_reference_id": user["id"],
        "success_url": f"{base}/landing?checkout=success&session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base}/landing?checkout=canceled",
        "metadata[cinter_user_id]": user["id"],
        "metadata[cinter_plan_id]": PRO_PLAN_ID,
        "allow_promotion_codes": "true",
    }

    owns_client = http_client is None
    client = http_client or httpx.AsyncClient(timeout=15.0)
    try:
        resp = await client.post(
            f"{STRIPE_API_BASE}/checkout/sessions",
            data=form_data,
            headers={"Authorization": f"Bearer {secret}"},
        )
        body = resp.json()
        if resp.status_code >= 400:
            err_msg = (body.get("error") or {}).get("message") or f"Stripe API error {resp.status_code}"
            raise ValueError(err_msg)
        return {
            "mode": cfg["mode"],
            "configured": True,
            "session_id": body["id"],
            "checkout_url": body["url"],
        }
    finally:
        if owns_client:
            await client.aclose()


async def create_stripe_portal_session(
    db: CinterDB,
    *,
    user: dict[str, Any],
    host_url: str,
    http_client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    secret = _stripe_secret()
    if not secret:
        raise ValueError("Stripe is not configured in .env yet.")
    with db.connect() as conn:
        row = conn.execute(
            "SELECT stripe_customer_id FROM subscriptions WHERE user_id = ? AND stripe_customer_id != '' ORDER BY updated_at DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
    if not row or not row["stripe_customer_id"]:
        raise ValueError("No Stripe customer ID found for this account yet.")

    owns_client = http_client is None
    client = http_client or httpx.AsyncClient(timeout=15.0)
    try:
        resp = await client.post(
            f"{STRIPE_API_BASE}/billing_portal/sessions",
            data={
                "customer": row["stripe_customer_id"],
                "return_url": f"{host_url.rstrip('/')}/landing",
            },
            headers={"Authorization": f"Bearer {secret}"},
        )
        body = resp.json()
        if resp.status_code >= 400:
            err_msg = (body.get("error") or {}).get("message") or f"Stripe API error {resp.status_code}"
            raise ValueError(err_msg)
        return {"portal_url": body["url"], "session_id": body["id"]}
    finally:
        if owns_client:
            await client.aclose()


def handle_stripe_webhook_event(db: CinterDB, payload_bytes: bytes, sig_header: str) -> dict[str, Any]:
    """Verify Stripe webhook signature and apply subscription state transitions to SQLite."""
    wh_secret = _stripe_webhook_secret()
    if not wh_secret:
        raise PermissionError("STRIPE_WEBHOOK_SECRET is not configured in .env.")
    if not verify_stripe_signature(payload_bytes, sig_header, wh_secret):
        raise PermissionError("Invalid Stripe-Signature header.")

    try:
        event = json.loads(payload_bytes.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"Malformed Stripe webhook JSON: {exc}") from exc

    ev_type = str(event.get("type") or "")
    obj = (event.get("data") or {}).get("object") or {}
    now = utc_now()

    if ev_type == "checkout.session.completed":
        user_id = str(obj.get("client_reference_id") or (obj.get("metadata") or {}).get("cinter_user_id") or "").strip()
        email = str(obj.get("customer_email") or (obj.get("customer_details") or {}).get("email") or "").strip().lower()
        stripe_cust = str(obj.get("customer") or "").strip()
        stripe_sub = str(obj.get("subscription") or "").strip()
        stripe_sess = str(obj.get("id") or "").strip()

        with db.connect() as conn:
            u = None
            if user_id:
                u = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if u is None and email:
                u = conn.execute("SELECT * FROM users WHERE email = ? ORDER BY last_login_at DESC LIMIT 1", (email,)).fetchone()
            if u is None:
                return {"received": True, "handled": False, "reason": "matching_user_not_found", "event_type": ev_type}

            uid = u["id"]
            sub_id = f"sub_{uuid.uuid4().hex[:12]}"
            conn.execute(
                "UPDATE users SET plan_id = ?, plan_status = 'active', price_monthly_usd = ? WHERE id = ?",
                (PRO_PLAN_ID, PRO_PRICE_MONTHLY_USD, uid),
            )
            conn.execute(
                """
                INSERT INTO subscriptions (
                    id, user_id, plan_id, price_monthly_usd, status, billing_provider,
                    stripe_customer_id, stripe_subscription_id, stripe_session_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'active', 'stripe', ?, ?, ?, ?, ?)
                """,
                (sub_id, uid, PRO_PLAN_ID, PRO_PRICE_MONTHLY_USD, stripe_cust, stripe_sub, stripe_sess, now, now),
            )
            updated_user = _load_user_with_biometrics(conn, uid)
        return {"received": True, "handled": True, "event_type": ev_type, "user": updated_user}

    if ev_type in ("customer.subscription.deleted", "invoice.payment_failed"):
        stripe_sub = str(obj.get("id") if ev_type == "customer.subscription.deleted" else obj.get("subscription") or "").strip()
        stripe_cust = str(obj.get("customer") or "").strip()
        new_status = "canceled" if ev_type == "customer.subscription.deleted" else "past_due"
        with db.connect() as conn:
            row = None
            if stripe_sub:
                row = conn.execute(
                    "SELECT user_id FROM subscriptions WHERE stripe_subscription_id = ? ORDER BY updated_at DESC LIMIT 1",
                    (stripe_sub,),
                ).fetchone()
            if row is None and stripe_cust:
                row = conn.execute(
                    "SELECT user_id FROM subscriptions WHERE stripe_customer_id = ? ORDER BY updated_at DESC LIMIT 1",
                    (stripe_cust,),
                ).fetchone()
            if row:
                uid = row["user_id"]
                conn.execute(
                    "UPDATE subscriptions SET status = ?, updated_at = ? WHERE user_id = ? AND billing_provider = 'stripe'",
                    (new_status, now, uid),
                )
                conn.execute(
                    "UPDATE users SET plan_status = ?, price_monthly_usd = ? WHERE id = ?",
                    (new_status, 0.0 if new_status == "canceled" else PRO_PRICE_MONTHLY_USD, uid),
                )
                return {"received": True, "handled": True, "event_type": ev_type, "new_status": new_status, "user_id": uid}
        return {"received": True, "handled": False, "event_type": ev_type}

    return {"received": True, "handled": False, "event_type": ev_type}
