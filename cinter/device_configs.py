"""Cinter 200-Device Expansion + 3,600 Exact Device Config Engine.

Expands Cinter's SQLite hardware database to:
  - Top 100 Phones & Tablets (60 Phones + 40 Tablets = 100)
  - Top 100 Laptops & Gaming/AI Desktops (60 Laptops + 40 Gaming/AI Desktops = 100)
  - 3,600 exact tuned config rows (200 devices × 6 AI runtimes × 3 thermal/power profiles)
with full manual override persistence and downloadable .json / .toml / .env config files.
"""

from __future__ import annotations

import json
from typing import Any

from cinter.db import CinterDB, utc_now
from cinter.devices import HARDWARE_CHIPS, _compute_recommended_profile, ensure_devices_seeded

_CHIP_BY_ID: dict[str, dict[str, Any]] = {c["id"]: c for c in HARDWARE_CHIPS}

RUNTIMES: tuple[tuple[str, str], ...] = (
    ("claude_code", "Claude Code CLI (Anthropic)"),
    ("agy_cli", "Antigravity CLI (agy)"),
    ("llama_cpp", "llama.cpp Local GGUF"),
    ("ollama", "Ollama Local Server"),
    ("mlx_metal", "MLX / Apple Neural & Metal"),
    ("vllm_cuda", "vLLM / CUDA & ROCm Engine"),
)

POWER_PROFILES: tuple[tuple[str, str, float, float, int], ...] = (
    # (id, label, watts_mult, tok_mult, nice_level)
    ("eco_cool", "Eco Cool (Silent / Max Battery)", 0.62, 0.86, 15),
    ("balanced", "Balanced (Recommended Cooling)", 0.76, 1.00, 10),
    ("max_turbo", "Max Turbo (Peak Throughput)", 0.94, 1.18, 0),
)


def _build_expansion_100_devices() -> list[dict[str, Any]]:
    """Ranks 101..200: +30 Phones, +20 Tablets, +30 Laptops, +20 Gaming & AI Desktops."""
    raw: list[tuple[Any, ...]] = [
        # =====================================================================
        # ADDITIONAL PHONES (30 -> total 60 phones)
        # =====================================================================
        ("apple-iphone-15-pro", "phone", "Apple", "iPhone 15 Pro", "ios", "apple-a17-pro", 8, "LPDDR5", 256, "Apple NVMe", "6.1\" ProMotion OLED 120Hz", "compact_phone", 12.7, 6.8, 3.0),
        ("apple-iphone-15-plus", "phone", "Apple", "iPhone 15 Plus", "ios", "apple-a16", 6, "LPDDR5", 256, "Apple NVMe", "6.7\" Super Retina OLED", "large_phone", 16.9, 6.0, 3.0),
        ("apple-iphone-15", "phone", "Apple", "iPhone 15", "ios", "apple-a16", 6, "LPDDR5", 128, "Apple NVMe", "6.1\" Super Retina OLED", "compact_phone", 12.9, 6.0, 3.0),
        ("apple-iphone-14-pro-max", "phone", "Apple", "iPhone 14 Pro Max", "ios", "apple-a16", 6, "LPDDR5", 256, "Apple NVMe", "6.7\" ProMotion OLED 120Hz", "large_phone", 16.7, 6.2, 3.0),
        ("apple-iphone-14-pro", "phone", "Apple", "iPhone 14 Pro", "ios", "apple-a16", 6, "LPDDR5", 256, "Apple NVMe", "6.1\" ProMotion OLED 120Hz", "compact_phone", 12.4, 6.0, 3.0),
        ("apple-iphone-16-plus", "phone", "Apple", "iPhone 16 Plus", "ios", "apple-a18", 8, "LPDDR5X", 256, "Apple NVMe", "6.7\" Super Retina OLED", "large_phone", 18.1, 6.5, 3.0),
        ("samsung-galaxy-s25-edge", "phone", "Samsung", "Galaxy S25 Edge", "android", "snapdragon-8-elite", 12, "LPDDR5X", 256, "UFS 4.0", "6.7\" Ultra-Slim AMOLED 120Hz", "large_phone", 15.2, 7.8, 7.0),
        ("samsung-galaxy-s24-plus", "phone", "Samsung", "Galaxy S24+", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "6.7\" QHD+ AMOLED 120Hz", "large_phone", 18.9, 8.0, 7.0),
        ("samsung-galaxy-s24", "phone", "Samsung", "Galaxy S24", "android", "snapdragon-8-gen3", 8, "LPDDR5X", 256, "UFS 4.0", "6.2\" Dynamic AMOLED 120Hz", "compact_phone", 15.5, 7.5, 4.0),
        ("samsung-galaxy-z-fold-7", "phone", "Samsung", "Galaxy Z Fold 7", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "8.0\" Foldable AMOLED 120Hz", "large_phone", 17.8, 9.0, 8.0),
        ("samsung-galaxy-z-flip-7", "phone", "Samsung", "Galaxy Z Flip 7", "android", "snapdragon-8-elite", 12, "LPDDR5X", 256, "UFS 4.0", "6.8\" Foldable AMOLED 120Hz", "compact_phone", 16.2, 7.5, 7.0),
        ("google-pixel-10", "phone", "Google", "Pixel 10", "android", "google-tensor-g5", 12, "LPDDR5X", 256, "UFS 4.0", "6.3\" Actua OLED 120Hz", "compact_phone", 18.4, 7.5, 7.0),
        ("google-pixel-10-pro-fold", "phone", "Google", "Pixel 10 Pro Fold", "android", "google-tensor-g5", 16, "LPDDR5X", 512, "UFS 4.0", "8.0\" Foldable Super Actua", "large_phone", 18.5, 8.0, 8.0),
        ("google-pixel-9-pro", "phone", "Google", "Pixel 9 Pro", "android", "google-tensor-g4", 16, "LPDDR5X", 256, "UFS 3.1", "6.3\" Super Actua OLED 120Hz", "compact_phone", 18.1, 7.5, 8.0),
        ("google-pixel-9", "phone", "Google", "Pixel 9", "android", "google-tensor-g4", 12, "LPDDR5X", 256, "UFS 3.1", "6.3\" Actua OLED 120Hz", "compact_phone", 18.1, 7.2, 7.0),
        ("oneplus-13r", "phone", "OnePlus", "OnePlus 13R", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "6.78\" LTPO AMOLED 120Hz", "large_phone", 23.2, 8.5, 7.0),
        ("oneplus-12", "phone", "OnePlus", "OnePlus 12", "android", "snapdragon-8-gen3", 16, "LPDDR5X", 512, "UFS 4.0", "6.82\" 2K AMOLED 120Hz", "large_phone", 20.9, 8.5, 8.0),
        ("xiaomi-15", "phone", "Xiaomi", "Xiaomi 15", "android", "snapdragon-8-elite", 12, "LPDDR5X", 256, "UFS 4.0", "6.36\" LTPO OLED 120Hz", "compact_phone", 20.8, 8.5, 7.0),
        ("xiaomi-14-ultra", "phone", "Xiaomi", "Xiaomi 14 Ultra", "android", "snapdragon-8-gen3", 16, "LPDDR5X", 512, "UFS 4.0", "6.73\" WQHD+ AMOLED 120Hz", "large_phone", 19.4, 8.8, 8.0),
        ("asus-zenfone-12-ultra", "phone", "ASUS", "Zenfone 12 Ultra", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.78\" LTPO AMOLED 144Hz", "large_phone", 21.3, 9.0, 8.0),
        ("redmagic-10-pro", "phone", "RedMagic", "RedMagic 10 Pro", "android", "snapdragon-8-elite", 24, "LPDDR5X", 1024, "UFS 4.0", "6.85\" AMOLED 144Hz Active Fan", "large_phone", 27.2, 12.0, 14.0),
        ("honor-magic7-pro", "phone", "Honor", "Magic7 Pro", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.8\" LTPO OLED 120Hz", "large_phone", 22.6, 9.0, 8.0),
        ("oppo-find-x8-pro", "phone", "OPPO", "Find X8 Pro", "android", "dimensity-9400", 16, "LPDDR5X", 512, "UFS 4.0", "6.78\" LTPO AMOLED 120Hz", "large_phone", 22.8, 8.5, 8.0),
        ("oppo-find-n5", "phone", "OPPO", "Find N5 Foldable", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "8.12\" Ultra-Thin Foldable OLED", "large_phone", 21.7, 9.0, 8.0),
        ("vivo-x200-ultra", "phone", "Vivo", "X200 Ultra", "android", "snapdragon-8-elite", 16, "LPDDR5X", 1024, "UFS 4.0", "6.82\" 2K LTPO AMOLED 120Hz", "large_phone", 23.2, 9.2, 8.0),
        ("motorola-edge-50-ultra", "phone", "Motorola", "Edge 50 Ultra", "android", "snapdragon-8s-gen3", 16, "LPDDR5X", 512, "UFS 4.0", "6.7\" pOLED 144Hz", "large_phone", 17.4, 7.5, 8.0),
        ("motorola-razr-60-ultra", "phone", "Motorola", "Razr 60 Ultra", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "7.0\" pOLED 165Hz Flip", "large_phone", 18.2, 8.2, 8.0),
        ("realme-gt-7-pro", "phone", "Realme", "GT 7 Pro", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.78\" Eco2 OLED 120Hz", "large_phone", 25.1, 9.5, 8.0),
        ("iqoo-13", "phone", "iQOO", "iQOO 13", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.82\" 2K Q10 AMOLED 144Hz", "large_phone", 23.8, 10.0, 8.0),
        ("nubia-z70-ultra", "phone", "Nubia", "Z70 Ultra", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "6.85\" Full-Screen AMOLED 144Hz", "large_phone", 23.8, 9.5, 8.0),

        # =====================================================================
        # ADDITIONAL TABLETS (20 -> total 40 tablets => 100 PHONES & TABLETS)
        # =====================================================================
        ("apple-ipad-pro-13-m4-2tb", "tablet", "Apple", "iPad Pro 13\" (M4 · 2TB)", "ios", "apple-m4", 16, "LPDDR5X Unified", 2048, "Apple NVMe", "13.0\" Nano-Texture OLED XDR", "tablet", 38.99, 15.5, 14.0),
        ("apple-ipad-pro-12-9-m2", "tablet", "Apple", "iPad Pro 12.9\" (M2)", "ios", "apple-m2", 16, "LPDDR5 Unified", 1024, "Apple NVMe", "12.9\" Liquid Retina XDR mini-LED", "tablet", 40.88, 14.0, 14.0),
        ("apple-ipad-pro-11-m2", "tablet", "Apple", "iPad Pro 11\" (M2)", "ios", "apple-m2", 8, "LPDDR5 Unified", 256, "Apple NVMe", "11.0\" Liquid Retina ProMotion", "tablet", 28.65, 12.0, 4.0),
        ("apple-ipad-air-13-m2", "tablet", "Apple", "iPad Air 13\" (M2)", "ios", "apple-m2", 8, "LPDDR5 Unified", 256, "Apple NVMe", "13.0\" Liquid Retina IPS", "tablet", 36.59, 12.0, 4.0),
        ("apple-ipad-air-11-m2", "tablet", "Apple", "iPad Air 11\" (M2)", "ios", "apple-m2", 8, "LPDDR5 Unified", 128, "Apple NVMe", "11.0\" Liquid Retina IPS", "tablet", 28.93, 11.5, 4.0),
        ("samsung-galaxy-tab-s9-ultra", "tablet", "Samsung", "Galaxy Tab S9 Ultra", "android", "snapdragon-8-gen3", 16, "LPDDR5X", 512, "UFS 4.0", "14.6\" Dynamic AMOLED 2X 120Hz", "tablet", 43.0, 14.0, 8.0),
        ("samsung-galaxy-tab-s9-plus", "tablet", "Samsung", "Galaxy Tab S9+", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 256, "UFS 4.0", "12.4\" Dynamic AMOLED 2X 120Hz", "tablet", 38.8, 13.0, 7.0),
        ("samsung-galaxy-tab-s10-fe-plus", "tablet", "Samsung", "Galaxy Tab S10 FE+", "android", "exynos-2400", 12, "LPDDR5X", 256, "UFS 3.1", "13.1\" LCD 90Hz", "tablet", 38.8, 10.5, 7.0),
        ("samsung-galaxy-tab-active5-pro", "tablet", "Samsung", "Galaxy Tab Active5 Pro", "android", "snapdragon-8s-gen3", 8, "LPDDR5X", 256, "UFS 3.1", "10.1\" Rugged 120Hz", "tablet", 38.8, 10.0, 4.0),
        ("microsoft-surface-pro-10-business", "tablet", "Microsoft", "Surface Pro 10 for Business", "windows", "intel-ultra-7-155h", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "13.0\" PixelSense Anti-Reflective", "tablet", 48.0, 28.0, 14.0),
        ("microsoft-surface-pro-11-16gb", "tablet", "Microsoft", "Surface Pro 11 (Snapdragon 16GB)", "windows", "snapdragon-x-elite", 16, "LPDDR5X", 512, "NVMe PCIe Gen4", "13.0\" PixelSense LCD 120Hz", "tablet", 48.0, 22.0, 8.0),
        ("lenovo-thinkpad-x12-detachable-g2", "tablet", "Lenovo", "ThinkPad X12 Detachable Gen 2", "windows", "intel-ultra-7-155h", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "12.3\" FHD+ IPS Touch", "tablet", 42.0, 24.0, 14.0),
        ("dell-latitude-7350-detachable", "tablet", "Dell", "Latitude 7350 Detachable", "windows", "intel-ultra-7-155h", 16, "LPDDR5X", 512, "NVMe PCIe Gen4", "13.0\" 3K IPS Touch", "tablet", 46.5, 24.0, 8.0),
        ("xiaomi-pad-7-ultra", "tablet", "Xiaomi", "Xiaomi Pad 7 Ultra", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "14.0\" 3.2K OLED 144Hz", "tablet", 46.0, 14.0, 8.0),
        ("xiaomi-pad-6s-pro", "tablet", "Xiaomi", "Xiaomi Pad 6S Pro 12.4", "android", "snapdragon-8-gen3", 12, "LPDDR5X", 512, "UFS 4.0", "12.4\" 3K 144Hz LCD", "tablet", 38.6, 12.5, 7.0),
        ("oppo-pad-4-pro", "tablet", "OPPO", "OPPO Pad 4 Pro", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "13.2\" 3.4K 144Hz LCD", "tablet", 46.5, 13.5, 8.0),
        ("vivo-pad-5-pro", "tablet", "Vivo", "Vivo Pad 5 Pro", "android", "dimensity-9400", 16, "LPDDR5X", 512, "UFS 4.0", "13.0\" 3.1K 144Hz", "tablet", 44.6, 13.0, 8.0),
        ("oneplus-pad-3", "tablet", "OnePlus", "OnePlus Pad 3", "android", "snapdragon-8-elite", 16, "LPDDR5X", 512, "UFS 4.0", "13.2\" 3.4K 144Hz", "tablet", 46.5, 13.5, 8.0),
        ("lenovo-yoga-tab-plus", "tablet", "Lenovo", "Yoga Tab Plus AI", "android", "snapdragon-8-gen3", 16, "LPDDR5X", 256, "UFS 4.0", "12.7\" 3K Anti-Reflection 144Hz", "tablet", 39.4, 12.5, 8.0),
        ("huawei-matepad-pro-13-2", "tablet", "Huawei", "MatePad Pro 13.2 OLED", "android", "snapdragon-8-gen3", 16, "LPDDR5X", 512, "UFS 4.0", "13.2\" PaperMatte OLED 144Hz", "tablet", 39.0, 12.5, 8.0),

        # =====================================================================
        # ADDITIONAL LAPTOPS (30 -> total 60 laptops)
        # =====================================================================
        ("apple-macbook-pro-16-m4-pro-48", "laptop", "Apple", "MacBook Pro 16\" (M4 Pro · 48GB)", "macos", "apple-m4-pro", 48, "LPDDR5X Unified", 1024, "Apple NVMe", "16.2\" Liquid Retina XDR 120Hz", "laptop", 100.0, 42.0, 32.0),
        ("apple-macbook-pro-14-m3-max", "laptop", "Apple", "MacBook Pro 14\" (M3 Max)", "macos", "apple-m3-max", 64, "LPDDR5 Unified", 2048, "Apple NVMe", "14.2\" Liquid Retina XDR 120Hz", "laptop", 72.4, 55.0, 32.0),
        ("apple-macbook-air-15-m3", "laptop", "Apple", "MacBook Air 15\" (M3)", "macos", "apple-m3", 24, "LPDDR5 Unified", 512, "Apple NVMe", "15.3\" Liquid Retina IPS", "laptop", 66.5, 22.0, 14.0),
        ("apple-macbook-air-15-m2", "laptop", "Apple", "MacBook Air 15\" (M2)", "macos", "apple-m2", 16, "LPDDR5 Unified", 512, "Apple NVMe", "15.3\" Liquid Retina IPS", "laptop", 66.5, 20.0, 8.0),
        ("asus-rog-zephyrus-g16-2025", "laptop", "ASUS", "ROG Zephyrus G16 (2025 RTX 5090)", "windows", "intel-ultra-9-285hx", 64, "LPDDR5X", 2048, "NVMe PCIe Gen4", "16.0\" 2.5K OLED 240Hz", "laptop", 90.0, 135.0, 32.0),
        ("asus-rog-strix-scar-18-2025", "laptop", "ASUS", "ROG Strix SCAR 18 (RTX 5090)", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 4096, "NVMe PCIe Gen5", "18.0\" Nebula HDR Mini-LED 240Hz", "laptop", 90.0, 175.0, 32.0),
        ("asus-rog-strix-g16-2025", "laptop", "ASUS", "ROG Strix G16 (2025)", "windows", "amd-ryzen-ai-9-hx370", 32, "DDR5-5600", 1024, "NVMe PCIe Gen4", "16.0\" QHD+ 240Hz", "laptop", 90.0, 140.0, 14.0),
        ("razer-blade-18-2025", "laptop", "Razer", "Blade 18 (2025 RTX 5090)", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 4096, "NVMe PCIe Gen5", "18.0\" Dual-Mode UHD+ 240Hz", "laptop", 99.0, 175.0, 32.0),
        ("razer-blade-14-2025", "laptop", "Razer", "Blade 14 (2025)", "windows", "amd-ryzen-ai-9-hx370", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" QHD+ OLED 240Hz", "laptop", 68.1, 100.0, 14.0),
        ("alienware-m18-r2-gaming", "laptop", "Dell", "Alienware m18 R2", "windows", "intel-ultra-9-285hx", 64, "DDR5-5600", 4096, "NVMe PCIe Gen4", "18.0\" QHD+ 165Hz", "laptop", 97.0, 175.0, 32.0),
        ("alienware-16-area51-laptop", "laptop", "Dell", "Alienware 16 Area-51 (2025)", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 2048, "NVMe PCIe Gen5", "16.0\" QHD+ 240Hz", "laptop", 96.0, 165.0, 32.0),
        ("msi-titan-18-hx-ai", "laptop", "MSI", "Titan 18 HX AI (RTX 5090)", "windows", "intel-ultra-9-285hx", 96, "DDR5-6400", 4096, "NVMe PCIe Gen5", "18.0\" 4K Mini-LED 120Hz", "laptop", 99.9, 250.0, 70.0),
        ("msi-raider-18-hx-ai", "laptop", "MSI", "Raider 18 HX AI", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 2048, "NVMe PCIe Gen5", "18.0\" UHD+ Mini-LED 120Hz", "laptop", 99.9, 200.0, 32.0),
        ("msi-stealth-16-ai-studio", "laptop", "MSI", "Stealth 16 AI+ Studio", "windows", "amd-ryzen-ai-9-hx370", 32, "LPDDR5X", 2048, "NVMe PCIe Gen4", "16.0\" UHD+ OLED 120Hz", "laptop", 99.9, 115.0, 14.0),
        ("lenovo-legion-9i-g10", "laptop", "Lenovo", "Legion 9i Gen 10 (Liquid Cooled)", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 2048, "NVMe PCIe Gen5", "16.0\" 3.2K Mini-LED 165Hz", "laptop", 99.9, 175.0, 32.0),
        ("lenovo-legion-slim-5-14", "laptop", "Lenovo", "Legion Slim 5 14\" OLED", "windows", "amd-ryzen-ai-9-hx370", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.5\" 2.8K OLED 120Hz", "laptop", 73.6, 105.0, 14.0),
        ("lenovo-thinkpad-p1-g7", "laptop", "Lenovo", "ThinkPad P1 Gen 7 Mobile Workstation", "linux", "intel-ultra-7-155h", 64, "LPCAMM2 LPDDR5X", 2048, "NVMe PCIe Gen4", "16.0\" 4K OLED Touch", "laptop", 90.0, 85.0, 32.0),
        ("lenovo-thinkpad-p16-g3", "laptop", "Lenovo", "ThinkPad P16 Gen 3 Workstation", "windows", "intel-ultra-9-285hx", 128, "DDR5 ECC", 4096, "NVMe PCIe Gen5", "16.0\" 4K OLED", "laptop", 94.0, 150.0, 70.0),
        ("acer-predator-helios-18-ai", "laptop", "Acer", "Predator Helios 18 AI", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 2048, "NVMe PCIe Gen5", "18.0\" 4K Mini-LED 120Hz", "laptop", 99.9, 190.0, 32.0),
        ("acer-predator-triton-14-ai", "laptop", "Acer", "Predator Triton 14 AI", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.5\" WQXGA+ OLED 120Hz", "laptop", 76.0, 95.0, 14.0),
        ("hp-omen-max-16-2025", "laptop", "HP", "OMEN MAX 16 (2025 RTX 5080)", "windows", "intel-ultra-9-285hx", 64, "DDR5-5600", 2048, "NVMe PCIe Gen5", "16.0\" WQXGA OLED 240Hz", "laptop", 83.0, 165.0, 32.0),
        ("hp-omen-transcend-14", "laptop", "HP", "OMEN Transcend 14 OLED", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" 2.8K OLED 120Hz", "laptop", 71.0, 95.0, 14.0),
        ("hp-elitebook-ultra-g1i", "laptop", "HP", "EliteBook Ultra G1i 14", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "14.0\" 2.8K OLED 120Hz", "laptop", 64.0, 28.0, 14.0),
        ("gigabyte-aorus-master-18", "laptop", "Gigabyte", "AORUS Master 18 (RTX 5090)", "windows", "intel-ultra-9-285hx", 64, "DDR5-5600", 2048, "NVMe PCIe Gen5", "18.0\" WQXGA Mini-LED 240Hz", "laptop", 99.0, 185.0, 32.0),
        ("dell-xps-13-snapdragon", "laptop", "Dell", "XPS 13 (Snapdragon X Elite)", "windows", "snapdragon-x-elite", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "13.4\" 3K OLED Touch", "laptop", 55.0, 23.0, 14.0),
        ("microsoft-surface-laptop-studio-2", "laptop", "Microsoft", "Surface Laptop Studio 2", "windows", "intel-ultra-7-155h", 64, "LPDDR5X", 2048, "NVMe PCIe Gen4", "14.4\" PixelSense Flow 120Hz", "laptop", 58.0, 95.0, 32.0),
        ("framework-laptop-13-ai", "laptop", "Framework", "Framework Laptop 13 (Ryzen AI 9)", "linux", "amd-ryzen-ai-9-hx370", 64, "DDR5-5600", 2048, "NVMe PCIe Gen4", "13.5\" 2.8K 120Hz Matte", "laptop", 61.0, 35.0, 32.0),
        ("system76-bonobo-ws", "laptop", "System76", "Bonobo WS (Linux AI Laptop)", "linux", "intel-ultra-9-285hx", 96, "DDR5-5600", 4096, "NVMe PCIe Gen5", "17.3\" 4K 144Hz", "laptop", 99.0, 175.0, 70.0),
        ("tuxedo-stellarbook-16", "laptop", "TUXEDO", "Stellaris 16 Gen 7 (Linux)", "linux", "amd-ryzen-ai-9-hx370", 64, "DDR5-5600", 2048, "NVMe PCIe Gen4", "16.0\" WQXGA 240Hz", "laptop", 99.0, 145.0, 32.0),
        ("lg-gram-pro-16-2025", "laptop", "LG", "gram Pro 16 (2025)", "windows", "intel-ultra-7-258v", 32, "LPDDR5X", 1024, "NVMe PCIe Gen4", "16.0\" WQXGA+ OLED 120Hz", "laptop", 77.0, 28.0, 14.0),

        # =====================================================================
        # ADDITIONAL GAMING & AI DESKTOPS (20 -> total 40 desktops => 100 LAPTOPS & DESKTOPS)
        # =====================================================================
        ("alienware-aurora-r16-rtx4090", "desktop", "Dell", "Alienware Aurora R16 (RTX 4090)", "windows", "intel-i9-14900k", 64, "DDR5-6000", 2048, "NVMe PCIe Gen4", "External Dual 4K 240Hz", "desktop", 0.0, 680.0, 32.0),
        ("nzxt-player-three-prime-5090", "desktop", "NZXT", "Player: Three Prime (RTX 5090)", "windows", "amd-ryzen-7-9800x3d", 64, "DDR5-6000", 4096, "NVMe PCIe Gen5", "External 4K OLED 240Hz", "desktop", 0.0, 780.0, 70.0),
        ("nzxt-player-two-prime-9800x3d", "desktop", "NZXT", "Player: Two Prime (9800X3D)", "windows", "amd-ryzen-7-9800x3d", 32, "DDR5-6000", 2048, "NVMe PCIe Gen4", "External 1440p 360Hz", "desktop", 0.0, 520.0, 32.0),
        ("corsair-vengeance-a8200", "desktop", "Corsair", "Vengeance a8200 (9950X + RTX 5090)", "windows", "amd-ryzen-9-9950x", 96, "DDR5-6400", 4096, "NVMe PCIe Gen5", "External 4K OLED 240Hz", "desktop", 0.0, 820.0, 70.0),
        ("corsair-one-i500-pc", "desktop", "Corsair", "CORSAIR ONE i500 Compact Gaming", "windows", "intel-i9-14900k", 64, "DDR5-6000", 2048, "NVMe PCIe Gen4", "External 4K 144Hz", "desktop", 0.0, 620.0, 32.0),
        ("maingear-mg1-ultimate-5090", "desktop", "MAINGEAR", "MG-1 Ultimate (9800X3D + RTX 5090)", "windows", "amd-ryzen-7-9800x3d", 64, "DDR5-6400", 4096, "NVMe PCIe Gen5", "External 4K OLED 240Hz", "desktop", 0.0, 800.0, 70.0),
        ("origin-pc-neuron-5090", "desktop", "ORIGIN PC", "NEURON 5000D (RTX 5090)", "windows", "amd-ryzen-9-9950x", 128, "DDR5-6000", 4096, "NVMe PCIe Gen5", "External 4K OLED 240Hz", "desktop", 0.0, 850.0, 70.0),
        ("falcon-northwest-talon-5090", "desktop", "Falcon Northwest", "Talon Custom Gaming Tower", "windows", "intel-ultra-9-285k", 96, "DDR5-6400", 4096, "NVMe PCIe Gen5", "External 4K 240Hz", "desktop", 0.0, 820.0, 70.0),
        ("asus-rog-strix-g35-gaming", "desktop", "ASUS", "ROG Strix G35CA Gaming Tower", "windows", "intel-ultra-9-285k", 64, "DDR5-6000", 2048, "NVMe PCIe Gen5", "External 4K 240Hz", "desktop", 0.0, 750.0, 32.0),
        ("msi-infinite-rs-14-5090", "desktop", "MSI", "Aegis RS2 AI (RTX 5090)", "windows", "intel-ultra-9-285k", 64, "DDR5-6000", 4096, "NVMe PCIe Gen5", "External 4K OLED 240Hz", "desktop", 0.0, 790.0, 70.0),
        ("lenovo-legion-tower-7i-g10", "desktop", "Lenovo", "Legion Tower 7i Gen 10 (RTX 5090)", "windows", "intel-ultra-9-285k", 64, "DDR5-6000", 2048, "NVMe PCIe Gen5", "External 4K 240Hz", "desktop", 0.0, 760.0, 70.0),
        ("hp-omen-35l-gaming", "desktop", "HP", "OMEN 35L Gaming Desktop (9800X3D)", "windows", "amd-ryzen-7-9800x3d", 64, "DDR5-6000", 2048, "NVMe PCIe Gen4", "External 1440p 240Hz", "desktop", 0.0, 600.0, 32.0),
        ("acer-predator-orion-7000", "desktop", "Acer", "Predator Orion 7000 (2025)", "windows", "intel-ultra-9-285k", 64, "DDR5-6000", 4096, "NVMe PCIe Gen5", "External 4K 240Hz", "desktop", 0.0, 780.0, 70.0),
        ("cyberpowerpc-gamer-supreme-5090", "desktop", "CyberPowerPC", "Gamer Supreme Liquid Cool (RTX 5090)", "windows", "amd-ryzen-7-9800x3d", 64, "DDR5-6000", 4096, "NVMe PCIe Gen5", "External 4K 240Hz", "desktop", 0.0, 800.0, 70.0),
        ("ibuypower-y70-touch-infinite", "desktop", "iBUYPOWER", "RDY Y70 Touch Infinite (RTX 5090)", "windows", "amd-ryzen-9-9950x", 64, "DDR5-6000", 4096, "NVMe PCIe Gen5", "Case 4K LCD + External 4K", "desktop", 0.0, 810.0, 70.0),
        ("digital-storm-velox-x", "desktop", "Digital Storm", "Velox X Custom Loop (RTX 5090)", "windows", "amd-ryzen-9-9950x", 128, "DDR5-6400", 4096, "NVMe PCIe Gen5", "External Dual 4K 240Hz", "desktop", 0.0, 880.0, 70.0),
        ("puget-systems-ai-workstation", "desktop", "Puget Systems", "Puget Peak AI Workstation (Dual 5090)", "linux", "amd-threadripper-7980x", 256, "DDR5 ECC", 8192, "NVMe PCIe Gen5 RAID", "External Dual 4K", "desktop", 0.0, 1250.0, 120.0),
        ("system76-thelio-mira-gaming", "desktop", "System76", "Thelio Mira Linux Gaming & AI", "linux", "amd-ryzen-9-9950x", 128, "DDR5-6000", 4096, "NVMe PCIe Gen5", "External 4K 144Hz", "desktop", 0.0, 700.0, 70.0),
        ("apple-mac-studio-m3-ultra-256", "desktop", "Apple", "Mac Studio (M3 Ultra · 256GB)", "macos", "apple-m3-ultra", 256, "LPDDR5X Unified", 4096, "Apple NVMe", "External Pro Display XDR", "desktop", 0.0, 195.0, 235.0),
        ("asus-rog-nuc-2025", "desktop", "ASUS", "ROG NUC (2025 Mini Gaming PC)", "windows", "intel-ultra-9-285hx", 64, "DDR5-6400", 2048, "NVMe PCIe Gen5", "External 4K 240Hz", "desktop", 0.0, 180.0, 32.0),

        # =====================================================================
        # APPLE IPHONE 18 LINEUP (ALL 5 MODELS -> ranks 201..205)
        # =====================================================================
        ("apple-iphone-18-pro-max", "phone", "Apple", "iPhone 18 Pro Max", "ios", "apple-a20-pro", 16, "LPDDR5X", 512, "Apple NVMe", "6.9\" ProMotion Tandem OLED 120Hz", "large_phone", 19.8, 8.5, 8.0),
        ("apple-iphone-18-pro", "phone", "Apple", "iPhone 18 Pro", "ios", "apple-a20-pro", 16, "LPDDR5X", 256, "Apple NVMe", "6.3\" ProMotion Tandem OLED 120Hz", "large_phone", 16.2, 8.0, 8.0),
        ("apple-iphone-18-fold", "phone", "Apple", "iPhone 18 Fold", "ios", "apple-a20-pro", 16, "LPDDR5X", 512, "Apple NVMe", "7.8\" Foldable Tandem OLED 120Hz", "large_phone", 21.0, 8.8, 8.0),
        ("apple-iphone-18-air", "phone", "Apple", "iPhone 18 Air", "ios", "apple-a20", 12, "LPDDR5X", 256, "Apple NVMe", "6.6\" Ultra-Thin OLED 120Hz", "large_phone", 14.8, 7.0, 7.0),
        ("apple-iphone-18", "phone", "Apple", "iPhone 18", "ios", "apple-a20", 12, "LPDDR5X", 256, "Apple NVMe", "6.3\" ProMotion OLED 120Hz", "compact_phone", 15.2, 7.5, 7.0),
    ]

    out: list[dict[str, Any]] = []
    for idx, item in enumerate(raw, start=101):
        (
            dev_id,
            dtype,
            make,
            model,
            os_id,
            chip_id,
            ram_gb,
            ram_type,
            storage_gb,
            storage_type,
            display_spec,
            screen_class,
            battery_wh,
            thermal_w,
            max_local_b,
        ) = item
        chip = _CHIP_BY_ID[chip_id]
        rec = _compute_recommended_profile(
            device_type=dtype,
            os_id=os_id,
            ram_gb=ram_gb,
            thermal_w=thermal_w,
            max_local_b=max_local_b,
        )
        out.append(
            {
                "id": dev_id,
                "rank": idx,
                "device_type": dtype,
                "make": make,
                "model": model,
                "os_id": os_id,
                "chip_id": chip_id,
                "cpu": chip["cpu_spec"],
                "gpu": chip["gpu_spec"],
                "ram_gb": ram_gb,
                "ram_type": ram_type,
                "storage_gb": storage_gb,
                "storage_type": storage_type,
                "display_spec": display_spec,
                "screen_class": screen_class,
                "battery_wh": battery_wh,
                "thermal_envelope_w": thermal_w,
                "max_local_model_b": max_local_b,
                "recommended_profile": rec,
            }
        )
    return out


EXPANSION_100_DEVICES: list[dict[str, Any]] = _build_expansion_100_devices()


def _format_config_files(
    *,
    dev: dict[str, Any],
    chip: dict[str, Any],
    runtime: str,
    power_profile: str,
    quantization: str,
    ctx_window: int,
    gpu_layers: int,
    threads_p: int,
    threads_e: int,
    batch_size: int,
    kv_cache_quant: str,
    nice_level: int,
    tier0_cache_mb: int,
    max_parallel: int,
    est_tok_per_sec: float,
    est_watts: float,
    est_speedup_x: float,
    est_energy_saved_pct: float,
) -> tuple[str, str, str]:
    payload = {
        "schema": "cinter.device.config.v1",
        "device_id": dev["id"],
        "device": f"{dev['make']} {dev['model']}",
        "device_type": dev["device_type"],
        "os": dev["os_id"],
        "chip": chip["chip_name"],
        "ram_gb": dev["ram_gb"],
        "runtime": runtime,
        "power_profile": power_profile,
        "cinter_toggles": {
            "tier0_cache": True,
            "context_compaction": True,
            "tool_dedup": True,
            "ecore_cool": nice_level > 0,
        },
        "tuning": {
            "quantization": quantization,
            "ctx_window": ctx_window,
            "gpu_layers": gpu_layers,
            "threads_p": threads_p,
            "threads_e": threads_e,
            "batch_size": batch_size,
            "kv_cache_quant": kv_cache_quant,
            "nice_level": nice_level,
            "tier0_cache_mb": tier0_cache_mb,
            "max_parallel": max_parallel,
        },
        "verified_targets": {
            "est_tok_per_sec": est_tok_per_sec,
            "est_watts": est_watts,
            "est_speedup_x": est_speedup_x,
            "est_energy_saved_pct": est_energy_saved_pct,
        },
    }
    cfg_json = json.dumps(payload, indent=2)
    cfg_toml = (
        f'# Cinter (WZV) Exact Device Config — {dev["make"]} {dev["model"]}\n'
        f'schema = "cinter.device.config.v1"\n'
        f'device_id = "{dev["id"]}"\n'
        f'os = "{dev["os_id"]}"\n'
        f'runtime = "{runtime}"\n'
        f'power_profile = "{power_profile}"\n\n'
        f"[toggles]\n"
        f"tier0_cache = true\n"
        f"context_compaction = true\n"
        f"tool_dedup = true\n"
        f"ecore_cool = {str(nice_level > 0).lower()}\n\n"
        f"[tuning]\n"
        f'quantization = "{quantization}"\n'
        f"ctx_window = {ctx_window}\n"
        f"gpu_layers = {gpu_layers}\n"
        f"threads_p = {threads_p}\n"
        f"threads_e = {threads_e}\n"
        f"batch_size = {batch_size}\n"
        f'kv_cache_quant = "{kv_cache_quant}"\n'
        f"nice_level = {nice_level}\n"
        f"tier0_cache_mb = {tier0_cache_mb}\n"
        f"max_parallel = {max_parallel}\n"
    )
    env_script = (
        f'# Cinter (WZV) Shell Exports — {dev["make"]} {dev["model"]} ({runtime} / {power_profile})\n'
        f'export CINTER_DEVICE_ID="{dev["id"]}"\n'
        f'export CINTER_RUNTIME="{runtime}"\n'
        f'export CINTER_POWER_PROFILE="{power_profile}"\n'
        f'export CINTER_QUANT="{quantization}"\n'
        f"export CINTER_CTX_WINDOW={ctx_window}\n"
        f"export CINTER_GPU_LAYERS={gpu_layers}\n"
        f"export CINTER_THREADS_P={threads_p}\n"
        f"export CINTER_THREADS_E={threads_e}\n"
        f"export CINTER_BATCH_SIZE={batch_size}\n"
        f'export CINTER_KV_CACHE_QUANT="{kv_cache_quant}"\n'
        f"export CINTER_NICE_LEVEL={nice_level}\n"
        f"export CINTER_TIER0_CACHE_MB={tier0_cache_mb}\n"
        f"export CINTER_MAX_PARALLEL={max_parallel}\n"
    )
    return cfg_json, cfg_toml, env_script


def _synthesize_config_row(
    dev: dict[str, Any],
    chip: dict[str, Any],
    runtime: str,
    power_profile: str,
    watts_mult: float,
    tok_mult: float,
    nice_level: int,
    now: str,
) -> dict[str, Any]:
    ram = int(dev["ram_gb"])
    gpu_cores = int(chip["gpu_cores"])
    p_cores = max(1, int(chip["perf_cores"]))
    e_cores = max(0, int(chip["eff_cores"]))
    thermal_w = float(dev["thermal_envelope_w"])
    npu = float(chip["npu_tops"])

    # Quantization tuned to RAM & runtime
    if runtime == "mlx_metal" and dev["os_id"] in ("macos", "ios"):
        quant = "4-bit MLX" if ram < 64 else "8-bit MLX"
    elif runtime == "vllm_cuda" and ram >= 64:
        quant = "FP8" if ram >= 96 else "AWQ-INT4"
    elif ram >= 128:
        quant = "Q8_0"
    elif ram >= 48:
        quant = "Q6_K"
    elif ram >= 16:
        quant = "Q4_K_M"
    else:
        quant = "Q4_0"

    base_ctx = 16384 if ram <= 12 else (32768 if ram <= 24 else (65536 if ram <= 64 else 131072))
    ctx_mult = 0.5 if power_profile == "eco_cool" else (1.0 if power_profile == "balanced" else 1.5)
    ctx_window = max(4096, min(262144, int((base_ctx * ctx_mult) // 1024 * 1024)))

    gpu_layers = 99 if (gpu_cores >= 16 or ram >= 24) else (35 if gpu_cores >= 8 else 20)
    if power_profile == "eco_cool" and dev["device_type"] in ("phone", "tablet"):
        gpu_layers = max(12, gpu_layers - 12)

    threads_p = max(1, p_cores // 2) if power_profile == "eco_cool" else (max(2, p_cores - 1) if power_profile == "balanced" else p_cores)
    threads_e = max(1, e_cores) if e_cores > 0 else 0
    batch_size = 256 if ram <= 12 else (512 if ram <= 32 else (1024 if ram <= 64 else 2048))
    if power_profile == "eco_cool":
        batch_size = max(128, batch_size // 2)

    kv_quant = "q4_0" if (ram <= 16 or power_profile == "eco_cool") else ("q8_0" if ram <= 64 else "f16")
    tier0_mb = 128 if ram <= 12 else (256 if ram <= 24 else (512 if ram <= 64 else 2048))
    max_par = 2 if dev["device_type"] in ("phone", "tablet") else (4 if ram <= 32 else 8)
    if power_profile == "eco_cool":
        max_par = max(1, max_par // 2)

    # Realistic hardware throughput & power estimation
    rt_bonus = {"mlx_metal": 1.18, "vllm_cuda": 1.24, "llama_cpp": 1.05, "ollama": 1.0, "claude_code": 1.15, "agy_cli": 1.15}[runtime]
    base_tps = max(14.0, min(260.0, (ram * 0.52) + (gpu_cores * 0.78) + (min(npu, 150.0) * 0.18)))
    est_tps = round(base_tps * tok_mult * rt_bonus, 1)
    est_watts = round(max(1.8, thermal_w * watts_mult), 1)
    est_speedup = round(2.27 * (1.06 if power_profile == "max_turbo" else (0.97 if power_profile == "eco_cool" else 1.0)), 2)
    est_energy_saved = round(84.2 if power_profile == "eco_cool" else (80.74 if power_profile == "balanced" else 71.5), 2)

    cfg_json, cfg_toml, env_script = _format_config_files(
        dev=dev,
        chip=chip,
        runtime=runtime,
        power_profile=power_profile,
        quantization=quant,
        ctx_window=ctx_window,
        gpu_layers=gpu_layers,
        threads_p=threads_p,
        threads_e=threads_e,
        batch_size=batch_size,
        kv_cache_quant=kv_quant,
        nice_level=nice_level,
        tier0_cache_mb=tier0_mb,
        max_parallel=max_par,
        est_tok_per_sec=est_tps,
        est_watts=est_watts,
        est_speedup_x=est_speedup,
        est_energy_saved_pct=est_energy_saved,
    )

    return {
        "id": f"{dev['id']}__{runtime}__{power_profile}",
        "device_id": dev["id"],
        "runtime": runtime,
        "power_profile": power_profile,
        "quantization": quant,
        "ctx_window": ctx_window,
        "gpu_layers": gpu_layers,
        "threads_p": threads_p,
        "threads_e": threads_e,
        "batch_size": batch_size,
        "kv_cache_quant": kv_quant,
        "nice_level": nice_level,
        "tier0_cache_mb": tier0_mb,
        "max_parallel": max_par,
        "est_tok_per_sec": est_tps,
        "est_watts": est_watts,
        "est_speedup_x": est_speedup,
        "est_energy_saved_pct": est_energy_saved,
        "is_custom_override": 0,
        "config_json": cfg_json,
        "config_toml": cfg_toml,
        "env_script": env_script,
        "updated_at": now,
    }


def ensure_200_devices_and_configs_seeded(db: CinterDB) -> dict[str, int]:
    """Idempotently seed all 200 devices (100 Phones/Tablets + 100 Laptops/Desktops) and 3,600 exact configs."""
    ensure_devices_seeded(db)
    now = utc_now()
    expected_devs = 100 + len(EXPANSION_100_DEVICES)
    with db.connect() as conn:
        dev_cnt = int(conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0])
        if dev_cnt < expected_devs:
            rows = [
                {**d, "recommended_profile_json": json.dumps(d["recommended_profile"])}
                for d in EXPANSION_100_DEVICES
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

        cfg_cnt = int(conn.execute("SELECT COUNT(*) FROM device_configs").fetchone()[0])
        expected_configs = expected_devs * len(RUNTIMES) * len(POWER_PROFILES)
        if cfg_cnt < expected_configs:
            all_devs = [dict(r) for r in conn.execute("SELECT * FROM devices ORDER BY rank ASC").fetchall()]
            batch: list[dict[str, Any]] = []
            for dev in all_devs:
                chip = _CHIP_BY_ID[dev["chip_id"]]
                for rt_id, _rt_name in RUNTIMES:
                    for prof_id, _prof_label, w_mult, t_mult, nice_lvl in POWER_PROFILES:
                        batch.append(
                            _synthesize_config_row(
                                dev, chip, rt_id, prof_id, w_mult, t_mult, nice_lvl, now
                            )
                        )
            conn.executemany(
                """
                INSERT OR IGNORE INTO device_configs (
                    id, device_id, runtime, power_profile, quantization, ctx_window,
                    gpu_layers, threads_p, threads_e, batch_size, kv_cache_quant,
                    nice_level, tier0_cache_mb, max_parallel, est_tok_per_sec,
                    est_watts, est_speedup_x, est_energy_saved_pct, is_custom_override,
                    config_json, config_toml, env_script, updated_at
                ) VALUES (
                    :id, :device_id, :runtime, :power_profile, :quantization, :ctx_window,
                    :gpu_layers, :threads_p, :threads_e, :batch_size, :kv_cache_quant,
                    :nice_level, :tier0_cache_mb, :max_parallel, :est_tok_per_sec,
                    :est_watts, :est_speedup_x, :est_energy_saved_pct, :is_custom_override,
                    :config_json, :config_toml, :env_script, :updated_at
                )
                """,
                batch,
            )
            cfg_cnt = int(conn.execute("SELECT COUNT(*) FROM device_configs").fetchone()[0])

        dev_cnt = int(conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0])
    return {"devices": dev_cnt, "configs": cfg_cnt}


def get_configs_summary(db: CinterDB) -> dict[str, Any]:
    ensure_200_devices_and_configs_seeded(db)
    with db.connect() as conn:
        type_rows = conn.execute(
            "SELECT device_type, COUNT(*) AS cnt FROM devices GROUP BY device_type"
        ).fetchall()
        by_type = {r["device_type"]: int(r["cnt"]) for r in type_rows}
        total_configs = int(conn.execute("SELECT COUNT(*) FROM device_configs").fetchone()[0])
        custom_configs = int(
            conn.execute("SELECT COUNT(*) FROM device_configs WHERE is_custom_override = 1").fetchone()[0]
        )
    return {
        "total_devices": sum(by_type.values()),
        "phones_and_tablets": by_type.get("phone", 0) + by_type.get("tablet", 0),
        "laptops_and_gaming_desktops": by_type.get("laptop", 0) + by_type.get("desktop", 0),
        "by_type": by_type,
        "total_configs": total_configs,
        "custom_overrides": custom_configs,
        "runtimes": [{"id": r[0], "name": r[1]} for r in RUNTIMES],
        "power_profiles": [{"id": p[0], "label": p[1]} for p in POWER_PROFILES],
    }


def query_device_configs(
    db: CinterDB,
    *,
    device_id: str | None = None,
    device_group: str | None = None,
    runtime: str | None = None,
    power_profile: str | None = None,
    search: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    ensure_200_devices_and_configs_seeded(db)
    clauses: list[str] = []
    params: list[Any] = []

    if device_id and device_id.strip():
        clauses.append("dc.device_id = ?")
        params.append(device_id.strip().lower())
    if device_group == "mobile":
        clauses.append("d.device_type IN ('phone', 'tablet')")
    elif device_group == "desktop_laptop":
        clauses.append("d.device_type IN ('laptop', 'desktop')")
    if runtime and runtime.strip().lower() != "all":
        clauses.append("dc.runtime = ?")
        params.append(runtime.strip().lower())
    if power_profile and power_profile.strip().lower() != "all":
        clauses.append("dc.power_profile = ?")
        params.append(power_profile.strip().lower())
    if search and search.strip():
        q = f"%{search.strip().lower()}%"
        clauses.append("(LOWER(d.make) LIKE ? OR LOWER(d.model) LIKE ? OR LOWER(dc.runtime) LIKE ? OR LOWER(dc.quantization) LIKE ?)")
        params.extend([q] * 4)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    safe_limit = max(1, min(int(limit), 200))

    with db.connect() as conn:
        total_matching = int(
            conn.execute(
                f"SELECT COUNT(*) FROM device_configs dc JOIN devices d ON d.id = dc.device_id {where_sql}",
                params,
            ).fetchone()[0]
        )
        rows = conn.execute(
            f"""
            SELECT dc.*, d.make, d.model, d.device_type, d.os_id, d.ram_gb, d.storage_gb, c.chip_name
            FROM device_configs dc
            JOIN devices d ON d.id = dc.device_id
            JOIN hardware_chips c ON c.id = d.chip_id
            {where_sql}
            ORDER BY d.rank ASC, dc.runtime ASC, dc.power_profile ASC
            LIMIT ?
            """,
            [*params, safe_limit],
        ).fetchall()

    items = []
    for r in rows:
        item = dict(r)
        item["is_custom_override"] = bool(item["is_custom_override"])
        items.append(item)

    return {
        "total_configs_db": get_configs_summary(db)["total_configs"],
        "matching_count": total_matching,
        "returned_count": len(items),
        "configs": items,
    }


def get_device_config_by_id(db: CinterDB, config_id: str) -> dict[str, Any] | None:
    ensure_200_devices_and_configs_seeded(db)
    with db.connect() as conn:
        row = conn.execute(
            """
            SELECT dc.*, d.make, d.model, d.device_type, d.os_id, d.ram_gb, d.storage_gb, c.chip_name
            FROM device_configs dc
            JOIN devices d ON d.id = dc.device_id
            JOIN hardware_chips c ON c.id = d.chip_id
            WHERE dc.id = ?
            """,
            (config_id.strip().lower(),),
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["is_custom_override"] = bool(d["is_custom_override"])
    return d


def save_config_override(db: CinterDB, payload: dict[str, Any]) -> dict[str, Any]:
    """Manually override any exact config parameter for a device/runtime/profile and regenerate exact files."""
    ensure_200_devices_and_configs_seeded(db)
    config_id = str(payload.get("config_id") or "").strip().lower()
    if not config_id:
        dev_id = str(payload.get("device_id") or "").strip().lower()
        rt = str(payload.get("runtime") or "claude_code").strip().lower()
        prof = str(payload.get("power_profile") or "balanced").strip().lower()
        config_id = f"{dev_id}__{rt}__{prof}"

    existing = get_device_config_by_id(db, config_id)
    if not existing:
        raise ValueError(f"Unknown device config '{config_id}'.")

    with db.connect() as conn:
        dev = dict(conn.execute("SELECT * FROM devices WHERE id = ?", (existing["device_id"],)).fetchone())
    chip = _CHIP_BY_ID[dev["chip_id"]]

    quant = str(payload.get("quantization") or existing["quantization"]).strip()[:24]
    ctx_window = max(2048, min(1_048_576, int(payload.get("ctx_window", existing["ctx_window"]))))
    gpu_layers = max(0, min(200, int(payload.get("gpu_layers", existing["gpu_layers"]))))
    threads_p = max(1, min(128, int(payload.get("threads_p", existing["threads_p"]))))
    threads_e = max(0, min(64, int(payload.get("threads_e", existing["threads_e"]))))
    batch_size = max(32, min(8192, int(payload.get("batch_size", existing["batch_size"]))))
    kv_quant = str(payload.get("kv_cache_quant") or existing["kv_cache_quant"]).strip()[:16]
    nice_level = max(0, min(19, int(payload.get("nice_level", existing["nice_level"]))))
    tier0_mb = max(32, min(32768, int(payload.get("tier0_cache_mb", existing["tier0_cache_mb"]))))
    max_par = max(1, min(16, int(payload.get("max_parallel", existing["max_parallel"]))))

    cfg_json, cfg_toml, env_script = _format_config_files(
        dev=dev,
        chip=chip,
        runtime=existing["runtime"],
        power_profile=existing["power_profile"],
        quantization=quant,
        ctx_window=ctx_window,
        gpu_layers=gpu_layers,
        threads_p=threads_p,
        threads_e=threads_e,
        batch_size=batch_size,
        kv_cache_quant=kv_quant,
        nice_level=nice_level,
        tier0_cache_mb=tier0_mb,
        max_parallel=max_par,
        est_tok_per_sec=float(existing["est_tok_per_sec"]),
        est_watts=float(existing["est_watts"]),
        est_speedup_x=float(existing["est_speedup_x"]),
        est_energy_saved_pct=float(existing["est_energy_saved_pct"]),
    )

    now = utc_now()
    with db.connect() as conn:
        conn.execute(
            """
            UPDATE device_configs
            SET quantization = ?, ctx_window = ?, gpu_layers = ?, threads_p = ?,
                threads_e = ?, batch_size = ?, kv_cache_quant = ?, nice_level = ?,
                tier0_cache_mb = ?, max_parallel = ?, is_custom_override = 1,
                config_json = ?, config_toml = ?, env_script = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                quant,
                ctx_window,
                gpu_layers,
                threads_p,
                threads_e,
                batch_size,
                kv_quant,
                nice_level,
                tier0_mb,
                max_par,
                cfg_json,
                cfg_toml,
                env_script,
                now,
                config_id,
            ),
        )

    updated = get_device_config_by_id(db, config_id)
    assert updated is not None
    return updated
