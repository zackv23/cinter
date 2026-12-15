"""SQLite WAL persistence for Cinter MVP (Tier-0 cache, local terminal telemetry, A/B benchmarks)."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

DEFAULT_DB_PATH = Path(os.environ.get("CINTER_DB_PATH", Path(__file__).resolve().parent.parent / "cinter.db"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class CinterDB:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def add_waitlist_lead(self, email: str, source: str = "web") -> bool:
        """Insert a lead; return True if new, False if duplicate."""
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO waitlist_leads (email, source, created_at) VALUES (?, ?, ?)",
                (email, source[:40], utc_now()),
            )
            return cur.rowcount > 0

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tier0_cache (
                    cache_key TEXT PRIMARY KEY,
                    runner TEXT NOT NULL,
                    prompt_preview TEXT NOT NULL,
                    stdout TEXT NOT NULL,
                    stderr TEXT NOT NULL,
                    exit_code INTEGER NOT NULL,
                    baseline_wall_ms REAL NOT NULL DEFAULT 0.0,
                    hits INTEGER NOT NULL DEFAULT 0,
                    saved_ms_total REAL NOT NULL DEFAULT 0.0,
                    saved_tokens_total INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    last_hit_at TEXT
                );

                CREATE TABLE IF NOT EXISTS terminal_runs (
                    id TEXT PRIMARY KEY,
                    runner TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    toggles_json TEXT NOT NULL,
                    cwd TEXT NOT NULL,
                    raw_command TEXT NOT NULL,
                    effective_command TEXT NOT NULL,
                    tokens_raw INTEGER NOT NULL,
                    tokens_effective INTEGER NOT NULL,
                    tokens_saved_pct REAL NOT NULL,
                    cache_hit INTEGER NOT NULL DEFAULT 0,
                    exit_code INTEGER NOT NULL,
                    wall_ms REAL NOT NULL,
                    cpu_ms REAL NOT NULL,
                    stdout_preview TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS benchmark_runs (
                    id TEXT PRIMARY KEY,
                    toggles_json TEXT NOT NULL,
                    baseline_tokens INTEGER NOT NULL,
                    cinter_tokens INTEGER NOT NULL,
                    tokens_saved_pct REAL NOT NULL,
                    baseline_tool_calls INTEGER NOT NULL,
                    cinter_tool_calls INTEGER NOT NULL,
                    tool_calls_saved_pct REAL NOT NULL,
                    baseline_wall_ms REAL NOT NULL,
                    cinter_wall_ms REAL NOT NULL,
                    speedup_x REAL NOT NULL,
                    baseline_energy_mj REAL NOT NULL,
                    cinter_energy_mj REAL NOT NULL,
                    energy_saved_pct REAL NOT NULL,
                    annualized_savings_100_devs_usd REAL NOT NULL,
                    workloads_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS provider_configs (
                    provider_id TEXT PRIMARY KEY,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    api_key TEXT NOT NULL DEFAULT '',
                    base_url TEXT NOT NULL DEFAULT '',
                    model_override TEXT NOT NULL DEFAULT '',
                    custom_headers_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ai_dispatches (
                    id TEXT PRIMARY KEY,
                    provider_id TEXT NOT NULL,
                    provider_name TEXT NOT NULL,
                    model TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    execution_mode TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    toggles_json TEXT NOT NULL,
                    tokens_raw INTEGER NOT NULL,
                    tokens_effective INTEGER NOT NULL,
                    tokens_saved_pct REAL NOT NULL,
                    tool_calls_raw INTEGER NOT NULL DEFAULT 0,
                    tool_calls_executed INTEGER NOT NULL DEFAULT 0,
                    usd_plain REAL NOT NULL DEFAULT 0.0,
                    usd_cinter REAL NOT NULL DEFAULT 0.0,
                    usd_saved REAL NOT NULL DEFAULT 0.0,
                    cache_hit INTEGER NOT NULL DEFAULT 0,
                    wall_ms REAL NOT NULL,
                    status_code INTEGER NOT NULL DEFAULT 200,
                    prompt_preview TEXT NOT NULL,
                    response_preview TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pipelines (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    steps_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS operating_systems (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    vendor TEXT NOT NULL,
                    kernel TEXT NOT NULL,
                    category TEXT NOT NULL,
                    market_rank INTEGER NOT NULL,
                    default_scheduler TEXT NOT NULL,
                    cooling_policy TEXT NOT NULL,
                    max_parallel_default INTEGER NOT NULL,
                    ui_density TEXT NOT NULL,
                    supports_local_cli INTEGER NOT NULL DEFAULT 1,
                    notes TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS hardware_chips (
                    id TEXT PRIMARY KEY,
                    chip_name TEXT NOT NULL,
                    vendor TEXT NOT NULL,
                    architecture TEXT NOT NULL,
                    process_nm INTEGER NOT NULL,
                    cpu_spec TEXT NOT NULL,
                    cpu_cores INTEGER NOT NULL,
                    perf_cores INTEGER NOT NULL,
                    eff_cores INTEGER NOT NULL,
                    gpu_spec TEXT NOT NULL,
                    gpu_cores INTEGER NOT NULL,
                    npu_tops REAL NOT NULL DEFAULT 0.0,
                    tdp_watts REAL NOT NULL,
                    thermal_tier TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS devices (
                    id TEXT PRIMARY KEY,
                    rank INTEGER NOT NULL UNIQUE,
                    device_type TEXT NOT NULL,
                    make TEXT NOT NULL,
                    model TEXT NOT NULL,
                    os_id TEXT NOT NULL REFERENCES operating_systems(id),
                    chip_id TEXT NOT NULL REFERENCES hardware_chips(id),
                    cpu TEXT NOT NULL,
                    gpu TEXT NOT NULL,
                    ram_gb INTEGER NOT NULL,
                    ram_type TEXT NOT NULL,
                    storage_gb INTEGER NOT NULL,
                    storage_type TEXT NOT NULL,
                    display_spec TEXT NOT NULL,
                    screen_class TEXT NOT NULL,
                    battery_wh REAL NOT NULL DEFAULT 0.0,
                    thermal_envelope_w REAL NOT NULL,
                    max_local_model_b REAL NOT NULL,
                    recommended_profile_json TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_devices_type ON devices(device_type);
                CREATE INDEX IF NOT EXISTS idx_devices_os ON devices(os_id);
                CREATE INDEX IF NOT EXISTS idx_devices_make ON devices(make);
                CREATE INDEX IF NOT EXISTS idx_devices_chip ON devices(chip_id);
                CREATE INDEX IF NOT EXISTS idx_devices_ram ON devices(ram_gb);
                CREATE INDEX IF NOT EXISTS idx_devices_storage ON devices(storage_gb);

                CREATE TABLE IF NOT EXISTS device_active_config (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    selection_mode TEXT NOT NULL DEFAULT 'auto',
                    device_id TEXT NOT NULL,
                    os_id TEXT NOT NULL,
                    make_override TEXT NOT NULL DEFAULT '',
                    model_override TEXT NOT NULL DEFAULT '',
                    chip_override TEXT NOT NULL DEFAULT '',
                    cpu_override TEXT NOT NULL DEFAULT '',
                    gpu_override TEXT NOT NULL DEFAULT '',
                    ram_gb_override INTEGER,
                    storage_gb_override INTEGER,
                    max_context_tokens INTEGER NOT NULL DEFAULT 32000,
                    max_concurrent_arena INTEGER NOT NULL DEFAULT 4,
                    cache_cap_mb INTEGER NOT NULL DEFAULT 256,
                    ui_layout TEXT NOT NULL DEFAULT 'auto',
                    power_mode TEXT NOT NULL DEFAULT 'balanced',
                    auto_apply_toggles INTEGER NOT NULL DEFAULT 1,
                    detected_client_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS device_configs (
                    id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL REFERENCES devices(id),
                    runtime TEXT NOT NULL,
                    power_profile TEXT NOT NULL,
                    quantization TEXT NOT NULL,
                    ctx_window INTEGER NOT NULL,
                    gpu_layers INTEGER NOT NULL,
                    threads_p INTEGER NOT NULL,
                    threads_e INTEGER NOT NULL,
                    batch_size INTEGER NOT NULL,
                    kv_cache_quant TEXT NOT NULL,
                    nice_level INTEGER NOT NULL,
                    tier0_cache_mb INTEGER NOT NULL,
                    max_parallel INTEGER NOT NULL,
                    est_tok_per_sec REAL NOT NULL,
                    est_watts REAL NOT NULL,
                    est_speedup_x REAL NOT NULL,
                    est_energy_saved_pct REAL NOT NULL,
                    is_custom_override INTEGER NOT NULL DEFAULT 0,
                    config_json TEXT NOT NULL,
                    config_toml TEXT NOT NULL,
                    env_script TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(device_id, runtime, power_profile)
                );

                CREATE INDEX IF NOT EXISTS idx_dcfg_device ON device_configs(device_id);
                CREATE INDEX IF NOT EXISTS idx_dcfg_runtime ON device_configs(runtime);
                CREATE INDEX IF NOT EXISTS idx_dcfg_profile ON device_configs(power_profile);

                CREATE TABLE IF NOT EXISTS waitlist_leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    source TEXT NOT NULL DEFAULT 'web',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    provider TEXT NOT NULL,
                    provider_sub TEXT NOT NULL,
                    email TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    plan_id TEXT NOT NULL DEFAULT 'free',
                    plan_status TEXT NOT NULL DEFAULT 'inactive',
                    price_monthly_usd REAL NOT NULL DEFAULT 0.0,
                    biometric_2fa_enabled INTEGER NOT NULL DEFAULT 0,
                    free_benchmarks_run INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    last_login_at TEXT NOT NULL,
                    UNIQUE(provider, email)
                );

                CREATE TABLE IF NOT EXISTS biometric_credentials (
                    credential_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    label TEXT NOT NULL DEFAULT 'Platform Biometric Passkey',
                    public_key_b64 TEXT NOT NULL,
                    authenticator_type TEXT NOT NULL DEFAULT 'platform',
                    created_at TEXT NOT NULL,
                    last_used_at TEXT
                );

                CREATE TABLE IF NOT EXISTS webauthn_challenges (
                    challenge TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    purpose TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS passkey_qr_sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    challenge TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    device_label TEXT NOT NULL DEFAULT '',
                    credential_id TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS subscriptions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    plan_id TEXT NOT NULL,
                    price_monthly_usd REAL NOT NULL,
                    status TEXT NOT NULL,
                    billing_provider TEXT NOT NULL DEFAULT 'cinter_direct',
                    stripe_customer_id TEXT NOT NULL DEFAULT '',
                    stripe_subscription_id TEXT NOT NULL DEFAULT '',
                    stripe_session_id TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ai_models (
                    id TEXT PRIMARY KEY,
                    rank INTEGER NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    family TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    params_b REAL NOT NULL,
                    modality TEXT NOT NULL,
                    context_max INTEGER NOT NULL,
                    min_ram_gb INTEGER NOT NULL,
                    mlx_supported INTEGER NOT NULL DEFAULT 1,
                    ollama_tag TEXT NOT NULL DEFAULT '',
                    hf_repo TEXT NOT NULL DEFAULT '',
                    default_quant TEXT NOT NULL DEFAULT 'Q4_K_M'
                );

                CREATE INDEX IF NOT EXISTS idx_aimodels_family ON ai_models(family);
                CREATE INDEX IF NOT EXISTS idx_aimodels_params ON ai_models(params_b);

                CREATE TABLE IF NOT EXISTS giant_device_configs (
                    id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL REFERENCES devices(id),
                    model_id TEXT NOT NULL REFERENCES ai_models(id),
                    engine TEXT NOT NULL,
                    power_profile TEXT NOT NULL,
                    quantization TEXT NOT NULL,
                    ctx_window INTEGER NOT NULL,
                    gpu_layers INTEGER NOT NULL,
                    num_thread INTEGER NOT NULL,
                    batch_size INTEGER NOT NULL,
                    kv_cache_type TEXT NOT NULL,
                    flash_attn INTEGER NOT NULL DEFAULT 1,
                    vram_gb_est REAL NOT NULL,
                    fits_on_device INTEGER NOT NULL DEFAULT 1,
                    est_tok_per_sec REAL NOT NULL,
                    est_watts REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_giant_dev ON giant_device_configs(device_id);
                CREATE INDEX IF NOT EXISTS idx_giant_mod ON giant_device_configs(model_id);
                CREATE INDEX IF NOT EXISTS idx_giant_eng ON giant_device_configs(engine);
                CREATE INDEX IF NOT EXISTS idx_giant_fits ON giant_device_configs(fits_on_device);

                CREATE TABLE IF NOT EXISTS swarm_runs (
                    id TEXT PRIMARY KEY,
                    prompt TEXT NOT NULL,
                    total_agents INTEGER NOT NULL,
                    t1_count INTEGER NOT NULL,
                    t2_count INTEGER NOT NULL,
                    t3_count INTEGER NOT NULL,
                    mode TEXT NOT NULL,
                    toggles_json TEXT NOT NULL,
                    tokens_raw INTEGER NOT NULL,
                    tokens_effective INTEGER NOT NULL,
                    tokens_saved_pct REAL NOT NULL,
                    tool_calls_raw INTEGER NOT NULL,
                    tool_calls_executed INTEGER NOT NULL,
                    energy_saved_pct REAL NOT NULL,
                    wall_ms REAL NOT NULL,
                    synthesis TEXT NOT NULL,
                    hierarchy_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            cols = {row["name"] for row in conn.execute("PRAGMA table_info(tier0_cache)").fetchall()}
            if "baseline_wall_ms" not in cols:
                conn.execute("ALTER TABLE tier0_cache ADD COLUMN baseline_wall_ms REAL NOT NULL DEFAULT 0.0")
            u_cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "biometric_2fa_enabled" not in u_cols:
                conn.execute("ALTER TABLE users ADD COLUMN biometric_2fa_enabled INTEGER NOT NULL DEFAULT 0")
            if "free_benchmarks_run" not in u_cols:
                conn.execute("ALTER TABLE users ADD COLUMN free_benchmarks_run INTEGER NOT NULL DEFAULT 0")
            s_cols = {row["name"] for row in conn.execute("PRAGMA table_info(subscriptions)").fetchall()}
            for col_name in ("stripe_customer_id", "stripe_subscription_id", "stripe_session_id"):
                if col_name not in s_cols:
                    conn.execute(f"ALTER TABLE subscriptions ADD COLUMN {col_name} TEXT NOT NULL DEFAULT ''")
