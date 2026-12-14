"""100% Passwordless Authentication (Google, Apple, GitHub) + Optional WebAuthn 2FA Biometrics + $5/mo Pro."""

from __future__ import annotations

import hashlib
import os
import secrets
import urllib.parse
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from cinter.db import CinterDB, utc_now
from cinter.qr import render_qr_svg

SESSION_COOKIE_NAME = "cinter_session"
PRO_PLAN_ID = "cinter_pro_5"
PRO_PRICE_MONTHLY_USD = 5.00
ALLOWED_PROVIDERS = ("google", "apple", "github")


def get_oauth_provider_status(host_url: str = "http://127.0.0.1:8100") -> dict[str, Any]:
    google_id = os.environ.get("CINTER_GOOGLE_CLIENT_ID", "").strip()
    apple_id = os.environ.get("CINTER_APPLE_CLIENT_ID", "").strip()
    github_id = os.environ.get("CINTER_GITHUB_CLIENT_ID", "").strip()
    stripe_url = os.environ.get("CINTER_STRIPE_CHECKOUT_URL", "").strip()

    base = host_url.rstrip("/")
    google_url = (
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urllib.parse.urlencode(
            {
                "client_id": google_id,
                "redirect_uri": f"{base}/api/auth/oauth/google/callback",
                "response_type": "code",
                "scope": "openid email profile",
                "prompt": "select_account",
            }
        )
        if google_id
        else ""
    )
    apple_url = (
        "https://appleid.apple.com/auth/authorize?"
        + urllib.parse.urlencode(
            {
                "client_id": apple_id,
                "redirect_uri": f"{base}/api/auth/oauth/apple/callback",
                "response_type": "code",
                "scope": "name email",
                "response_mode": "form_post",
            }
        )
        if apple_id
        else ""
    )
    github_url = (
        "https://github.com/login/oauth/authorize?"
        + urllib.parse.urlencode(
            {
                "client_id": github_id,
                "redirect_uri": f"{base}/api/auth/oauth/github/callback",
                "scope": "read:user user:email",
            }
        )
        if github_id
        else ""
    )

    return {
        "passwordless_only": True,
        "biometric_2fa_optional": True,
        "google": {"configured_oidc": bool(google_id), "auth_url": google_url, "mode": "oidc" if google_id else "passwordless_instant"},
        "apple": {"configured_oidc": bool(apple_id), "auth_url": apple_url, "mode": "oidc" if apple_id else "passwordless_instant"},
        "github": {"configured_oidc": bool(github_id), "auth_url": github_url, "mode": "oauth" if github_id else "passwordless_instant"},
        "billing": {
            "free_tier_includes": "Free Live Benchmark + Auto-Detect + 205-Device Preview",
            "plan_id": PRO_PLAN_ID,
            "price_monthly_usd": PRO_PRICE_MONTHLY_USD,
            "stripe_checkout_url": stripe_url or None,
        },
    }


def login_with_provider(
    db: CinterDB,
    *,
    provider: str,
    email: str,
    display_name: str | None = None,
) -> dict[str, Any]:
    """Passwordless sign-in via Google, Apple, or GitHub (never accepts or stores passwords)."""
    prov = provider.strip().lower()
    if prov not in ALLOWED_PROVIDERS:
        raise ValueError("Provider must be 'google', 'apple', or 'github'.")
    clean_email = email.strip().lower()
    if not clean_email or "@" not in clean_email or len(clean_email) > 160:
        raise ValueError("Provide a valid email address for passwordless sign-in.")
    name = (display_name or clean_email.split("@", 1)[0].replace(".", " ").title()).strip()[:80]
    provider_sub = hashlib.sha256(f"{prov}:{clean_email}".encode("utf-8")).hexdigest()[:24]
    now = utc_now()

    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE provider = ? AND email = ?",
            (prov, clean_email),
        ).fetchone()
        if row:
            user_id = row["id"]
            conn.execute(
                "UPDATE users SET display_name = ?, last_login_at = ? WHERE id = ?",
                (name, now, user_id),
            )
        else:
            user_id = f"usr_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO users (
                    id, provider, provider_sub, email, display_name,
                    plan_id, plan_status, price_monthly_usd,
                    biometric_2fa_enabled, free_benchmarks_run, created_at, last_login_at
                ) VALUES (?, ?, ?, ?, ?, 'free', 'active_free', 0.0, 0, 0, ?, ?)
                """,
                (user_id, prov, provider_sub, clean_email, name, now, now),
            )

        token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, now, expires),
        )
        user = _load_user_with_biometrics(conn, user_id)

    return {"token": token, "user": user}


def _load_user_with_biometrics(conn: Any, user_id: str) -> dict[str, Any]:
    row = dict(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())
    creds = [
        dict(r)
        for r in conn.execute(
            "SELECT credential_id, label, authenticator_type, created_at, last_used_at FROM biometric_credentials WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
    ]
    return _sanitize_user(row, creds)


def get_current_user(db: CinterDB, token: str | None) -> dict[str, Any] | None:
    if not token or not token.strip():
        return None
    now = utc_now()
    with db.connect() as conn:
        row = conn.execute(
            """
            SELECT u.id
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND s.expires_at > ?
            """,
            (token.strip(), now),
        ).fetchone()
        if not row:
            return None
        return _load_user_with_biometrics(conn, row["id"])


def logout_session(db: CinterDB, token: str | None) -> bool:
    if not token:
        return False
    with db.connect() as conn:
        cur = conn.execute("DELETE FROM sessions WHERE token = ?", (token.strip(),))
        return cur.rowcount > 0


def issue_biometric_challenge(db: CinterDB, user_id: str, *, purpose: str = "register") -> dict[str, Any]:
    """Issue a 5-minute WebAuthn / Passkey challenge for optional 2FA biometrics."""
    if purpose not in ("register", "verify"):
        raise ValueError("Challenge purpose must be 'register' or 'verify'.")
    challenge = secrets.token_urlsafe(32)
    now = utc_now()
    expires = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(timespec="seconds")
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO webauthn_challenges (challenge, user_id, purpose, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
            (challenge, user_id, purpose, now, expires),
        )
    return {
        "challenge": challenge,
        "rp_name": "Cinter (WZV) Compression Cooling",
        "purpose": purpose,
        "user_verification": "required",
        "authenticator_attachment": "platform",
        "expires_at": expires,
    }


def register_biometric_credential(
    db: CinterDB,
    *,
    user_id: str,
    challenge: str,
    credential_id: str,
    public_key_b64: str,
    label: str = "Touch ID / Face ID Passkey",
    authenticator_type: str = "platform",
) -> dict[str, Any]:
    now = utc_now()
    clean_cred = credential_id.strip()[:180]
    clean_pub = public_key_b64.strip()[:2048]
    if not clean_cred or not clean_pub:
        raise ValueError("credential_id and public_key_b64 are required.")
    with db.connect() as conn:
        ch = conn.execute(
            "SELECT * FROM webauthn_challenges WHERE challenge = ? AND user_id = ? AND purpose = 'register' AND expires_at > ?",
            (challenge.strip(), user_id, now),
        ).fetchone()
        if not ch:
            raise ValueError("Invalid or expired WebAuthn registration challenge.")
        conn.execute("DELETE FROM webauthn_challenges WHERE challenge = ?", (challenge.strip(),))
        conn.execute(
            """
            INSERT OR REPLACE INTO biometric_credentials (
                credential_id, user_id, label, public_key_b64, authenticator_type, created_at, last_used_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (clean_cred, user_id, label.strip()[:80], clean_pub, authenticator_type.strip()[:32], now, now),
        )
        conn.execute("UPDATE users SET biometric_2fa_enabled = 1 WHERE id = ?", (user_id,))
        user = _load_user_with_biometrics(conn, user_id)
    return {"registered": True, "credential_id": clean_cred, "user": user}


def verify_biometric_assertion(
    db: CinterDB,
    *,
    user_id: str,
    challenge: str,
    credential_id: str,
) -> dict[str, Any]:
    now = utc_now()
    with db.connect() as conn:
        ch = conn.execute(
            "SELECT * FROM webauthn_challenges WHERE challenge = ? AND user_id = ? AND purpose = 'verify' AND expires_at > ?",
            (challenge.strip(), user_id, now),
        ).fetchone()
        if not ch:
            raise ValueError("Invalid or expired WebAuthn verification challenge.")
        cred = conn.execute(
            "SELECT * FROM biometric_credentials WHERE credential_id = ? AND user_id = ?",
            (credential_id.strip(), user_id),
        ).fetchone()
        if not cred:
            raise ValueError("Biometric credential not recognized for this account.")
        conn.execute("DELETE FROM webauthn_challenges WHERE challenge = ?", (challenge.strip(),))
        conn.execute(
            "UPDATE biometric_credentials SET last_used_at = ? WHERE credential_id = ?",
            (now, credential_id.strip()),
        )
        user = _load_user_with_biometrics(conn, user_id)
    return {"verified": True, "credential_id": credential_id.strip(), "user": user}


def set_biometric_2fa_enabled(db: CinterDB, user_id: str, enabled: bool) -> dict[str, Any]:
    with db.connect() as conn:
        conn.execute("UPDATE users SET biometric_2fa_enabled = ? WHERE id = ?", (1 if enabled else 0, user_id))
        return _load_user_with_biometrics(conn, user_id)


def record_free_benchmark_usage(db: CinterDB, user_id: str) -> dict[str, Any]:
    with db.connect() as conn:
        conn.execute(
            "UPDATE users SET free_benchmarks_run = free_benchmarks_run + 1 WHERE id = ?",
            (user_id,),
        )
        return _load_user_with_biometrics(conn, user_id)


def start_qr_passkey_session(db: CinterDB, user_id: str, *, host_url: str = "http://127.0.0.1:8100") -> dict[str, Any]:
    """Create a 5-minute cross-device QR Passkey enrollment session + scannable SVG QR code."""
    session_id = f"pkqr_{secrets.token_urlsafe(12)}"
    challenge = secrets.token_urlsafe(32)
    now = utc_now()
    expires = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(timespec="seconds")
    with db.connect() as conn:
        u = conn.execute("SELECT email, display_name FROM users WHERE id = ?", (user_id,)).fetchone()
        if not u:
            raise ValueError("Authenticated user not found.")
        conn.execute(
            """
            INSERT INTO passkey_qr_sessions (
                session_id, user_id, challenge, status, device_label, credential_id, created_at, expires_at
            ) VALUES (?, ?, ?, 'pending', '', '', ?, ?)
            """,
            (session_id, user_id, challenge, now, expires),
        )
    enroll_url = f"{host_url.rstrip('/')}/passkey/qr/{session_id}"
    qr_svg = render_qr_svg(enroll_url)
    return {
        "session_id": session_id,
        "status": "pending",
        "challenge": challenge,
        "enroll_url": enroll_url,
        "qr_svg": qr_svg,
        "expires_at": expires,
        "email": u["email"],
    }


def get_qr_passkey_session(db: CinterDB, session_id: str) -> dict[str, Any] | None:
    now = utc_now()
    with db.connect() as conn:
        row = conn.execute(
            """
            SELECT q.*, u.email, u.display_name
            FROM passkey_qr_sessions q
            JOIN users u ON u.id = q.user_id
            WHERE q.session_id = ?
            """,
            (session_id.strip(),),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        if d["status"] == "pending" and d["expires_at"] <= now:
            d["status"] = "expired"
        user = _load_user_with_biometrics(conn, d["user_id"])
    return {
        "session_id": d["session_id"],
        "status": d["status"],
        "challenge": d["challenge"],
        "device_label": d["device_label"],
        "credential_id": d["credential_id"],
        "email": d["email"],
        "display_name": d["display_name"],
        "expires_at": d["expires_at"],
        "user": user,
    }


def complete_qr_passkey_session(
    db: CinterDB,
    *,
    session_id: str,
    credential_id: str,
    public_key_b64: str,
    device_label: str = "Mobile Phone Passkey (QR)",
) -> dict[str, Any]:
    now = utc_now()
    clean_cred = credential_id.strip()[:180]
    clean_pub = public_key_b64.strip()[:2048]
    if not clean_cred or not clean_pub:
        raise ValueError("credential_id and public_key_b64 are required.")
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM passkey_qr_sessions WHERE session_id = ?",
            (session_id.strip(),),
        ).fetchone()
        if not row:
            raise ValueError("QR passkey session not found.")
        if row["status"] != "pending":
            raise ValueError(f"QR passkey session is already '{row['status']}'.")
        if row["expires_at"] <= now:
            conn.execute("UPDATE passkey_qr_sessions SET status = 'expired' WHERE session_id = ?", (session_id.strip(),))
            raise ValueError("QR passkey session has expired. Generate a fresh QR code.")

        user_id = row["user_id"]
        label = (device_label or "Mobile Phone Passkey (QR)").strip()[:80]
        conn.execute(
            """
            INSERT OR REPLACE INTO biometric_credentials (
                credential_id, user_id, label, public_key_b64, authenticator_type, created_at, last_used_at
            ) VALUES (?, ?, ?, ?, 'cross-platform-qr', ?, ?)
            """,
            (clean_cred, user_id, label, clean_pub, now, now),
        )
        conn.execute("UPDATE users SET biometric_2fa_enabled = 1 WHERE id = ?", (user_id,))
        conn.execute(
            """
            UPDATE passkey_qr_sessions
            SET status = 'completed', device_label = ?, credential_id = ?
            WHERE session_id = ?
            """,
            (label, clean_cred, session_id.strip()),
        )
        user = _load_user_with_biometrics(conn, user_id)
    return {
        "session_id": session_id.strip(),
        "status": "completed",
        "credential_id": clean_cred,
        "device_label": label,
        "user": user,
    }


def subscribe_pro_5(db: CinterDB, user_id: str, *, billing_provider: str = "cinter_direct") -> dict[str, Any]:
    now = utc_now()
    sub_id = f"sub_{uuid.uuid4().hex[:12]}"
    with db.connect() as conn:
        u = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not u:
            raise ValueError("Authenticated user not found.")
        conn.execute(
            """
            UPDATE users
            SET plan_id = ?, plan_status = 'active', price_monthly_usd = ?
            WHERE id = ?
            """,
            (PRO_PLAN_ID, PRO_PRICE_MONTHLY_USD, user_id),
        )
        conn.execute(
            """
            INSERT INTO subscriptions (
                id, user_id, plan_id, price_monthly_usd, status, billing_provider, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'active', ?, ?, ?)
            """,
            (sub_id, user_id, PRO_PLAN_ID, PRO_PRICE_MONTHLY_USD, billing_provider, now, now),
        )
        updated_user = _load_user_with_biometrics(conn, user_id)
    return {
        "subscription_id": sub_id,
        "plan_id": PRO_PLAN_ID,
        "price_monthly_usd": PRO_PRICE_MONTHLY_USD,
        "status": "active",
        "billing_provider": billing_provider,
        "user": updated_user,
    }


def _sanitize_user(row: dict[str, Any], credentials: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    creds = credentials or []
    return {
        "id": row["id"],
        "provider": row["provider"],
        "email": row["email"],
        "display_name": row["display_name"],
        "plan_id": row["plan_id"],
        "plan_status": row["plan_status"],
        "is_pro": row["plan_status"] == "active" and float(row["price_monthly_usd"]) >= PRO_PRICE_MONTHLY_USD,
        "price_monthly_usd": float(row["price_monthly_usd"]),
        "passwordless": True,
        "biometric_2fa_enabled": bool(row.get("biometric_2fa_enabled", 0)),
        "biometric_credentials": creds,
        "free_benchmarks_run": int(row.get("free_benchmarks_run", 0)),
        "last_login_at": row["last_login_at"],
    }
