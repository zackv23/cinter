"""Top 100 Devices (Phones, Tablets, Laptops, Desktops) & Top 5 OS SQL Engine + Auto-Detection.

Provides normalized SQLite tables (`operating_systems`, `hardware_chips`, `devices`,
`device_active_config`), parameterized SQL JOIN queries, real host + browser hardware
auto-detection, and granular manual override profiles that optimize Cinter's Compression
Cooling parameters and responsive UI density for every device class.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from typing import Any

from cinter.db import CinterDB, utc_now

# =============================================================================
# 1. TOP 5 OPERATING SYSTEMS
# =============================================================================
TOP_5_OS: list[dict[str, Any]] = [
    {
        "id": "macos",
        "name": "macOS",
        "vendor": "Apple",
        "kernel": "Darwin (XNU) · ARM64/x86_64",
        "category": "desktop_laptop",
        "market_rank": 1,
        "default_scheduler": "nice -n 10 / Apple Silicon E-Core QoS",
        "cooling_policy": "Route background agent & cache jobs onto Apple Silicon Efficiency cores; preserve Metal unified memory.",
        "max_parallel_default": 6,
        "ui_density": "desktop",
        "supports_local_cli": 1,
        "notes": "First-class Apple Silicon MLX, Metal GPU, and local `claude`/`agy` CLI acceleration.",
    },
    {
        "id": "windows",
        "name": "Windows",
        "vendor": "Microsoft",
        "kernel": "Windows NT · x86_64/ARM64",
        "category": "desktop_laptop_tablet",
        "market_rank": 2,
        "default_scheduler": "EcoQoS / BelowNormal Process Priority",
        "cooling_policy": "Cap fan-ramp spikes via EcoQoS scheduling and aggressive Tier-0 memoization; CUDA/DirectML acceleration.",
        "max_parallel_default": 6,
        "ui_density": "desktop",
        "supports_local_cli": 1,
        "notes": "Broadest enterprise laptop/desktop & RTX workstation footprint.",
    },
    {
        "id": "ios",
        "name": "iOS / iPadOS",
        "vendor": "Apple",
        "kernel": "Darwin Mobile (XNU) · ARM64",
        "category": "phone_tablet",
        "market_rank": 3,
        "default_scheduler": "iOS Utility / Low-Power QoS",
        "cooling_policy": "Strict mobile thermal envelope: compact prompts aggressively, cap Arena fan-out to 2-3, prioritize Tier-0 cache.",
        "max_parallel_default": 2,
        "ui_density": "mobile",
        "supports_local_cli": 0,
        "notes": "Optimized for touch targets, safe-area insets, low cellular payload, and zero battery thermal throttling.",
    },
    {
        "id": "android",
        "name": "Android",
        "vendor": "Google / AOSP",
        "kernel": "Linux Mobile · ARM64",
        "category": "phone_tablet",
        "market_rank": 4,
        "default_scheduler": "LITTLE-Core cpuset / Background cgroup",
        "cooling_policy": "Minimize radio + SoC heat with aggressive context compaction, Tier-0 SQLite cache, and 2-3x max parallel fan-out.",
        "max_parallel_default": 2,
        "ui_density": "mobile",
        "supports_local_cli": 0,
        "notes": "Supports flagship Snapdragon, Tensor, Dimensity, and Exynos phones & tablets.",
    },
    {
        "id": "linux",
        "name": "Linux",
        "vendor": "Linux Foundation / Open Source",
        "kernel": "Linux 6.x · x86_64/ARM64",
        "category": "desktop_laptop",
        "market_rank": 5,
        "default_scheduler": "nice -n 10 + ionice -c 3 + cgroups v2",
        "cooling_policy": "Server/workstation native cooling with cgroup CPU quota, CUDA/ROCm vLLM/SGLang proxy & unlimited CLI.",
        "max_parallel_default": 8,
        "ui_density": "desktop",
        "supports_local_cli": 1,
        "notes": "Ideal for high-RAM developer laptops, Threadripper/RTX AI workstations, and self-hosted proxies.",
    },
]

# =============================================================================
# 2. NORMALIZED HARDWARE CHIPS (SoC / CPU / GPU / NPU)
# =============================================================================
HARDWARE_CHIPS: list[dict[str, Any]] = [
    # Apple Mobile A-Series
    {"id": "apple-a20-pro", "chip_name": "Apple A20 Pro", "vendor": "Apple", "architecture": "ARM64", "process_nm": 2, "cpu_spec": "6-core (2P + 4E) TSMC 2nm up to 4.5GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 6-core Metal 4 GPU (HW Ray Tracing)", "gpu_cores": 6, "npu_tops": 58.0, "tdp_watts": 8.5, "thermal_tier": "ultra_mobile"},
    {"id": "apple-a20", "chip_name": "Apple A20", "vendor": "Apple", "architecture": "ARM64", "process_nm": 2, "cpu_spec": "6-core (2P + 4E) TSMC 2nm up to 4.3GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 5-core Metal 4 GPU", "gpu_cores": 5, "npu_tops": 50.0, "tdp_watts": 7.5, "thermal_tier": "ultra_mobile"},
    {"id": "apple-a19-pro", "chip_name": "Apple A19 Pro", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "6-core (2P + 4E) up to 4.26GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 6-core GPU (HW Ray Tracing)", "gpu_cores": 6, "npu_tops": 45.0, "tdp_watts": 8.0, "thermal_tier": "ultra_mobile"},
    {"id": "apple-a19", "chip_name": "Apple A19", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "6-core (2P + 4E) up to 4.04GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 5-core GPU", "gpu_cores": 5, "npu_tops": 40.0, "tdp_watts": 7.0, "thermal_tier": "ultra_mobile"},
    {"id": "apple-a18-pro", "chip_name": "Apple A18 Pro", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "6-core (2P + 4E) up to 4.05GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 6-core GPU", "gpu_cores": 6, "npu_tops": 35.0, "tdp_watts": 7.5, "thermal_tier": "ultra_mobile"},
    {"id": "apple-a18", "chip_name": "Apple A18", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "6-core (2P + 4E) up to 4.04GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 5-core GPU", "gpu_cores": 5, "npu_tops": 35.0, "tdp_watts": 6.5, "thermal_tier": "ultra_mobile"},
    {"id": "apple-a17-pro", "chip_name": "Apple A17 Pro", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "6-core (2P + 4E) up to 3.78GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 6-core GPU", "gpu_cores": 6, "npu_tops": 35.0, "tdp_watts": 7.0, "thermal_tier": "ultra_mobile"},
    {"id": "apple-a16", "chip_name": "Apple A16 Bionic", "vendor": "Apple", "architecture": "ARM64", "process_nm": 4, "cpu_spec": "6-core (2P + 4E) up to 3.46GHz", "cpu_cores": 6, "perf_cores": 2, "eff_cores": 4, "gpu_spec": "Apple 5-core GPU", "gpu_cores": 5, "npu_tops": 17.0, "tdp_watts": 6.0, "thermal_tier": "ultra_mobile"},
    # Qualcomm Snapdragon Mobile & PC
    {"id": "snapdragon-8-elite", "chip_name": "Snapdragon 8 Elite", "vendor": "Qualcomm", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "8-core Oryon (2P 4.32GHz + 6P 3.53GHz)", "cpu_cores": 8, "perf_cores": 8, "eff_cores": 0, "gpu_spec": "Adreno 830 GPU", "gpu_cores": 12, "npu_tops": 75.0, "tdp_watts": 9.0, "thermal_tier": "ultra_mobile"},
    {"id": "snapdragon-8-gen3", "chip_name": "Snapdragon 8 Gen 3", "vendor": "Qualcomm", "architecture": "ARM64", "process_nm": 4, "cpu_spec": "8-core Kryo (1+5+2) up to 3.3GHz", "cpu_cores": 8, "perf_cores": 6, "eff_cores": 2, "gpu_spec": "Adreno 750 GPU", "gpu_cores": 10, "npu_tops": 45.0, "tdp_watts": 8.0, "thermal_tier": "ultra_mobile"},
    {"id": "snapdragon-8s-gen3", "chip_name": "Snapdragon 8s Gen 3", "vendor": "Qualcomm", "architecture": "ARM64", "process_nm": 4, "cpu_spec": "8-core Kryo (1+4+3) up to 3.0GHz", "cpu_cores": 8, "perf_cores": 5, "eff_cores": 3, "gpu_spec": "Adreno 735 GPU", "gpu_cores": 8, "npu_tops": 32.0, "tdp_watts": 6.5, "thermal_tier": "ultra_mobile"},
    {"id": "snapdragon-x-elite", "chip_name": "Snapdragon X Elite", "vendor": "Qualcomm", "architecture": "ARM64", "process_nm": 4, "cpu_spec": "12-core Oryon up to 4.2GHz", "cpu_cores": 12, "perf_cores": 12, "eff_cores": 0, "gpu_spec": "Adreno X1-85 GPU (4.6 TFLOPS)", "gpu_cores": 16, "npu_tops": 45.0, "tdp_watts": 23.0, "thermal_tier": "thin_light"},
    # Google Tensor, MediaTek, Samsung Exynos
    {"id": "google-tensor-g5", "chip_name": "Google Tensor G5", "vendor": "Google", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "8-core ARMv9.2 TSMC 3nm", "cpu_cores": 8, "perf_cores": 4, "eff_cores": 4, "gpu_spec": "IMG DXT-48-1536 GPU", "gpu_cores": 8, "npu_tops": 50.0, "tdp_watts": 8.0, "thermal_tier": "ultra_mobile"},
    {"id": "google-tensor-g4", "chip_name": "Google Tensor G4", "vendor": "Google", "architecture": "ARM64", "process_nm": 4, "cpu_spec": "8-core (1x X4 + 3x A720 + 4x A520)", "cpu_cores": 8, "perf_cores": 4, "eff_cores": 4, "gpu_spec": "Mali-G715 MC7 GPU", "gpu_cores": 7, "npu_tops": 38.0, "tdp_watts": 7.5, "thermal_tier": "ultra_mobile"},
    {"id": "dimensity-9400", "chip_name": "MediaTek Dimensity 9400", "vendor": "MediaTek", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "8-core All-Big-Core (1x X925 + 3x X4 + 4x A720)", "cpu_cores": 8, "perf_cores": 8, "eff_cores": 0, "gpu_spec": "Immortalis-G925 MC12 GPU", "gpu_cores": 12, "npu_tops": 50.0, "tdp_watts": 8.5, "thermal_tier": "ultra_mobile"},
    {"id": "dimensity-9300", "chip_name": "MediaTek Dimensity 9300+", "vendor": "MediaTek", "architecture": "ARM64", "process_nm": 4, "cpu_spec": "8-core (4x X4 + 4x A720)", "cpu_cores": 8, "perf_cores": 8, "eff_cores": 0, "gpu_spec": "Immortalis-G720 MC12 GPU", "gpu_cores": 12, "npu_tops": 46.0, "tdp_watts": 8.0, "thermal_tier": "ultra_mobile"},
    {"id": "exynos-2400", "chip_name": "Samsung Exynos 2400", "vendor": "Samsung", "architecture": "ARM64", "process_nm": 4, "cpu_spec": "10-core (1+2+3+4) up to 3.2GHz", "cpu_cores": 10, "perf_cores": 6, "eff_cores": 4, "gpu_spec": "Xclipse 940 RDNA3 GPU", "gpu_cores": 6, "npu_tops": 35.0, "tdp_watts": 7.5, "thermal_tier": "ultra_mobile"},
    # Apple M-Series Silicon
    {"id": "apple-m4-ultra", "chip_name": "Apple M4 Ultra", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "32-core (24P + 8E) Unified Silicon", "cpu_cores": 32, "perf_cores": 24, "eff_cores": 8, "gpu_spec": "Apple 80-core Metal GPU", "gpu_cores": 80, "npu_tops": 76.0, "tdp_watts": 140.0, "thermal_tier": "desktop_pro"},
    {"id": "apple-m4-max", "chip_name": "Apple M4 Max", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "16-core (12P + 4E) up to 4.5GHz", "cpu_cores": 16, "perf_cores": 12, "eff_cores": 4, "gpu_spec": "Apple 40-core Metal GPU (546 GB/s)", "gpu_cores": 40, "npu_tops": 38.0, "tdp_watts": 65.0, "thermal_tier": "workstation"},
    {"id": "apple-m4-pro", "chip_name": "Apple M4 Pro", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "14-core (10P + 4E) up to 4.5GHz", "cpu_cores": 14, "perf_cores": 10, "eff_cores": 4, "gpu_spec": "Apple 20-core Metal GPU (273 GB/s)", "gpu_cores": 20, "npu_tops": 38.0, "tdp_watts": 42.0, "thermal_tier": "workstation"},
    {"id": "apple-m4", "chip_name": "Apple M4", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "10-core (4P + 6E) up to 4.4GHz", "cpu_cores": 10, "perf_cores": 4, "eff_cores": 6, "gpu_spec": "Apple 10-core Metal GPU (120 GB/s)", "gpu_cores": 10, "npu_tops": 38.0, "tdp_watts": 20.0, "thermal_tier": "thin_light"},
    {"id": "apple-m3-ultra", "chip_name": "Apple M3 Ultra", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "32-core (24P + 8E)", "cpu_cores": 32, "perf_cores": 24, "eff_cores": 8, "gpu_spec": "Apple 80-core Metal GPU (800 GB/s)", "gpu_cores": 80, "npu_tops": 36.0, "tdp_watts": 145.0, "thermal_tier": "desktop_pro"},
    {"id": "apple-m3-max", "chip_name": "Apple M3 Max", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "16-core (12P + 4E)", "cpu_cores": 16, "perf_cores": 12, "eff_cores": 4, "gpu_spec": "Apple 40-core Metal GPU (400 GB/s)", "gpu_cores": 40, "npu_tops": 18.0, "tdp_watts": 60.0, "thermal_tier": "workstation"},
    {"id": "apple-m3", "chip_name": "Apple M3", "vendor": "Apple", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "8-core (4P + 4E)", "cpu_cores": 8, "perf_cores": 4, "eff_cores": 4, "gpu_spec": "Apple 10-core Metal GPU", "gpu_cores": 10, "npu_tops": 18.0, "tdp_watts": 18.0, "thermal_tier": "thin_light"},
    {"id": "apple-m2", "chip_name": "Apple M2", "vendor": "Apple", "architecture": "ARM64", "process_nm": 5, "cpu_spec": "8-core (4P + 4E)", "cpu_cores": 8, "perf_cores": 4, "eff_cores": 4, "gpu_spec": "Apple 10-core Metal GPU", "gpu_cores": 10, "npu_tops": 15.8, "tdp_watts": 18.0, "thermal_tier": "thin_light"},
    # Intel Core Ultra & Desktop
    {"id": "intel-ultra-9-285hx", "chip_name": "Intel Core Ultra 9 285HX", "vendor": "Intel", "architecture": "x86_64", "process_nm": 3, "cpu_spec": "24-core (8P + 16E) up to 5.5GHz", "cpu_cores": 24, "perf_cores": 8, "eff_cores": 16, "gpu_spec": "NVIDIA RTX 5080/5090 Mobile + Intel Arc", "gpu_cores": 64, "npu_tops": 48.0, "tdp_watts": 125.0, "thermal_tier": "workstation"},
    {"id": "intel-ultra-7-258v", "chip_name": "Intel Core Ultra 7 258V", "vendor": "Intel", "architecture": "x86_64", "process_nm": 3, "cpu_spec": "8-core (4P + 4E Lunar Lake) up to 4.8GHz", "cpu_cores": 8, "perf_cores": 4, "eff_cores": 4, "gpu_spec": "Intel Arc 140V Xe2 GPU", "gpu_cores": 8, "npu_tops": 47.0, "tdp_watts": 17.0, "thermal_tier": "thin_light"},
    {"id": "intel-ultra-7-155h", "chip_name": "Intel Core Ultra 7 155H", "vendor": "Intel", "architecture": "x86_64", "process_nm": 4, "cpu_spec": "16-core (6P + 8E + 2LPE) up to 4.8GHz", "cpu_cores": 16, "perf_cores": 6, "eff_cores": 10, "gpu_spec": "Intel Arc 8-core iGPU", "gpu_cores": 8, "npu_tops": 34.0, "tdp_watts": 28.0, "thermal_tier": "thin_light"},
    {"id": "intel-ultra-9-285k", "chip_name": "Intel Core Ultra 9 285K + RTX 5090", "vendor": "Intel / NVIDIA", "architecture": "x86_64", "process_nm": 3, "cpu_spec": "24-core (8P + 16E) up to 5.7GHz", "cpu_cores": 24, "perf_cores": 8, "eff_cores": 16, "gpu_spec": "NVIDIA GeForce RTX 5090 32GB", "gpu_cores": 170, "npu_tops": 3352.0, "tdp_watts": 575.0, "thermal_tier": "desktop_pro"},
    {"id": "intel-i9-14900k", "chip_name": "Intel Core i9-14900K + RTX 4090", "vendor": "Intel / NVIDIA", "architecture": "x86_64", "process_nm": 7, "cpu_spec": "24-core (8P + 16E) up to 6.0GHz", "cpu_cores": 24, "perf_cores": 8, "eff_cores": 16, "gpu_spec": "NVIDIA GeForce RTX 4090 24GB", "gpu_cores": 128, "npu_tops": 1321.0, "tdp_watts": 550.0, "thermal_tier": "desktop_pro"},
    # AMD Ryzen AI & Workstation
    {"id": "amd-ryzen-ai-9-hx370", "chip_name": "AMD Ryzen AI 9 HX 370", "vendor": "AMD", "architecture": "x86_64", "process_nm": 4, "cpu_spec": "12-core / 24-thread Zen 5 up to 5.1GHz", "cpu_cores": 12, "perf_cores": 4, "eff_cores": 8, "gpu_spec": "AMD Radeon 890M RDNA 3.5", "gpu_cores": 16, "npu_tops": 50.0, "tdp_watts": 28.0, "thermal_tier": "thin_light"},
    {"id": "amd-ryzen-ai-max-395", "chip_name": "AMD Ryzen AI Max+ 395", "vendor": "AMD", "architecture": "x86_64", "process_nm": 4, "cpu_spec": "16-core / 32-thread Zen 5 (Strix Halo)", "cpu_cores": 16, "perf_cores": 16, "eff_cores": 0, "gpu_spec": "Radeon 8060S 40-CU Unified GPU", "gpu_cores": 40, "npu_tops": 50.0, "tdp_watts": 75.0, "thermal_tier": "workstation"},
    {"id": "amd-ryzen-9-9950x", "chip_name": "AMD Ryzen 9 9950X + RTX 5090", "vendor": "AMD / NVIDIA", "architecture": "x86_64", "process_nm": 4, "cpu_spec": "16-core / 32-thread Zen 5 up to 5.7GHz", "cpu_cores": 16, "perf_cores": 16, "eff_cores": 0, "gpu_spec": "NVIDIA GeForce RTX 5090 32GB", "gpu_cores": 170, "npu_tops": 3352.0, "tdp_watts": 600.0, "thermal_tier": "desktop_pro"},
    {"id": "amd-ryzen-7-9800x3d", "chip_name": "AMD Ryzen 7 9800X3D + RTX 5080", "vendor": "AMD / NVIDIA", "architecture": "x86_64", "process_nm": 4, "cpu_spec": "8-core / 16-thread 3D V-Cache up to 5.2GHz", "cpu_cores": 8, "perf_cores": 8, "eff_cores": 0, "gpu_spec": "NVIDIA GeForce RTX 5080 16GB", "gpu_cores": 84, "npu_tops": 1801.0, "tdp_watts": 420.0, "thermal_tier": "desktop_pro"},
    {"id": "amd-threadripper-7980x", "chip_name": "AMD Threadripper 7980X + Dual RTX 5090", "vendor": "AMD / NVIDIA", "architecture": "x86_64", "process_nm": 5, "cpu_spec": "64-core / 128-thread Zen 4 Workstation", "cpu_cores": 64, "perf_cores": 64, "eff_cores": 0, "gpu_spec": "Dual NVIDIA RTX 5090 (64GB VRAM)", "gpu_cores": 340, "npu_tops": 6704.0, "tdp_watts": 1200.0, "thermal_tier": "desktop_pro"},
    {"id": "nvidia-gb10", "chip_name": "NVIDIA GB10 Grace Blackwell Superchip", "vendor": "NVIDIA", "architecture": "ARM64", "process_nm": 3, "cpu_spec": "20-core Grace ARM64 CPU", "cpu_cores": 20, "perf_cores": 10, "eff_cores": 10, "gpu_spec": "Blackwell GPU (1 PFLOP FP4)", "gpu_cores": 128, "npu_tops": 1000.0, "tdp_watts": 170.0, "thermal_tier": "desktop_pro"},
]

CHIPS_BY_ID: dict[str, dict[str, Any]] = {c["id"]: c for c in HARDWARE_CHIPS}


def _compute_recommended_profile(
    *,
    device_type: str,
    os_id: str,
    ram_gb: int,
    thermal_w: float,
    max_local_b: float,
) -> dict[str, Any]:
    if device_type == "phone":
        return {
            "toggles": {"tier0_cache": True, "context_compaction": True, "tool_dedup": True, "ecore_cool": True},
            "max_context_tokens": 16000 if ram_gb <= 8 else 32000,
            "max_concurrent_arena": 2,
            "cache_cap_mb": 128,
            "ui_layout": "mobile",
            "power_mode": "battery_saver",
            "preferred_ai_tier": "cloud_cooled" if max_local_b < 7 else "hybrid_edge",
            "thermal_headroom_note": f"Mobile {thermal_w:.0f}W envelope — aggressive compaction + Tier-0 cache prevents battery heat.",
        }
    if device_type == "tablet":
        return {
            "toggles": {"tier0_cache": True, "context_compaction": True, "tool_dedup": True, "ecore_cool": True},
            "max_context_tokens": 32000 if ram_gb < 16 else 64000,
            "max_concurrent_arena": 3,
            "cache_cap_mb": 256,
            "ui_layout": "tablet",
            "power_mode": "balanced",
            "preferred_ai_tier": "hybrid_edge" if ram_gb >= 12 else "cloud_cooled",
            "thermal_headroom_note": f"Tablet {thermal_w:.0f}W fanless envelope — compact context & limit parallel fan-out to 3.",
        }
    if device_type == "laptop":
        return {
            "toggles": {"tier0_cache": True, "context_compaction": True, "tool_dedup": True, "ecore_cool": True},
            "max_context_tokens": 64000 if ram_gb < 32 else 128000,
            "max_concurrent_arena": 4 if ram_gb < 32 else 6,
            "cache_cap_mb": 512 if ram_gb < 32 else 1024,
            "ui_layout": "desktop",
            "power_mode": "balanced",
            "preferred_ai_tier": "local_hybrid" if ram_gb >= 24 else "cloud_cooled",
            "thermal_headroom_note": f"Laptop {thermal_w:.0f}W thermal budget — E-Core nice scheduling keeps fans silent while running local ≤{max_local_b:g}B.",
        }
    # desktop
    return {
        "toggles": {"tier0_cache": True, "context_compaction": True, "tool_dedup": True, "ecore_cool": os_id in ("macos", "linux")},
        "max_context_tokens": 128000 if ram_gb < 64 else 256000,
        "max_concurrent_arena": 8,
        "cache_cap_mb": 2048,
        "ui_layout": "desktop",
        "power_mode": "performance",
        "preferred_ai_tier": "local_first" if max_local_b >= 32 else "local_hybrid",
        "thermal_headroom_note": f"Desktop {thermal_w:.0f}W chassis — full 8-way Multi-AI Arena & local ≤{max_local_b:g}B inference ready.",
    }


def _build_top_100_devices() -> list[dict[str, Any]]:
    """Exactly 100 flagship & mainstream devices: 30 Phones, 20 Tablets, 30 Laptops, 20 Desktops."""
    # Tuple format:
    # (id, type, make, model, os_id, chip_id, ram_gb, ram_type, storage_gb, storage_type, display, screen_class, battery_wh, thermal_w, max_local_b)
    raw: list[tuple[Any, ...]] = [
        # =====================================================================
        # PHONES (30)
        # =====================================================================
        ("apple-iphone-17-pro-max", "phone", "Apple", "iPhone 17 Pro Max", "ios", "apple-a19-pro", 12, "LPDDR5X", 512, "Apple NVMe", "6.9\" ProMotion OLED 120Hz", "large_phone", 18.8, 8.0, 7.0),
        ("apple-iphone-17-pro", "phone", "Apple", "iPhone 17 Pro", "ios", "apple-a19-pro", 12, "LPDDR5X", 256, "Apple NVMe", "6.3\" ProMotion OLED 120Hz", "large_phone", 15.2, 7.5, 7.0),
        ("apple-iphone-17-air", "phone", "Apple", "iPhone 17 Air", "ios", "apple-a19", 12, "LPDDR5X", 256, "Apple NVMe", "6.6\" OLED 120Hz Ultra-Thin", "large_phone", 13.8, 6.5, 4.0),
        ("apple-iphone-17", "phone", "Apple", "iPhone 17", "ios", "apple-a19", 8, "LPDDR5X", 256, "Apple NVMe", "6.3\" OLED 120Hz", "compact_phone", 14.2, 7.0, 3.0),
        ("apple-iphone-16-pro-max", "phone", "Apple", "iPhone 16 Pro Max", "ios", "apple-a18-pro", 8, "LPDDR5X", 256, "Apple NVMe", "6.9\" ProMotion OLED 120Hz", "large_phone", 18.2, 7.5, 3.0),
        ("apple-iphone-16-pro", "phone", "Apple", "iPhone 16 Pro", "ios", "apple-a18-pro", 8, "LPDDR5X", 256, "Apple NVMe", "6.3\" ProMotion OLED 120Hz", "compact_phone", 14.0, 7.0, 3.0),
        ("apple-iphone-16", "phone", "Apple", "iPhone 16", "ios", "apple-a18", 8, "LPDDR5X", 128, "Apple NVMe", "6.1\" Super Retina OLED", "compact_phone", 13.8, 6.5, 3.0),
        ("apple-iphone-16e", "phone", "Apple", "iPhone 16e", "ios", "apple-a18", 8, "LPDDR5X", 128, "Apple NVMe", "6.1\" OLED 60Hz", "compact_phone", 15.4, 6.0, 3.0),
        ("apple-iphone-15-pro-max", "phone", "Apple", "iPhone 15 Pro Max", "ios", "apple-a17-pro", 8, "LPDDR5", 256, "Apple NVMe", "6.7\" ProMotion OLED 120Hz", "large_phone", 17.1, 7.0, 3.0),
        ("samsung-galaxy-s25-ultra", "phone", "Samsung", "Galaxy S25 Ultra", "android", "snapdragon-8-elite", 12, "LPDDR5X", 512, "UFS 4.0", "6.9\" Dynamic AMOLED 2X 120Hz", "large_phone", 19.4, 9.0, 7.0),
        ("samsung-galaxy-s25-plus", "phone", "Samsung", "Galaxy S25+", "android", "snapdragon-8-elite", 12, "LPDDR5X", 256, "UFS 4.0", "6.7\" Dynamic AMOLED 2X 120Hz", "large_phone", 19.0, 8.5, 7.0),
        ("samsung-galaxy-s25", "phone", "Samsung", "Galaxy S25", "android", "snapdragon-8-elite", 12, "LPDDR5X", 256, "UFS 4.0", "6.2\" Dynamic AMOLED 2X 120Hz", "compact_phone", 15.5, 8.0, 7.0),
        ("samsung-galaxy-z-fold-6", "phone", "Samsung", "Galaxy Z Fold 6", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 512, "UFS 4.0", "7.6\" Foldable AMOLED 120Hz", "large_phone", 17.0, 8.5, 7.0),
        ("samsung-galaxy-z-flip-6", "phone", "Samsung", "Galaxy Z Flip 6", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "6.7\" Foldable AMOLED 120Hz", "compact_phone", 15.5, 7.0, 7.0),
        ("samsung-galaxy-s24-ultra", "phone", "Samsung", "Galaxy S24 Ultra", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "6.8\" Dynamic AMOLED 2X 120Hz", "large_phone", 19.4, 8.5, 7.0),
        ("samsung-galaxy-s24-fe", "phone", "Samsung", "Galaxy S24 FE", "android", "exynos-2400", 8, "LPDDR5X", 256, "UFS 3.1", "6.7\" Dynamic AMOLED 120Hz", "large_phone", 18.2, 7.5, 3.0),
        ("google-pixel-10-pro-xl", "phone", "Google", "Pixel 10 Pro XL", "android", "google-tensor-g5", 16, "LPDDR5X", 512, "UFS 4.0", "6.8\" Super Actua OLED 120Hz", "large_phone", 19.6, 8.0, 8.0),
        ("google-pixel-10-pro", "phone", "Google", "Pixel 10 Pro", "android", "google-tensor-g5", 16, "LPDDR5X", 256, "UFS 4.0", "6.3\" Super Actua OLED 120Hz", "compact_phone", 18.2, 7.5, 8.0),
        ("google-pixel-9-pro-xl", "phone", "Google", "Pixel 9 Pro XL", "android", "google-tensor-g4", 16, "LPDDR5X", 256, "UFS 3.1", "6.8\" Super Actua OLED 120Hz", "large_phone", 19.5, 7.5, 8.0),
        ("google-pixel-9-pro-fold", "phone", "Google", "Pixel 9 Pro Fold", "android", "google-tensor-g4", 16, "LPDDR5X", 512, "UFS 3.1", "8.0\" Foldable Actua OLED", "large_phone", 18.0, 7.5, 8.0),
        ("google-pixel-9a", "phone", "Google", "Pixel 9a", "android", "google-tensor-g4", 8, "LPDDR5X", 128, "UFS 3.1", "6.3\" Actua OLED 120Hz", "compact_phone", 19.8, 7.0, 3.0),
        ("oneplus-13", "phone", "OnePlus", "OnePlus 13", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.82\" LTPO AMOLED 120Hz", "large_phone", 23.2, 9.5, 8.0),
        ("oneplus-open", "phone", "OnePlus", "OnePlus Open", "android", "snapdragon-8-gen3", 16, "LPDDR5X", 512, "UFS 4.0", "7.82\" Foldable AMOLED 120Hz", "large_phone", 18.6, 8.5, 8.0),
        ("xiaomi-15-ultra", "phone", "Xiaomi", "Xiaomi 15 Ultra", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.73\" LTPO AMOLED 120Hz", "large_phone", 23.2, 9.5, 8.0),
        ("xiaomi-15-pro", "phone", "Xiaomi", "Xiaomi 15 Pro", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.73\" LTPO AMOLED 120Hz", "large_phone", 23.6, 9.0, 8.0),
        ("asus-rog-phone-9-pro", "phone", "ASUS", "ROG Phone 9 Pro", "android", "snapdragon-8-elite", 24, "LPDDR5X", 1024, "UFS 4.0", "6.78\" AMOLED 185Hz", "large_phone", 22.5, 11.0, 14.0),
        ("motorola-razr-50-ultra", "phone", "Motorola", "Razr 50 Ultra", "android", "snapdragon-8s-gen3", 12, "LPDDR5X", 512, "UFS 4.0", "6.9\" pOLED 165Hz Flip", "large_phone", 15.5, 7.0, 7.0),
        ("sony-xperia-1-vi", "phone", "Sony", "Xperia 1 VI", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "6.5\" LTPO OLED 120Hz", "large_phone", 19.3, 8.0, 7.0),
        ("vivo-x200-pro", "phone", "Vivo", "X200 Pro", "android", "dimensity-9400", 16, "LPDDR5X", 512, "UFS 4.0", "6.78\" LTPO AMOLED 120Hz", "large_phone", 23.2, 8.5, 8.0),
        ("nothing-phone-3", "phone", "Nothing", "Phone (3)", "android", "snapdragon-8s-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "6.7\" LTPO OLED 120Hz", "large_phone", 19.4, 7.0, 7.0),

        # =====================================================================
        # TABLETS (20)
        # =====================================================================
        ("apple-ipad-pro-13-m4", "tablet", "Apple", "iPad Pro 13\" (M4)", "ios", "apple-m4", 16, "LPDDR5X Unified", 1024, "Apple NVMe", "13.0\" Tandem OLED XDR 120Hz", "tablet", 38.99, 15.0, 14.0),
        ("apple-ipad-pro-11-m4", "tablet", "Apple", "iPad Pro 11\" (M4)", "ios", "apple-m4", 16, "LPDDR5X Unified", 512, "Apple NVMe", "11.0\" Tandem OLED XDR 120Hz", "tablet", 31.29, 14.0, 14.0),
        ("apple-ipad-air-13-m3", "tablet", "Apple", "iPad Air 13\" (M3)", "ios", "apple-m3", 8, "LPDDR5 Unified", 256, "Apple NVMe", "13.0\" Liquid Retina IPS", "tablet", 36.59, 12.0, 4.0),
        ("apple-ipad-air-11-m3", "tablet", "Apple", "iPad Air 11\" (M3)", "ios", "apple-m3", 8, "LPDDR5 Unified", 256, "Apple NVMe", "11.0\" Liquid Retina IPS", "tablet", 28.93, 12.0, 4.0),
        ("apple-ipad-mini-7", "tablet", "Apple", "iPad mini (A17 Pro)", "ios", "apple-a17-pro", 8, "LPDDR5", 256, "Apple NVMe", "8.3\" Liquid Retina IPS", "tablet", 19.3, 8.0, 3.0),
        ("apple-ipad-11-a16", "tablet", "Apple", "iPad (A16)", "ios", "apple-a16", 6, "LPDDR5", 128, "Apple NVMe", "10.9\" Liquid Retina IPS", "tablet", 28.6, 7.5, 3.0),
        ("samsung-galaxy-tab-s10-ultra", "tablet", "Samsung", "Galaxy Tab S10 Ultra", "android", "dimensity-9300", 16, "LPDDR5X", 1024, "UFS 4.0", "14.6\" Dynamic AMOLED 2X 120Hz", "tablet", 43.0, 14.0, 8.0),
        ("samsung-galaxy-tab-s10-plus", "tablet", "Samsung", "Galaxy Tab S10+", "android", "dimensity-9300", 12, "LPDDR5X", 512, "UFS 4.0", "12.4\" Dynamic AMOLED 2X 120Hz", "tablet", 38.8, 13.0, 7.0),
        ("samsung-galaxy-tab-s9", "tablet", "Samsung", "Galaxy Tab S9", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "11.0\" Dynamic AMOLED 2X 120Hz", "tablet", 32.5, 12.0, 7.0),
        ("microsoft-surface-pro-11-oled", "tablet", "Microsoft", "Surface Pro 11 OLED", "windows", "snapdragon-x-elite", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "13.0\" PixelSense OLED 120Hz", "tablet", 53.0, 23.0, 14.0),
        ("microsoft-surface-pro-11-intel", "tablet", "Microsoft", "Surface Pro 11 (Core Ultra)", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "13.0\" PixelSense OLED 120Hz", "tablet", 53.0, 20.0, 14.0),
        ("asus-rog-flow-z13-2025", "tablet", "ASUS", "ROG Flow Z13 (2025)", "windows", "amd-ryzen-ai-max-395", 64, "LPDDR5X Unified", 1024, "NVMe PCIe Gen4", "13.4\" Nebula 180Hz Touch", "tablet", 70.0, 75.0, 32.0),
        ("oneplus-pad-2", "tablet", "OnePlus", "OnePlus Pad 2", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 3.1", "12.1\" 3K LCD 144Hz", "tablet", 36.7, 12.0, 7.0),
        ("xiaomi-pad-7-pro", "tablet", "Xiaomi", "Xiaomi Pad 7 Pro", "android", "snapdragon-8s-gen3", 12, "LPDDR5X", 512, "UFS 4.0", "11.2\" 3.2K 144Hz", "tablet", 34.0, 11.0, 7.0),
        ("lenovo-tab-extreme", "tablet", "Lenovo", "Tab Extreme", "android", "dimensity-9300", 12, "LPDDR5X", 256, "UFS 3.1", "14.5\" 3K OLED 120Hz", "tablet", 47.0, 13.0, 7.0),
        ("lenovo-legion-tab-gen3", "tablet", "Lenovo", "Legion Tab Gen 3", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "8.8\" 2.5K 165Hz", "tablet", 25.3, 12.0, 7.0),
        ("google-pixel-tablet", "tablet", "Google", "Pixel Tablet", "android", "google-tensor-g4", 8, "LPDDR5", 256, "UFS 3.1", "10.95\" LCD 60Hz", "tablet", 27.0, 10.0, 3.0),
        ("honor-magicpad-2", "tablet", "Honor", "MagicPad 2", "android", "snapdragon-8s-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "12.3\" 3K OLED 144Hz", "tablet", 38.5, 11.0, 7.0),
        ("redmagic-nova-tablet", "tablet", "Nubia", "RedMagic Nova Gaming Tablet", "android", "snapdragon-8-gen3", 16, "LPDDR5X", 512, "UFS 4.0", "10.9\" 2.8K 144Hz", "tablet", 38.9, 15.0, 8.0),
        ("minisforum-v3-tablet", "tablet", "Minisforum", "V3 3-in-1 AI Tablet", "linux", "amd-ryzen-ai-9-hx370", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" QHD+ 165Hz Touch", "tablet", 50.8, 28.0, 14.0),

        # =====================================================================
        # LAPTOPS (30)
        # =====================================================================
        ("apple-macbook-pro-16-m4-max", "laptop", "Apple", "MacBook Pro 16\" (M4 Max)", "macos", "apple-m4-max", 128, "LPDDR5X Unified", 2048, "Apple NVMe", "16.2\" Liquid Retina XDR 120Hz", "laptop", 100.0, 65.0, 70.0),
        ("apple-macbook-pro-14-m4-max", "laptop", "Apple", "MacBook Pro 14\" (M4 Max)", "macos", "apple-m4-max", 64, "LPDDR5X Unified", 2048, "Apple NVMe", "14.2\" Liquid Retina XDR 120Hz", "laptop", 72.4, 58.0, 32.0),
        ("apple-macbook-pro-16-m4-pro", "laptop", "Apple", "MacBook Pro 16\" (M4 Pro)", "macos", "apple-m4-pro", 48, "LPDDR5X Unified", 1024, "Apple NVMe", "16.2\" Liquid Retina XDR 120Hz", "laptop", 100.0, 45.0, 32.0),
        ("apple-macbook-pro-14-m4-pro", "laptop", "Apple", "MacBook Pro 14\" (M4 Pro)", "macos", "apple-m4-pro", 24, "LPDDR5X Unified", 1024, "Apple NVMe", "14.2\" Liquid Retina XDR 120Hz", "laptop", 72.4, 40.0, 14.0),
        ("apple-macbook-pro-14-m4", "laptop", "Apple", "MacBook Pro 14\" (M4)", "macos", "apple-m4", 16, "LPDDR5X Unified", 512, "Apple NVMe", "14.2\" Liquid Retina XDR 120Hz", "laptop", 72.4, 24.0, 8.0),
        ("apple-macbook-air-15-m4", "laptop", "Apple", "MacBook Air 15\" (M4)", "macos", "apple-m4", 24, "LPDDR5X Unified", 512, "Apple NVMe", "15.3\" Liquid Retina IPS", "laptop", 66.5, 18.0, 14.0),
        ("apple-macbook-air-13-m4", "laptop", "Apple", "MacBook Air 13\" (M4)", "macos", "apple-m4", 16, "LPDDR5X Unified", 512, "Apple NVMe", "13.6\" Liquid Retina IPS", "laptop", 53.8, 16.0, 8.0),
        ("apple-macbook-pro-16-m3-max", "laptop", "Apple", "MacBook Pro 16\" (M3 Max)", "macos", "apple-m3-max", 64, "LPDDR5 Unified", 2048, "Apple NVMe", "16.2\" Liquid Retina XDR 120Hz", "laptop", 100.0, 60.0, 32.0),
        ("apple-macbook-air-13-m3", "laptop", "Apple", "MacBook Air 13\" (M3)", "macos", "apple-m3", 16, "LPDDR5 Unified", 512, "Apple NVMe", "13.6\" Liquid Retina IPS", "laptop", 52.6, 15.0, 8.0),
        ("apple-macbook-air-13-m2", "laptop", "Apple", "MacBook Air 13\" (M2)", "macos", "apple-m2", 16, "LPDDR5 Unified", 256, "Apple NVMe", "13.6\" Liquid Retina IPS", "laptop", 52.6, 15.0, 8.0),
        ("lenovo-thinkpad-x1-carbon-g13", "laptop", "Lenovo", "ThinkPad X1 Carbon Gen 13 Aura", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen5", "14.0\" 2.8K OLED 120Hz", "laptop", 57.0, 20.0, 14.0),
        ("lenovo-thinkpad-x1-carbon-linux", "laptop", "Lenovo", "ThinkPad X1 Carbon Gen 13 (Linux)", "linux", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen5", "14.0\" 2.8K OLED 120Hz", "laptop", 57.0, 20.0, 14.0),
        ("lenovo-thinkpad-t14s-gen6", "laptop", "Lenovo", "ThinkPad T14s Gen 6 (Snapdragon)", "windows", "snapdragon-x-elite", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" OLED 60Hz", "laptop", 58.0, 23.0, 14.0),
        ("lenovo-yoga-slim-7x", "laptop", "Lenovo", "Yoga Slim 7x", "windows", "snapdragon-x-elite", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.5\" 3K OLED 90Hz", "laptop", 70.0, 23.0, 14.0),
        ("lenovo-legion-pro-7i-g10", "laptop", "Lenovo", "Legion Pro 7i Gen 10", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 2048, "NVMe PCIe Gen5", "16.0\" WQXGA OLED 240Hz", "laptop", 99.9, 175.0, 32.0),
        ("dell-xps-13-9350", "laptop", "Dell", "XPS 13 (9350 Lunar Lake)", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "13.4\" 3K Tandem OLED", "laptop", 55.0, 18.0, 14.0),
        ("dell-xps-14-9440", "laptop", "Dell", "XPS 14 (9440)", "windows", "intel-ultra-7-155h", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.5\" 3.2K OLED 120Hz", "laptop", 69.5, 35.0, 14.0),
        ("dell-xps-16-9640", "laptop", "Dell", "XPS 16 (9640)", "windows", "intel-ultra-9-285hx", 64, "LPDDR5X", 2048, "NVMe PCIe Gen4", "16.3\" 4K OLED 90Hz", "laptop", 99.5, 80.0, 32.0),
        ("dell-precision-5690", "laptop", "Dell", "Precision 5690 Workstation", "linux", "intel-ultra-9-285hx", 64, "LPDDR5X", 2048, "NVMe PCIe Gen4", "16.0\" 4K OLED Touch", "laptop", 99.5, 110.0, 32.0),
        ("hp-spectre-x360-14", "laptop", "HP", "Spectre x360 14", "windows", "intel-ultra-7-155h", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" 2.8K OLED 120Hz", "laptop", 68.0, 28.0, 14.0),
        ("hp-omnibook-ultra-14", "laptop", "HP", "OmniBook Ultra 14", "windows", "amd-ryzen-ai-9-hx370", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" 2.2K Touch IPS", "laptop", 68.0, 28.0, 14.0),
        ("hp-zbook-ultra-g1a", "laptop", "HP", "ZBook Ultra G1a 14", "windows", "amd-ryzen-ai-max-395", 128, "LPDDR5X Unified", 2048, "NVMe PCIe Gen4", "14.0\" 2.8K OLED 120Hz", "laptop", 74.5, 65.0, 70.0),
        ("asus-zenbook-s14", "laptop", "ASUS", "Zenbook S 14 OLED", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" 3K Lumina OLED 120Hz", "laptop", 72.0, 20.0, 14.0),
        ("asus-rog-zephyrus-g14-2025", "laptop", "ASUS", "ROG Zephyrus G14 (2025)", "windows", "amd-ryzen-ai-9-hx370", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" 3K Nebula OLED 120Hz", "laptop", 73.0, 90.0, 14.0),
        ("asus-proart-p16", "laptop", "ASUS", "ProArt P16", "windows", "amd-ryzen-ai-9-hx370", 64, "LPDDR5X", 2048, "NVMe PCIe Gen4", "16.0\" 4K OLED Touch", "laptop", 90.0, 105.0, 32.0),
        ("microsoft-surface-laptop-7", "laptop", "Microsoft", "Surface Laptop 7 (15\")", "windows", "snapdragon-x-elite", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "15.0\" PixelSense 120Hz", "laptop", 66.0, 23.0, 14.0),
        ("razer-blade-16-2025", "laptop", "Razer", "Blade 16 (2025)", "windows", "amd-ryzen-ai-9-hx370", 64, "LPDDR5X", 2048, "NVMe PCIe Gen4", "16.0\" QHD+ OLED 240Hz", "laptop", 90.0, 160.0, 32.0),
        ("framework-laptop-16", "laptop", "Framework", "Laptop 16 (DIY Linux)", "linux", "amd-ryzen-ai-9-hx370", 64, "DDR5-5600", 2048, "NVMe PCIe Gen4", "16.0\" 2.5K 165Hz Matte", "laptop", 85.0, 65.0, 32.0),
        ("system76-oryx-pro", "laptop", "System76", "Oryx Pro (Pop!_OS)", "linux", "intel-ultra-9-285hx", 64, "DDR5-5600", 2048, "NVMe PCIe Gen4", "16.0\" 2.5K 240Hz", "laptop", 80.0, 130.0, 32.0),
        ("acer-swift-14-ai", "laptop", "Acer", "Swift 14 AI", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" 2.8K OLED 90Hz", "laptop", 65.0, 18.0, 14.0),

        # =====================================================================
        # DESKTOPS (20)
        # =====================================================================
        ("apple-mac-studio-m4-max", "desktop", "Apple", "Mac Studio (M4 Max)", "macos", "apple-m4-max", 128, "LPDDR5X Unified", 2048, "Apple NVMe", "External Studio Display 5K", "desktop_wide", 0.0, 115.0, 70.0),
        ("apple-mac-studio-m3-ultra", "desktop", "Apple", "Mac Studio (M3 Ultra)", "macos", "apple-m3-ultra", 512, "LPDDR5X Unified", 4096, "Apple NVMe", "External Pro Display XDR 6K", "desktop_wide", 0.0, 210.0, 405.0),
        ("apple-mac-pro-m4-ultra", "desktop", "Apple", "Mac Pro (M4 Ultra)", "macos", "apple-m4-ultra", 256, "LPDDR5X Unified", 4096, "Apple NVMe", "External Pro Display XDR 6K", "desktop_wide", 0.0, 240.0, 235.0),
        ("apple-mac-mini-m4-pro", "desktop", "Apple", "Mac mini (M4 Pro)", "macos", "apple-m4-pro", 64, "LPDDR5X Unified", 1024, "Apple NVMe", "External 4K/5K Monitor", "desktop_wide", 0.0, 65.0, 32.0),
        ("apple-mac-mini-m4", "desktop", "Apple", "Mac mini (M4)", "macos", "apple-m4", 24, "LPDDR5X Unified", 512, "Apple NVMe", "External 4K Monitor", "desktop_wide", 0.0, 35.0, 14.0),
        ("apple-imac-24-m4", "desktop", "Apple", "iMac 24\" (M4)", "macos", "apple-m4", 32, "LPDDR5X Unified", 1024, "Apple NVMe", "24.0\" 4.5K Retina All-in-One", "desktop_wide", 0.0, 45.0, 14.0),
        ("nvidia-dgx-spark-gb10", "desktop", "NVIDIA", "DGX Spark (Project DIGITS)", "linux", "nvidia-gb10", 128, "LPDDR5X Unified", 4096, "NVMe PCIe Gen5", "Headless / 4K HDMI 2.1", "desktop_wide", 0.0, 170.0, 200.0),
        ("framework-desktop-strix-halo", "desktop", "Framework", "Framework Desktop (AI Max+ 395)", "linux", "amd-ryzen-ai-max-395", 128, "LPDDR5X Unified", 2048, "NVMe PCIe Gen4", "External Dual 4K Display", "desktop_wide", 0.0, 120.0, 70.0),
        ("hp-z2-mini-g1a", "desktop", "HP", "Z2 Mini G1a AI Workstation", "windows", "amd-ryzen-ai-max-395", 128, "LPDDR5X Unified", 2048, "NVMe PCIe Gen4", "External Dual 4K Display", "desktop_wide", 0.0, 120.0, 70.0),
        ("dell-alienware-area51-rtx5090", "desktop", "Dell / Alienware", "Area-51 Desktop (RTX 5090)", "windows", "intel-ultra-9-285k", 64, "DDR5-6400", 4096, "NVMe PCIe Gen5", "External 32\" 4K OLED 240Hz", "desktop_wide", 0.0, 620.0, 32.0),
        ("lenovo-thinkstation-p8", "desktop", "Lenovo", "ThinkStation P8 (Threadripper)", "linux", "amd-threadripper-7980x", 256, "DDR5 ECC RDIMM", 8192, "NVMe PCIe Gen5 RAID", "External Dual 4K Pro Display", "desktop_wide", 0.0, 1250.0, 120.0),
        ("system76-thelio-mega", "desktop", "System76", "Thelio Mega AI Workstation", "linux", "amd-threadripper-7980x", 256, "DDR5 ECC", 4096, "NVMe PCIe Gen5", "External 4K Linux Monitor", "desktop_wide", 0.0, 1200.0, 120.0),
        ("corsair-vengeance-i8200", "desktop", "Corsair", "Vengeance i8200 (RTX 5090)", "windows", "intel-ultra-9-285k", 64, "DDR5-6400", 4096, "NVMe PCIe Gen5", "External Ultrawide OLED", "desktop_wide", 0.0, 600.0, 32.0),
        ("hp-omen-45l-rtx5090", "desktop", "HP", "OMEN 45L Cryo (RTX 5090)", "windows", "amd-ryzen-9-9950x", 64, "DDR5-6000", 2048, "NVMe PCIe Gen5", "External 4K Display", "desktop_wide", 0.0, 600.0, 32.0),
        ("asus-rog-g700-rtx5080", "desktop", "ASUS", "ROG G700 Desktop (RTX 5080)", "windows", "amd-ryzen-7-9800x3d", 64, "DDR5-6000", 2048, "NVMe PCIe Gen4", "External 4K OLED Monitor", "desktop_wide", 0.0, 450.0, 24.0),
        ("msi-meg-vision-x-ai", "desktop", "MSI", "MEG Vision X AI (2nd Gen)", "windows", "intel-ultra-9-285k", 64, "DDR5-6400", 2048, "NVMe PCIe Gen5", "Front AI Touchscreen + 4K", "desktop_wide", 0.0, 600.0, 32.0),
        ("dell-precision-7960-tower", "desktop", "Dell", "Precision 7960 AI Tower", "windows", "intel-i9-14900k", 128, "DDR5 ECC", 4096, "NVMe PCIe Gen4", "External Dual 4K Monitor", "desktop_wide", 0.0, 580.0, 32.0),
        ("minisforum-ai-x1-pro", "desktop", "Minisforum", "AI X1 Pro Mini PC", "linux", "amd-ryzen-ai-9-hx370", 64, "DDR5-5600", 2048, "NVMe PCIe Gen4", "External 4K Monitor", "desktop_wide", 0.0, 65.0, 32.0),
        ("asus-nuc-15-pro", "desktop", "ASUS", "NUC 15 Pro Mini Desktop", "windows", "intel-ultra-7-258v", 32, "DDR5-5600", 1024, "NVMe PCIe Gen4", "External Dual 4K Monitor", "desktop_wide", 0.0, 35.0, 14.0),
        ("lambda-vector-pro-linux", "desktop", "Lambda", "Vector Pro AI Desktop (Linux)", "linux", "amd-ryzen-9-9950x", 128, "DDR5-6000", 4096, "NVMe PCIe Gen5", "Headless / 4K Workstation", "desktop_wide", 0.0, 650.0, 70.0),
    ]

    assert len(raw) == 100, f"Expected exactly 100 devices, got {len(raw)}"
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for rank, r in enumerate(raw, start=1):
        did = r[0]
        assert did not in seen, f"Duplicate device id: {did}"
        seen.add(did)
        chip = CHIPS_BY_ID[r[5]]
        profile = _compute_recommended_profile(
            device_type=r[1],
            os_id=r[4],
            ram_gb=r[6],
            thermal_w=r[13],
            max_local_b=r[14],
        )
        out.append(
            {
                "id": did,
                "rank": rank,
                "device_type": r[1],
                "make": r[2],
                "model": r[3],
                "os_id": r[4],
                "chip_id": r[5],
                "cpu": chip["cpu_spec"],
                "gpu": chip["gpu_spec"],
                "ram_gb": r[6],
                "ram_type": r[7],
                "storage_gb": r[8],
                "storage_type": r[9],
                "display_spec": r[10],
                "screen_class": r[11],
                "battery_wh": r[12],
                "thermal_envelope_w": r[13],
                "max_local_model_b": r[14],
                "recommended_profile": profile,
            }
        )
    return out


TOP_100_DEVICES: list[dict[str, Any]] = _build_top_100_devices()


# =============================================================================
# 3. IDEMPOTENT SQLITE SEEDING
# =============================================================================
def ensure_devices_seeded(db: CinterDB) -> None:
    """Populate `operating_systems`, `hardware_chips`, and `devices` if not yet seeded."""
    with db.connect() as conn:
        os_cnt = conn.execute("SELECT COUNT(*) FROM operating_systems").fetchone()[0]
        chip_cnt = conn.execute("SELECT COUNT(*) FROM hardware_chips").fetchone()[0]
        dev_cnt = conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0]

        if os_cnt < len(TOP_5_OS):
            conn.executemany(
                """
                INSERT OR REPLACE INTO operating_systems (
                    id, name, vendor, kernel, category, market_rank,
                    default_scheduler, cooling_policy, max_parallel_default,
                    ui_density, supports_local_cli, notes
                ) VALUES (
                    :id, :name, :vendor, :kernel, :category, :market_rank,
                    :default_scheduler, :cooling_policy, :max_parallel_default,
                    :ui_density, :supports_local_cli, :notes
                )
                """,
                TOP_5_OS,
            )

        if chip_cnt < len(HARDWARE_CHIPS):
            conn.executemany(
                """
                INSERT OR REPLACE INTO hardware_chips (
                    id, chip_name, vendor, architecture, process_nm,
                    cpu_spec, cpu_cores, perf_cores, eff_cores,
                    gpu_spec, gpu_cores, npu_tops, tdp_watts, thermal_tier
                ) VALUES (
                    :id, :chip_name, :vendor, :architecture, :process_nm,
                    :cpu_spec, :cpu_cores, :perf_cores, :eff_cores,
                    :gpu_spec, :gpu_cores, :npu_tops, :tdp_watts, :thermal_tier
                )
                """,
                HARDWARE_CHIPS,
            )

        if dev_cnt < len(TOP_100_DEVICES):
            rows = [
                {**d, "recommended_profile_json": json.dumps(d["recommended_profile"])}
                for d in TOP_100_DEVICES
            ]
            conn.executemany(
                """
                INSERT OR REPLACE INTO devices (
                    id, rank, device_type, make, model, os_id, chip_id,
                    cpu, gpu, ram_gb, ram_type, storage_gb, storage_type,
                    display_spec, screen_class, battery_wh, thermal_envelope_w,
                    max_local_model_b, recommended_profile_json
                ) VALUES (
                    :id, :rank, :device_type, :make, :model, :os_id, :chip_id,
                    :cpu, :gpu, :ram_gb, :ram_type, :storage_gb, :storage_type,
                    :display_spec, :screen_class, :battery_wh, :thermal_envelope_w,
                    :max_local_model_b, :recommended_profile_json
                )
                """,
                rows,
            )


# =============================================================================
# 4. PARAMETERIZED SQL QUERIES (OS, CHIPS, DEVICES, ANALYTICS)
# =============================================================================
def _hydrate_device_row(row: Any) -> dict[str, Any]:
    d = dict(row)
    raw_prof = d.pop("recommended_profile_json", "{}")
    try:
        d["recommended_profile"] = json.loads(raw_prof)
    except json.JSONDecodeError:
        d["recommended_profile"] = {}
    return d


def query_operating_systems(db: CinterDB) -> list[dict[str, Any]]:
    ensure_devices_seeded(db)
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT
                o.*,
                COUNT(d.id) AS device_count,
                ROUND(COALESCE(AVG(d.ram_gb), 0), 1) AS avg_ram_gb,
                ROUND(COALESCE(AVG(d.storage_gb), 0), 0) AS avg_storage_gb,
                ROUND(COALESCE(MAX(d.max_local_model_b), 0), 1) AS max_local_model_b
            FROM operating_systems o
            LEFT JOIN devices d ON d.os_id = o.id
            GROUP BY o.id
            ORDER BY o.market_rank ASC
            """
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["supports_local_cli"] = bool(d["supports_local_cli"])
        out.append(d)
    return out


def query_chips(db: CinterDB, *, vendor: str | None = None) -> list[dict[str, Any]]:
    ensure_devices_seeded(db)
    params: list[Any] = []
    where = ""
    if vendor and vendor.lower() != "all":
        where = "WHERE LOWER(c.vendor) LIKE ?"
        params.append(f"%{vendor.strip().lower()}%")
    with db.connect() as conn:
        rows = conn.execute(
            f"""
            SELECT
                c.*,
                COUNT(d.id) AS device_count
            FROM hardware_chips c
            LEFT JOIN devices d ON d.chip_id = c.id
            {where}
            GROUP BY c.id
            ORDER BY c.npu_tops DESC, c.cpu_cores DESC
            """,
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def query_device_makes(db: CinterDB) -> list[dict[str, Any]]:
    ensure_devices_seeded(db)
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT make, COUNT(*) AS device_count,
                   MIN(ram_gb) AS min_ram_gb, MAX(ram_gb) AS max_ram_gb
            FROM devices
            GROUP BY make
            ORDER BY device_count DESC, make ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


ALLOWED_SORT_COLS: dict[str, str] = {
    "rank": "d.rank",
    "ram_gb": "d.ram_gb",
    "storage_gb": "d.storage_gb",
    "max_local_model_b": "d.max_local_model_b",
    "thermal_envelope_w": "d.thermal_envelope_w",
    "npu_tops": "c.npu_tops",
    "cpu_cores": "c.cpu_cores",
}


def query_devices(
    db: CinterDB,
    *,
    device_type: str | None = None,
    os_id: str | None = None,
    make: str | None = None,
    chip_id: str | None = None,
    min_ram_gb: int | None = None,
    min_storage_gb: int | None = None,
    search: str | None = None,
    sort_by: str = "rank",
    order: str = "asc",
    limit: int = 250,
) -> dict[str, Any]:
    ensure_devices_seeded(db)
    clauses: list[str] = []
    params: list[Any] = []

    if device_type and device_type.strip().lower() != "all":
        dt = device_type.strip().lower()
        if dt == "mobile":
            clauses.append("d.device_type IN ('phone', 'tablet')")
        elif dt == "desktop_laptop":
            clauses.append("d.device_type IN ('laptop', 'desktop')")
        else:
            clauses.append("LOWER(d.device_type) = ?")
            params.append(dt)
    if os_id and os_id.strip().lower() != "all":
        clauses.append("LOWER(d.os_id) = ?")
        params.append(os_id.strip().lower())
    if make and make.strip().lower() != "all":
        clauses.append("LOWER(d.make) = ?")
        params.append(make.strip().lower())
    if chip_id and chip_id.strip().lower() != "all":
        clauses.append("LOWER(d.chip_id) = ?")
        params.append(chip_id.strip().lower())
    if min_ram_gb is not None and min_ram_gb > 0:
        clauses.append("d.ram_gb >= ?")
        params.append(int(min_ram_gb))
    if min_storage_gb is not None and min_storage_gb > 0:
        clauses.append("d.storage_gb >= ?")
        params.append(int(min_storage_gb))
    if search and search.strip():
        q = f"%{search.strip().lower()}%"
        clauses.append(
            "(LOWER(d.make) LIKE ? OR LOWER(d.model) LIKE ? OR LOWER(d.cpu) LIKE ? "
            "OR LOWER(d.gpu) LIKE ? OR LOWER(c.chip_name) LIKE ? OR LOWER(o.name) LIKE ? OR LOWER(d.device_type) LIKE ?)"
        )
        params.extend([q] * 7)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sort_col = ALLOWED_SORT_COLS.get((sort_by or "rank").strip().lower(), "d.rank")
    sort_dir = "DESC" if (order or "asc").strip().lower() == "desc" else "ASC"
    safe_limit = max(1, min(int(limit), 300))

    sql = f"""
        SELECT
            d.*,
            o.name AS os_name,
            o.vendor AS os_vendor,
            o.kernel AS os_kernel,
            o.default_scheduler AS os_scheduler,
            o.cooling_policy AS os_cooling_policy,
            c.chip_name,
            c.vendor AS chip_vendor,
            c.architecture AS chip_arch,
            c.process_nm,
            c.cpu_cores,
            c.perf_cores,
            c.eff_cores,
            c.gpu_cores,
            c.npu_tops,
            c.thermal_tier
        FROM devices d
        JOIN operating_systems o ON o.id = d.os_id
        JOIN hardware_chips c ON c.id = d.chip_id
        {where_sql}
        ORDER BY {sort_col} {sort_dir}, d.rank ASC
        LIMIT ?
    """
    with db.connect() as conn:
        rows = conn.execute(sql, [*params, safe_limit]).fetchall()
        type_rows = conn.execute(
            "SELECT device_type, COUNT(*) AS cnt FROM devices GROUP BY device_type"
        ).fetchall()

    devices = [_hydrate_device_row(r) for r in rows]
    type_counts = {r["device_type"]: r["cnt"] for r in type_rows}

    return {
        "total_registry": sum(type_counts.values()),
        "filtered_count": len(devices),
        "type_counts": type_counts,
        "operating_systems": query_operating_systems(db),
        "makes": query_device_makes(db),
        "devices": devices,
    }


def get_device_by_id(db: CinterDB, device_id: str) -> dict[str, Any] | None:
    ensure_devices_seeded(db)
    with db.connect() as conn:
        row = conn.execute(
            """
            SELECT
                d.*,
                o.name AS os_name,
                o.vendor AS os_vendor,
                o.kernel AS os_kernel,
                o.default_scheduler AS os_scheduler,
                o.cooling_policy AS os_cooling_policy,
                c.chip_name,
                c.vendor AS chip_vendor,
                c.architecture AS chip_arch,
                c.process_nm,
                c.cpu_cores,
                c.perf_cores,
                c.eff_cores,
                c.gpu_cores,
                c.npu_tops,
                c.thermal_tier
            FROM devices d
            JOIN operating_systems o ON o.id = d.os_id
            JOIN hardware_chips c ON c.id = d.chip_id
            WHERE d.id = ?
            """,
            (device_id.strip().lower(),),
        ).fetchone()
    return _hydrate_device_row(row) if row else None


def query_hardware_analytics(db: CinterDB) -> dict[str, Any]:
    """Run relational SQL aggregations across devices, operating_systems, and hardware_chips."""
    ensure_devices_seeded(db)
    with db.connect() as conn:
        by_type = [
            dict(r)
            for r in conn.execute(
                """
                SELECT device_type, COUNT(*) AS count,
                       ROUND(AVG(ram_gb), 1) AS avg_ram_gb,
                       ROUND(AVG(storage_gb), 0) AS avg_storage_gb,
                       ROUND(AVG(thermal_envelope_w), 1) AS avg_watts,
                       MAX(max_local_model_b) AS peak_local_model_b
                FROM devices
                GROUP BY device_type
                ORDER BY count DESC
                """
            ).fetchall()
        ]
        by_chip_vendor = [
            dict(r)
            for r in conn.execute(
                """
                SELECT c.vendor, COUNT(d.id) AS device_count,
                       ROUND(AVG(c.npu_tops), 1) AS avg_npu_tops,
                       ROUND(AVG(d.ram_gb), 1) AS avg_ram_gb
                FROM devices d
                JOIN hardware_chips c ON c.id = d.chip_id
                GROUP BY c.vendor
                ORDER BY device_count DESC
                """
            ).fetchall()
        ]
        top_local_ai = [
            dict(r)
            for r in conn.execute(
                """
                SELECT d.id, d.make, d.model, d.device_type, o.name AS os_name,
                       c.chip_name, d.ram_gb, d.storage_gb, d.max_local_model_b, d.thermal_envelope_w
                FROM devices d
                JOIN operating_systems o ON o.id = d.os_id
                JOIN hardware_chips c ON c.id = d.chip_id
                ORDER BY d.max_local_model_b DESC, d.ram_gb DESC
                LIMIT 10
                """
            ).fetchall()
        ]
        efficiency_leaders = [
            dict(r)
            for r in conn.execute(
                """
                SELECT d.id, d.make, d.model, d.device_type, c.chip_name,
                       d.ram_gb, d.thermal_envelope_w, d.max_local_model_b,
                       ROUND(d.max_local_model_b / MAX(1.0, d.thermal_envelope_w), 3) AS b_per_watt
                FROM devices d
                JOIN hardware_chips c ON c.id = d.chip_id
                ORDER BY b_per_watt DESC, d.ram_gb DESC
                LIMIT 10
                """
            ).fetchall()
        ]

    return {
        "by_type": by_type,
        "by_os": query_operating_systems(db),
        "by_chip_vendor": by_chip_vendor,
        "top_local_ai_devices": top_local_ai,
        "efficiency_leaders": efficiency_leaders,
        "tables": [
            "operating_systems (5)",
            f"hardware_chips ({len(HARDWARE_CHIPS)})",
            f"devices ({sum(r['count'] for r in by_type)})",
            f"device_configs ({sum(r['count'] for r in by_type) * 18})",
            "device_active_config (1)",
        ],
    }


# =============================================================================
# 5. REAL HOST + CLIENT BROWSER HARDWARE AUTO-DETECTION
# =============================================================================
def _sysctl_str(key: str) -> str:
    try:
        proc = subprocess.run(["/usr/sbin/sysctl", "-n", key], capture_output=True, text=True, timeout=1.5)
        if proc.returncode == 0:
            return proc.stdout.strip()
    except Exception:
        pass
    return ""


def detect_host_hardware() -> dict[str, Any]:
    """Detect the local host machine's OS, chip, CPU cores, RAM, and storage safely."""
    sys_name = platform.system().lower()
    if sys_name == "darwin":
        os_id = "macos"
    elif sys_name == "windows":
        os_id = "windows"
    else:
        os_id = "linux"

    arch = platform.machine() or "unknown"
    cpu_cores = os.cpu_count() or 8
    chip_brand = platform.processor() or arch
    hw_model = ""
    ram_gb = 16

    if os_id == "macos":
        brand = _sysctl_str("machdep.cpu.brand_string")
        if brand:
            chip_brand = brand
        hw_model = _sysctl_str("hw.model")
        mem_str = _sysctl_str("hw.memsize")
        if mem_str.isdigit():
            ram_gb = max(4, round(int(mem_str) / (1024**3)))
    else:
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                ram_gb = max(4, round((pages * page_size) / (1024**3)))
        except Exception:
            pass

    storage_gb = 512
    try:
        total_bytes = shutil.disk_usage("/").total
        storage_gb = max(64, round(total_bytes / (1024**3)))
    except Exception:
        pass

    return {
        "os_id": os_id,
        "arch": arch,
        "cpu_cores": cpu_cores,
        "chip_brand": chip_brand,
        "hw_model": hw_model,
        "ram_gb": ram_gb,
        "storage_gb": storage_gb,
    }


def _infer_os_and_type_from_hints(hints: dict[str, Any], host: dict[str, Any]) -> tuple[str, str]:
    ua = str(hints.get("user_agent") or "").lower()
    plat = str(hints.get("platform") or "").lower()
    sw = int(hints.get("screen_width") or 0)
    sh = int(hints.get("screen_height") or 0)
    min_dim = min(sw, sh) if sw and sh else 0
    max_dim = max(sw, sh) if sw and sh else 0
    touch = int(hints.get("max_touch_points") or 0)

    # Detect OS
    if "iphone" in ua or "ipad" in ua or ("macintel" in plat and touch >= 2):
        os_id = "ios"
    elif "android" in ua:
        os_id = "android"
    elif "windows" in ua or "win32" in plat or "win64" in plat:
        os_id = "windows"
    elif "mac os" in ua or "macintosh" in ua or "mac" in plat:
        os_id = "macos"
    elif "linux" in ua or "x11" in ua:
        os_id = "linux"
    else:
        os_id = host["os_id"]

    # Detect Device Form Factor
    if "iphone" in ua:
        dtype = "phone"
    elif "ipad" in ua or ("macintel" in plat and touch >= 2):
        dtype = "tablet"
    elif os_id == "android":
        if "mobile" in ua and (min_dim == 0 or min_dim < 600):
            dtype = "phone"
        elif min_dim >= 600 or "tablet" in ua or "tab " in ua:
            dtype = "tablet"
        else:
            dtype = "phone"
    else:
        # macOS / Windows / Linux: infer laptop vs desktop from screen + host hw_model + cores
        hw_low = host.get("hw_model", "").lower()
        if any(k in hw_low for k in ("macstudio", "macpro", "macmini", "imac")):
            dtype = "desktop"
        elif any(k in hw_low for k in ("macbook",)):
            dtype = "laptop"
        elif max_dim >= 2200 and touch == 0 and int(hints.get("hardware_concurrency") or host["cpu_cores"]) >= 16:
            dtype = "desktop"
        else:
            dtype = "laptop"

    return os_id, dtype


def autodetect_device(
    db: CinterDB,
    *,
    client_hints: dict[str, Any] | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """Score all 100 SQLite devices against browser hints + local host specs and return the best match."""
    ensure_devices_seeded(db)
    hints = dict(client_hints or {})
    host = detect_host_hardware()
    os_id, device_type = _infer_os_and_type_from_hints(hints, host)

    ua = str(hints.get("user_agent") or "").lower()
    gpu_hint = str(hints.get("gpu_renderer") or "").lower()
    cores_hint = int(hints.get("hardware_concurrency") or host["cpu_cores"] or 8)
    ram_hint = int(hints.get("device_memory_gb") or 0)
    is_local = bool(hints.get("is_local_host", True))

    # If client is running on the same OS as the local host, enrich with exact host RAM/chip
    chip_hint = gpu_hint
    if is_local and os_id == host["os_id"]:
        ram_hint = host["ram_gb"]
        cores_hint = host["cpu_cores"]
        chip_hint = f"{gpu_hint} {host['chip_brand']} {host['hw_model']}".lower()

    all_devs = query_devices(db, limit=100)["devices"]
    scored: list[tuple[float, dict[str, Any]]] = []

    for d in all_devs:
        score = 0.0
        if d["os_id"] == os_id:
            score += 45.0
        if d["device_type"] == device_type:
            score += 30.0

        # Chip / GPU string match
        chip_low = d["chip_name"].lower()
        for token in ("m4 ultra", "m4 max", "m4 pro", "m4", "m3 ultra", "m3 max", "m3", "m2",
                      "rtx 5090", "rtx 5080", "rtx 4090", "adreno 830", "adreno 750", "snapdragon",
                      "tensor", "a19", "a18", "a17", "ryzen", "core ultra", "intel"):
            if token in chip_hint and (token in chip_low or token in d["gpu"].lower()):
                score += 18.0
                break

        # Brand/model hint match in UA
        if d["make"].lower() in ua:
            score += 10.0
        for part in d["model"].lower().replace("\"", "").split():
            if len(part) >= 4 and part in ua:
                score += 4.0

        # RAM closeness
        if ram_hint > 0:
            diff_ram = abs(d["ram_gb"] - ram_hint)
            score += max(0.0, 12.0 - (diff_ram / max(4.0, ram_hint * 0.25)) * 4.0)

        # CPU cores closeness
        diff_cores = abs(int(d["cpu_cores"]) - cores_hint)
        score += max(0.0, 8.0 - diff_cores * 0.6)

        # Slight tie-break favoring higher-ranked flagship devices
        score += max(0.0, (101 - d["rank"]) * 0.02)
        scored.append((round(score, 2), d))

    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best_dev = scored[0]
    confidence = round(min(99.0, max(55.0, best_score)), 1)

    detected_payload = {
        "detected_os_id": os_id,
        "detected_device_type": device_type,
        "confidence_pct": confidence,
        "host_hardware": host,
        "client_hints": {
            "user_agent": str(hints.get("user_agent") or "")[:200],
            "platform": str(hints.get("platform") or ""),
            "screen_width": hints.get("screen_width"),
            "screen_height": hints.get("screen_height"),
            "hardware_concurrency": cores_hint,
            "device_memory_gb": ram_hint,
            "gpu_renderer": str(hints.get("gpu_renderer") or "")[:120],
        },
        "matched_device": best_dev,
        "top_candidates": [
            {"id": d["id"], "make": d["make"], "model": d["model"], "os_name": d["os_name"], "score": sc}
            for sc, d in scored[:5]
        ],
    }

    if persist:
        # Persist detected telemetry without clobbering an explicit manual override unless none exists
        existing = _read_active_config_row(db)
        if existing is None or existing["selection_mode"] == "auto":
            rec = best_dev["recommended_profile"]
            _upsert_active_config(
                db,
                selection_mode="auto",
                device_id=best_dev["id"],
                os_id=best_dev["os_id"],
                make_override="",
                model_override="",
                chip_override="",
                cpu_override="",
                gpu_override="",
                ram_gb_override=None,
                storage_gb_override=None,
                max_context_tokens=int(rec.get("max_context_tokens", 64000)),
                max_concurrent_arena=int(rec.get("max_concurrent_arena", 4)),
                cache_cap_mb=int(rec.get("cache_cap_mb", 512)),
                ui_layout="auto",
                power_mode=str(rec.get("power_mode", "balanced")),
                auto_apply_toggles=True,
                detected_client=detected_payload["client_hints"],
            )
        else:
            with db.connect() as conn:
                conn.execute(
                    "UPDATE device_active_config SET detected_client_json = ?, updated_at = ? WHERE id = 1",
                    (json.dumps(detected_payload["client_hints"]), utc_now()),
                )

    return detected_payload


# =============================================================================
# 6. ACTIVE PROFILE + MANUAL OVERRIDE DETAILED CONFIG
# =============================================================================
def _read_active_config_row(db: CinterDB) -> dict[str, Any] | None:
    ensure_devices_seeded(db)
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM device_active_config WHERE id = 1").fetchone()
    return dict(row) if row else None


def _upsert_active_config(
    db: CinterDB,
    *,
    selection_mode: str,
    device_id: str,
    os_id: str,
    make_override: str,
    model_override: str,
    chip_override: str,
    cpu_override: str,
    gpu_override: str,
    ram_gb_override: int | None,
    storage_gb_override: int | None,
    max_context_tokens: int,
    max_concurrent_arena: int,
    cache_cap_mb: int,
    ui_layout: str,
    power_mode: str,
    auto_apply_toggles: bool,
    detected_client: dict[str, Any],
) -> None:
    now = utc_now()
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO device_active_config (
                id, selection_mode, device_id, os_id,
                make_override, model_override, chip_override, cpu_override, gpu_override,
                ram_gb_override, storage_gb_override,
                max_context_tokens, max_concurrent_arena, cache_cap_mb,
                ui_layout, power_mode, auto_apply_toggles,
                detected_client_json, updated_at
            ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                selection_mode = excluded.selection_mode,
                device_id = excluded.device_id,
                os_id = excluded.os_id,
                make_override = excluded.make_override,
                model_override = excluded.model_override,
                chip_override = excluded.chip_override,
                cpu_override = excluded.cpu_override,
                gpu_override = excluded.gpu_override,
                ram_gb_override = excluded.ram_gb_override,
                storage_gb_override = excluded.storage_gb_override,
                max_context_tokens = excluded.max_context_tokens,
                max_concurrent_arena = excluded.max_concurrent_arena,
                cache_cap_mb = excluded.cache_cap_mb,
                ui_layout = excluded.ui_layout,
                power_mode = excluded.power_mode,
                auto_apply_toggles = excluded.auto_apply_toggles,
                detected_client_json = excluded.detected_client_json,
                updated_at = excluded.updated_at
            """,
            (
                selection_mode,
                device_id,
                os_id,
                make_override,
                model_override,
                chip_override,
                cpu_override,
                gpu_override,
                ram_gb_override,
                storage_gb_override,
                max_context_tokens,
                max_concurrent_arena,
                cache_cap_mb,
                ui_layout,
                power_mode,
                1 if auto_apply_toggles else 0,
                json.dumps(detected_client),
                now,
            ),
        )


def get_active_device_profile(db: CinterDB) -> dict[str, Any]:
    ensure_devices_seeded(db)
    row = _read_active_config_row(db)
    if row is None:
        autodetect_device(db, client_hints={}, persist=True)
        row = _read_active_config_row(db)
    assert row is not None

    base_dev = get_device_by_id(db, row["device_id"]) or get_device_by_id(db, "apple-macbook-pro-16-m4-max")
    assert base_dev is not None

    os_rows = {o["id"]: o for o in query_operating_systems(db)}
    eff_os_id = row["os_id"] if row["os_id"] in os_rows else base_dev["os_id"]
    eff_os = os_rows[eff_os_id]

    eff_ram = int(row["ram_gb_override"]) if row["ram_gb_override"] else int(base_dev["ram_gb"])
    eff_storage = int(row["storage_gb_override"]) if row["storage_gb_override"] else int(base_dev["storage_gb"])
    eff_make = row["make_override"] or base_dev["make"]
    eff_model = row["model_override"] or base_dev["model"]
    eff_chip = row["chip_override"] or base_dev["chip_name"]
    eff_cpu = row["cpu_override"] or base_dev["cpu"]
    eff_gpu = row["gpu_override"] or base_dev["gpu"]

    eff_max_local_b = base_dev["max_local_model_b"]
    if row["ram_gb_override"]:
        # Recompute comfortable 4-bit local LLM ceiling (~0.65B params per GB RAM)
        eff_max_local_b = round(max(1.5, min(405.0, eff_ram * 0.65)), 1)

    rec = _compute_recommended_profile(
        device_type=base_dev["device_type"],
        os_id=eff_os_id,
        ram_gb=eff_ram,
        thermal_w=float(base_dev["thermal_envelope_w"]),
        max_local_b=eff_max_local_b,
    )
    if row["power_mode"] == "battery_saver":
        rec["toggles"] = {"tier0_cache": True, "context_compaction": True, "tool_dedup": True, "ecore_cool": True}
    elif row["power_mode"] == "performance":
        rec["toggles"] = {"tier0_cache": True, "context_compaction": True, "tool_dedup": True, "ecore_cool": False}

    try:
        detected_client = json.loads(row.get("detected_client_json") or "{}")
    except json.JSONDecodeError:
        detected_client = {}

    return {
        "selection_mode": row["selection_mode"],
        "device_id": base_dev["id"],
        "device_type": base_dev["device_type"],
        "os_id": eff_os_id,
        "os_name": eff_os["name"],
        "os_scheduler": eff_os["default_scheduler"],
        "os_cooling_policy": eff_os["cooling_policy"],
        "effective_specs": {
            "make": eff_make,
            "model": eff_model,
            "chip": eff_chip,
            "cpu": eff_cpu,
            "gpu": eff_gpu,
            "ram_gb": eff_ram,
            "ram_type": base_dev["ram_type"],
            "storage_gb": eff_storage,
            "storage_type": base_dev["storage_type"],
            "display_spec": base_dev["display_spec"],
            "thermal_envelope_w": base_dev["thermal_envelope_w"],
            "max_local_model_b": eff_max_local_b,
        },
        "overrides": {
            "make_override": row["make_override"],
            "model_override": row["model_override"],
            "chip_override": row["chip_override"],
            "cpu_override": row["cpu_override"],
            "gpu_override": row["gpu_override"],
            "ram_gb_override": row["ram_gb_override"],
            "storage_gb_override": row["storage_gb_override"],
        },
        "cooling_config": {
            "max_context_tokens": int(row["max_context_tokens"]),
            "max_concurrent_arena": int(row["max_concurrent_arena"]),
            "cache_cap_mb": int(row["cache_cap_mb"]),
            "ui_layout": row["ui_layout"],
            "power_mode": row["power_mode"],
            "auto_apply_toggles": bool(row["auto_apply_toggles"]),
            "recommended_toggles": rec["toggles"],
            "preferred_ai_tier": rec["preferred_ai_tier"],
            "thermal_headroom_note": rec["thermal_headroom_note"],
        },
        "detected_client": detected_client,
        "updated_at": row["updated_at"],
    }


def save_active_device_profile(db: CinterDB, payload: dict[str, Any]) -> dict[str, Any]:
    ensure_devices_seeded(db)
    current = _read_active_config_row(db)
    if current is None:
        autodetect_device(db, client_hints={}, persist=True)
        current = _read_active_config_row(db)
    assert current is not None

    mode = str(payload.get("selection_mode", current["selection_mode"])).strip().lower()
    if mode not in ("auto", "manual"):
        raise ValueError("'selection_mode' must be 'auto' or 'manual'.")

    if mode == "auto" and payload.get("reset_to_autodetect"):
        autodetect_device(db, client_hints=payload.get("client_hints") or {}, persist=True)
        return get_active_device_profile(db)

    device_id = str(payload.get("device_id") or current["device_id"]).strip().lower()
    dev = get_device_by_id(db, device_id)
    if not dev:
        raise ValueError(f"Unknown device_id '{device_id}'.")

    os_rows = {o["id"] for o in query_operating_systems(db)}
    os_id = str(payload.get("os_id") or dev["os_id"]).strip().lower()
    if os_id not in os_rows:
        raise ValueError(f"Unknown os_id '{os_id}'. Choose from: {', '.join(sorted(os_rows))}.")

    def _opt_int(val: Any, min_v: int, max_v: int) -> int | None:
        if val is None or val == "":
            return None
        iv = int(val)
        return max(min_v, min(iv, max_v))

    rec = dev["recommended_profile"]
    ui_layout = str(payload.get("ui_layout") or current["ui_layout"] or "auto").strip().lower()
    if ui_layout not in ("auto", "mobile", "tablet", "desktop"):
        raise ValueError("'ui_layout' must be auto, mobile, tablet, or desktop.")

    power_mode = str(payload.get("power_mode") or rec.get("power_mode", "balanced")).strip().lower()
    if power_mode not in ("battery_saver", "balanced", "performance"):
        raise ValueError("'power_mode' must be battery_saver, balanced, or performance.")

    # When switching devices without explicit cooling overrides, adopt the new device's tuned defaults
    device_changed = device_id != current["device_id"]
    max_ctx = int(
        payload.get("max_context_tokens")
        or (rec["max_context_tokens"] if device_changed else current["max_context_tokens"])
    )
    max_arena = int(
        payload.get("max_concurrent_arena")
        or (rec["max_concurrent_arena"] if device_changed else current["max_concurrent_arena"])
    )
    cache_mb = int(
        payload.get("cache_cap_mb")
        or (rec["cache_cap_mb"] if device_changed else current["cache_cap_mb"])
    )

    try:
        detected_client = json.loads(current.get("detected_client_json") or "{}")
    except json.JSONDecodeError:
        detected_client = {}

    _upsert_active_config(
        db,
        selection_mode=mode,
        device_id=dev["id"],
        os_id=os_id,
        make_override=str(payload.get("make_override", "" if device_changed else current["make_override"])).strip(),
        model_override=str(payload.get("model_override", "" if device_changed else current["model_override"])).strip(),
        chip_override=str(payload.get("chip_override", "" if device_changed else current["chip_override"])).strip(),
        cpu_override=str(payload.get("cpu_override", "" if device_changed else current["cpu_override"])).strip(),
        gpu_override=str(payload.get("gpu_override", "" if device_changed else current["gpu_override"])).strip(),
        ram_gb_override=_opt_int(
            payload.get("ram_gb_override", None if device_changed else current["ram_gb_override"]),
            2,
            2048,
        ),
        storage_gb_override=_opt_int(
            payload.get("storage_gb_override", None if device_changed else current["storage_gb_override"]),
            32,
            65536,
        ),
        max_context_tokens=max(2048, min(max_ctx, 1_000_000)),
        max_concurrent_arena=max(1, min(max_arena, 8)),
        cache_cap_mb=max(32, min(cache_mb, 16384)),
        ui_layout=ui_layout,
        power_mode=power_mode,
        auto_apply_toggles=bool(payload.get("auto_apply_toggles", current["auto_apply_toggles"])),
        detected_client=detected_client,
    )
    return get_active_device_profile(db)
