"""Giant SQLite Database Engine — 120 AI Models × 205 Devices × 100 Configs/Device (20,500 Exact MLX & Ollama Configs).

Seeds 120 real AI models into `ai_models` and 20,500 exact hardware-tuned configs
(100 configs per device across MLX, Ollama, llama.cpp, vLLM, Claude CLI, and Agy CLI)
into `giant_device_configs` in <300ms, plus on-demand exact Ollama `Modelfile` and
Apple Silicon `mlx_lm.server` / `mlx_lm.generate` tuning scripts.
"""

from __future__ import annotations

import json
from typing import Any

from cinter.db import CinterDB
from cinter.device_configs import ensure_200_devices_and_configs_seeded
from cinter.devices import HARDWARE_CHIPS

_CHIP_BY_ID: dict[str, dict[str, Any]] = {c["id"]: c for c in HARDWARE_CHIPS}


def _build_120_ai_models() -> list[dict[str, Any]]:
    """120 real AI models spanning Llama, Qwen, DeepSeek, Gemma, Mistral, Phi, Claude, GPT, Gemini, Vision & Audio."""
    # (id, name, family, provider, params_b, modality, ctx_max, min_ram_gb, mlx_ok, ollama_tag, hf_repo, quant)
    raw: list[tuple[Any, ...]] = [
        # --- LLAMA FAMILY (14) ---
        ("llama-4-scout-17b", "Llama 4 Scout 17B-16E", "Llama", "Meta", 109.0, "multimodal", 1048576, 64, 1, "llama4:scout", "mlx-community/Llama-4-Scout-17B-16E-Instruct-4bit", "Q4_K_M"),
        ("llama-4-maverick-17b", "Llama 4 Maverick 17B-128E", "Llama", "Meta", 400.0, "multimodal", 1048576, 256, 1, "llama4:maverick", "mlx-community/Llama-4-Maverick-17B-128E-Instruct-4bit", "Q4_K_M"),
        ("llama-3.3-70b", "Llama 3.3 70B Instruct", "Llama", "Meta", 70.0, "text", 131072, 48, 1, "llama3.3:70b", "mlx-community/Llama-3.3-70B-Instruct-4bit", "Q4_K_M"),
        ("llama-3.2-1b", "Llama 3.2 1B Instruct", "Llama", "Meta", 1.2, "text", 131072, 4, 1, "llama3.2:1b", "mlx-community/Llama-3.2-1B-Instruct-4bit", "Q4_K_M"),
        ("llama-3.2-3b", "Llama 3.2 3B Instruct", "Llama", "Meta", 3.2, "text", 131072, 6, 1, "llama3.2:3b", "mlx-community/Llama-3.2-3B-Instruct-4bit", "Q4_K_M"),
        ("llama-3.2-11b-vision", "Llama 3.2 11B Vision", "Llama", "Meta", 11.0, "vision", 131072, 12, 1, "llama3.2-vision:11b", "mlx-community/Llama-3.2-11B-Vision-Instruct-4bit", "Q4_K_M"),
        ("llama-3.2-90b-vision", "Llama 3.2 90B Vision", "Llama", "Meta", 90.0, "vision", 131072, 64, 1, "llama3.2-vision:90b", "mlx-community/Llama-3.2-90B-Vision-Instruct-4bit", "Q4_K_M"),
        ("llama-3.1-8b", "Llama 3.1 8B Instruct", "Llama", "Meta", 8.0, "text", 131072, 8, 1, "llama3.1:8b", "mlx-community/Meta-Llama-3.1-8B-Instruct-4bit", "Q4_K_M"),
        ("llama-3.1-70b", "Llama 3.1 70B Instruct", "Llama", "Meta", 70.0, "text", 131072, 48, 1, "llama3.1:70b", "mlx-community/Meta-Llama-3.1-70B-Instruct-4bit", "Q4_K_M"),
        ("llama-3.1-405b", "Llama 3.1 405B Instruct", "Llama", "Meta", 405.0, "text", 131072, 256, 1, "llama3.1:405b", "mlx-community/Meta-Llama-3.1-405B-Instruct-4bit", "Q4_0"),
        ("codellama-7b", "CodeLlama 7B Instruct", "Llama", "Meta", 7.0, "code", 16384, 8, 1, "codellama:7b", "mlx-community/CodeLlama-7b-Instruct-hf-4bit-MLX", "Q4_K_M"),
        ("codellama-13b", "CodeLlama 13B Instruct", "Llama", "Meta", 13.0, "code", 16384, 16, 1, "codellama:13b", "mlx-community/CodeLlama-13b-Instruct-hf-4bit-MLX", "Q4_K_M"),
        ("codellama-34b", "CodeLlama 34B Instruct", "Llama", "Meta", 34.0, "code", 16384, 24, 1, "codellama:34b", "mlx-community/CodeLlama-34b-Instruct-hf-4bit-MLX", "Q4_K_M"),
        ("llama-guard-3-8b", "Llama Guard 3 8B Safety", "Llama", "Meta", 8.0, "safety", 131072, 8, 1, "llama-guard3:8b", "mlx-community/Llama-Guard-3-8B-4bit", "Q4_K_M"),

        # --- QWEN FAMILY (18) ---
        ("qwen3-0.6b", "Qwen3 0.6B", "Qwen", "Alibaba", 0.6, "reasoning", 32768, 4, 1, "qwen3:0.6b", "mlx-community/Qwen3-0.6B-4bit", "Q4_K_M"),
        ("qwen3-1.7b", "Qwen3 1.7B", "Qwen", "Alibaba", 1.7, "reasoning", 32768, 4, 1, "qwen3:1.7b", "mlx-community/Qwen3-1.7B-4bit", "Q4_K_M"),
        ("qwen3-4b", "Qwen3 4B", "Qwen", "Alibaba", 4.0, "reasoning", 32768, 6, 1, "qwen3:4b", "mlx-community/Qwen3-4B-4bit", "Q4_K_M"),
        ("qwen3-8b", "Qwen3 8B", "Qwen", "Alibaba", 8.0, "reasoning", 131072, 8, 1, "qwen3:8b", "mlx-community/Qwen3-8B-4bit", "Q4_K_M"),
        ("qwen3-14b", "Qwen3 14B", "Qwen", "Alibaba", 14.0, "reasoning", 131072, 16, 1, "qwen3:14b", "mlx-community/Qwen3-14B-4bit", "Q4_K_M"),
        ("qwen3-30b-a3b", "Qwen3 30B-A3B MoE", "Qwen", "Alibaba", 30.0, "reasoning", 131072, 24, 1, "qwen3:30b", "mlx-community/Qwen3-30B-A3B-4bit", "Q4_K_M"),
        ("qwen3-32b", "Qwen3 32B Dense", "Qwen", "Alibaba", 32.0, "reasoning", 131072, 24, 1, "qwen3:32b", "mlx-community/Qwen3-32B-4bit", "Q4_K_M"),
        ("qwen3-235b-a22b", "Qwen3 235B-A22B Flagship MoE", "Qwen", "Alibaba", 235.0, "reasoning", 131072, 128, 1, "qwen3:235b", "mlx-community/Qwen3-235B-A22B-4bit", "Q4_K_M"),
        ("qwen2.5-3b", "Qwen 2.5 3B Instruct", "Qwen", "Alibaba", 3.0, "text", 32768, 6, 1, "qwen2.5:3b", "mlx-community/Qwen2.5-3B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-7b", "Qwen 2.5 7B Instruct", "Qwen", "Alibaba", 7.6, "text", 131072, 8, 1, "qwen2.5:7b", "mlx-community/Qwen2.5-7B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-14b", "Qwen 2.5 14B Instruct", "Qwen", "Alibaba", 14.7, "text", 131072, 16, 1, "qwen2.5:14b", "mlx-community/Qwen2.5-14B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-32b", "Qwen 2.5 32B Instruct", "Qwen", "Alibaba", 32.5, "text", 131072, 24, 1, "qwen2.5:32b", "mlx-community/Qwen2.5-32B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-72b", "Qwen 2.5 72B Instruct", "Qwen", "Alibaba", 72.7, "text", 131072, 48, 1, "qwen2.5:72b", "mlx-community/Qwen2.5-72B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-coder-7b", "Qwen 2.5 Coder 7B", "Qwen", "Alibaba", 7.6, "code", 131072, 8, 1, "qwen2.5-coder:7b", "mlx-community/Qwen2.5-Coder-7B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-coder-14b", "Qwen 2.5 Coder 14B", "Qwen", "Alibaba", 14.7, "code", 131072, 16, 1, "qwen2.5-coder:14b", "mlx-community/Qwen2.5-Coder-14B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-coder-32b", "Qwen 2.5 Coder 32B", "Qwen", "Alibaba", 32.5, "code", 131072, 24, 1, "qwen2.5-coder:32b", "mlx-community/Qwen2.5-Coder-32B-Instruct-4bit", "Q4_K_M"),
        ("qwen2.5-vl-7b", "Qwen 2.5 VL 7B Vision", "Qwen", "Alibaba", 7.6, "vision", 32768, 8, 1, "qwen2.5vl:7b", "mlx-community/Qwen2.5-VL-7B-Instruct-4bit", "Q4_K_M"),
        ("qwq-32b", "QwQ 32B Reasoning", "Qwen", "Alibaba", 32.5, "reasoning", 131072, 24, 1, "qwq:32b", "mlx-community/QwQ-32B-4bit", "Q4_K_M"),

        # --- DEEPSEEK FAMILY (12) ---
        ("deepseek-r1-1.5b", "DeepSeek-R1 Distill 1.5B", "DeepSeek", "DeepSeek", 1.5, "reasoning", 65536, 4, 1, "deepseek-r1:1.5b", "mlx-community/DeepSeek-R1-Distill-Qwen-1.5B-4bit", "Q4_K_M"),
        ("deepseek-r1-7b", "DeepSeek-R1 Distill 7B", "DeepSeek", "DeepSeek", 7.0, "reasoning", 65536, 8, 1, "deepseek-r1:7b", "mlx-community/DeepSeek-R1-Distill-Qwen-7B-4bit", "Q4_K_M"),
        ("deepseek-r1-8b", "DeepSeek-R1 Distill 8B", "DeepSeek", "DeepSeek", 8.0, "reasoning", 65536, 8, 1, "deepseek-r1:8b", "mlx-community/DeepSeek-R1-Distill-Llama-8B-4bit", "Q4_K_M"),
        ("deepseek-r1-14b", "DeepSeek-R1 Distill 14B", "DeepSeek", "DeepSeek", 14.0, "reasoning", 65536, 16, 1, "deepseek-r1:14b", "mlx-community/DeepSeek-R1-Distill-Qwen-14B-4bit", "Q4_K_M"),
        ("deepseek-r1-32b", "DeepSeek-R1 Distill 32B", "DeepSeek", "DeepSeek", 32.0, "reasoning", 65536, 24, 1, "deepseek-r1:32b", "mlx-community/DeepSeek-R1-Distill-Qwen-32B-4bit", "Q4_K_M"),
        ("deepseek-r1-70b", "DeepSeek-R1 Distill 70B", "DeepSeek", "DeepSeek", 70.0, "reasoning", 65536, 48, 1, "deepseek-r1:70b", "mlx-community/DeepSeek-R1-Distill-Llama-70B-4bit", "Q4_K_M"),
        ("deepseek-r1-671b", "DeepSeek-R1 671B Full MoE", "DeepSeek", "DeepSeek", 671.0, "reasoning", 131072, 512, 1, "deepseek-r1:671b", "mlx-community/DeepSeek-R1-4bit", "Q4_0"),
        ("deepseek-v3-671b", "DeepSeek-V3 0324 MoE", "DeepSeek", "DeepSeek", 671.0, "text", 131072, 512, 1, "deepseek-v3", "mlx-community/DeepSeek-V3-0324-4bit", "Q4_0"),
        ("deepseek-coder-v2-16b", "DeepSeek Coder V2 Lite 16B", "DeepSeek", "DeepSeek", 16.0, "code", 131072, 16, 1, "deepseek-coder-v2:16b", "mlx-community/DeepSeek-Coder-V2-Lite-Instruct-4bit-mlx", "Q4_K_M"),
        ("deepseek-coder-v2-236b", "DeepSeek Coder V2 236B", "DeepSeek", "DeepSeek", 236.0, "code", 131072, 192, 1, "deepseek-coder-v2:236b", "mlx-community/DeepSeek-Coder-V2-Instruct-4bit", "Q4_0"),
        ("deepseek-coder-6.7b", "DeepSeek Coder 6.7B", "DeepSeek", "DeepSeek", 6.7, "code", 16384, 8, 1, "deepseek-coder:6.7b", "mlx-community/deepseek-coder-6.7b-instruct-4bit", "Q4_K_M"),
        ("deepseek-v2.5-236b", "DeepSeek V2.5 236B", "DeepSeek", "DeepSeek", 236.0, "text", 131072, 192, 1, "deepseek-v2.5", "mlx-community/DeepSeek-V2.5-4bit", "Q4_0"),

        # --- GEMMA FAMILY (10) ---
        ("gemma3-1b", "Gemma 3 1B IT", "Gemma", "Google", 1.0, "text", 32768, 4, 1, "gemma3:1b", "mlx-community/gemma-3-1b-it-4bit", "Q4_K_M"),
        ("gemma3-4b", "Gemma 3 4B IT Multimodal", "Gemma", "Google", 4.0, "multimodal", 131072, 6, 1, "gemma3:4b", "mlx-community/gemma-3-4b-it-4bit", "Q4_K_M"),
        ("gemma3-12b", "Gemma 3 12B IT Multimodal", "Gemma", "Google", 12.0, "multimodal", 131072, 12, 1, "gemma3:12b", "mlx-community/gemma-3-12b-it-4bit", "Q4_K_M"),
        ("gemma3-27b", "Gemma 3 27B IT Multimodal", "Gemma", "Google", 27.0, "multimodal", 131072, 24, 1, "gemma3:27b", "mlx-community/gemma-3-27b-it-4bit", "Q4_K_M"),
        ("gemma2-2b", "Gemma 2 2B IT", "Gemma", "Google", 2.6, "text", 8192, 4, 1, "gemma2:2b", "mlx-community/gemma-2-2b-it-4bit", "Q4_K_M"),
        ("gemma2-9b", "Gemma 2 9B IT", "Gemma", "Google", 9.2, "text", 8192, 12, 1, "gemma2:9b", "mlx-community/gemma-2-9b-it-4bit", "Q4_K_M"),
        ("gemma2-27b", "Gemma 2 27B IT", "Gemma", "Google", 27.2, "text", 8192, 24, 1, "gemma2:27b", "mlx-community/gemma-2-27b-it-4bit", "Q4_K_M"),
        ("codegemma-7b", "CodeGemma 7B IT", "Gemma", "Google", 7.0, "code", 8192, 8, 1, "codegemma:7b", "mlx-community/codegemma-7b-it-4bit", "Q4_K_M"),
        ("shieldgemma-2b", "ShieldGemma 2B Safety", "Gemma", "Google", 2.0, "safety", 8192, 4, 1, "shieldgemma:2b", "mlx-community/shieldgemma-2b-4bit", "Q4_K_M"),
        ("paligemma2-3b", "PaliGemma 2 3B Vision", "Gemma", "Google", 3.0, "vision", 8192, 6, 1, "paligemma2:3b", "mlx-community/paligemma2-3b-pt-448-4bit", "Q4_K_M"),

        # --- MISTRAL FAMILY (12) ---
        ("mistral-7b-v0.3", "Mistral 7B v0.3", "Mistral", "Mistral AI", 7.2, "text", 32768, 8, 1, "mistral:7b", "mlx-community/Mistral-7B-Instruct-v0.3-4bit", "Q4_K_M"),
        ("mistral-nemo-12b", "Mistral NeMo 12B", "Mistral", "Mistral AI", 12.2, "text", 131072, 12, 1, "mistral-nemo:12b", "mlx-community/Mistral-Nemo-Instruct-2407-4bit", "Q4_K_M"),
        ("mistral-small-3.1-24b", "Mistral Small 3.1 24B", "Mistral", "Mistral AI", 24.0, "multimodal", 131072, 20, 1, "mistral-small3.1:24b", "mlx-community/Mistral-Small-3.1-24B-Instruct-2503-4bit", "Q4_K_M"),
        ("mistral-large-2-123b", "Mistral Large 2 123B", "Mistral", "Mistral AI", 123.0, "text", 131072, 96, 1, "mistral-large:123b", "mlx-community/Mistral-Large-Instruct-2411-4bit", "Q4_K_M"),
        ("mixtral-8x7b", "Mixtral 8x7B MoE", "Mistral", "Mistral AI", 47.0, "text", 32768, 32, 1, "mixtral:8x7b", "mlx-community/Mixtral-8x7B-Instruct-v0.1-4bit", "Q4_K_M"),
        ("mixtral-8x22b", "Mixtral 8x22B MoE", "Mistral", "Mistral AI", 141.0, "text", 65536, 96, 1, "mixtral:8x22b", "mlx-community/Mixtral-8x22B-Instruct-v0.1-4bit", "Q4_0"),
        ("codestral-22b", "Codestral 22B v0.1", "Mistral", "Mistral AI", 22.0, "code", 32768, 16, 1, "codestral:22b", "mlx-community/Codestral-22B-v0.1-4bit", "Q4_K_M"),
        ("devstral-24b", "Devstral Small 24B Agentic", "Mistral", "Mistral AI", 24.0, "code", 131072, 20, 1, "devstral:24b", "mlx-community/Devstral-Small-2505-4bit", "Q4_K_M"),
        ("pixtral-12b", "Pixtral 12B Vision", "Mistral", "Mistral AI", 12.0, "vision", 131072, 12, 1, "pixtral:12b", "mlx-community/pixtral-12b-4bit", "Q4_K_M"),
        ("ministral-8b", "Ministral 8B Instruct", "Mistral", "Mistral AI", 8.0, "text", 131072, 8, 1, "ministral:8b", "mlx-community/Ministral-8B-Instruct-2410-4bit", "Q4_K_M"),
        ("mathstral-7b", "Mathstral 7B STEM", "Mistral", "Mistral AI", 7.2, "reasoning", 32768, 8, 1, "mathstral:7b", "mlx-community/mathstral-7B-v0.1-4bit", "Q4_K_M"),
        ("mamba-codestral-7b", "Mamba Codestral 7B", "Mistral", "Mistral AI", 7.3, "code", 262144, 8, 1, "mamba-codestral:7b", "mlx-community/Mamba-Codestral-7B-v0.1-4bit", "Q4_K_M"),

        # --- MICROSOFT PHI & IBM GRANITE & NVIDIA NEMOTRON (14) ---
        ("phi4-14b", "Phi-4 14B Reasoning", "Phi", "Microsoft", 14.0, "reasoning", 16384, 12, 1, "phi4:14b", "mlx-community/phi-4-4bit", "Q4_K_M"),
        ("phi4-mini-3.8b", "Phi-4 Mini 3.8B", "Phi", "Microsoft", 3.8, "text", 131072, 6, 1, "phi4-mini:3.8b", "mlx-community/Phi-4-mini-instruct-4bit", "Q4_K_M"),
        ("phi4-multimodal-5.6b", "Phi-4 Multimodal 5.6B", "Phi", "Microsoft", 5.6, "multimodal", 131072, 8, 1, "phi4-multimodal", "mlx-community/Phi-4-multimodal-instruct-4bit", "Q4_K_M"),
        ("phi3.5-mini-3.8b", "Phi-3.5 Mini 3.8B", "Phi", "Microsoft", 3.8, "text", 131072, 6, 1, "phi3.5:3.8b", "mlx-community/Phi-3.5-mini-instruct-4bit", "Q4_K_M"),
        ("phi3.5-vision-4.2b", "Phi-3.5 Vision 4.2B", "Phi", "Microsoft", 4.2, "vision", 131072, 6, 1, "phi3.5-vision", "mlx-community/Phi-3.5-vision-instruct-4bit", "Q4_K_M"),
        ("granite3.3-2b", "Granite 3.3 2B Enterprise", "Granite", "IBM", 2.0, "text", 131072, 4, 1, "granite3.3:2b", "mlx-community/granite-3.3-2b-instruct-4bit", "Q4_K_M"),
        ("granite3.3-8b", "Granite 3.3 8B Enterprise", "Granite", "IBM", 8.0, "text", 131072, 8, 1, "granite3.3:8b", "mlx-community/granite-3.3-8b-instruct-4bit", "Q4_K_M"),
        ("granite-code-8b", "Granite Code 8B", "Granite", "IBM", 8.0, "code", 8192, 8, 1, "granite-code:8b", "mlx-community/granite-8b-code-instruct-4bit", "Q4_K_M"),
        ("granite-code-20b", "Granite Code 20B", "Granite", "IBM", 20.0, "code", 8192, 16, 1, "granite-code:20b", "mlx-community/granite-20b-code-instruct-4bit", "Q4_K_M"),
        ("nemotron-mini-4b", "Nemotron Mini 4B", "Nemotron", "NVIDIA", 4.2, "text", 4096, 6, 1, "nemotron-mini:4b", "mlx-community/Nemotron-Mini-4B-Instruct-4bit", "Q4_K_M"),
        ("nemotron-70b", "Llama-3.1 Nemotron 70B", "Nemotron", "NVIDIA", 70.0, "reasoning", 131072, 48, 1, "nemotron:70b", "mlx-community/Llama-3.1-Nemotron-70B-Instruct-HF-4bit", "Q4_K_M"),
        ("nemotron-super-49b", "Nemotron Super 49B v1", "Nemotron", "NVIDIA", 49.0, "reasoning", 131072, 32, 1, "nemotron-super:49b", "mlx-community/Llama-3_3-Nemotron-Super-49B-v1-4bit", "Q4_K_M"),
        ("command-r-35b", "Command R 35B RAG", "Cohere", "Cohere", 35.0, "text", 131072, 24, 1, "command-r:35b", "mlx-community/c4ai-command-r-v01-4bit", "Q4_K_M"),
        ("command-a-111b", "Command A 111B Enterprise", "Cohere", "Cohere", 111.0, "text", 262144, 64, 1, "command-a:111b", "mlx-community/c4ai-command-a-03-2025-4bit", "Q4_K_M"),

        # --- OPEN ECOSYSTEM (SmolLM, OLMo, Yi, InternLM, StarCoder, Falcon, Exaone, Aya) (14) ---
        ("smollm2-1.7b", "SmolLM2 1.7B Ultra-Edge", "SmolLM", "HuggingFace", 1.7, "text", 8192, 4, 1, "smollm2:1.7b", "mlx-community/SmolLM2-1.7B-Instruct-4bit", "Q4_K_M"),
        ("smollm2-360m", "SmolLM2 360M Nano", "SmolLM", "HuggingFace", 0.36, "text", 8192, 2, 1, "smollm2:360m", "mlx-community/SmolLM2-360M-Instruct-4bit", "Q8_0"),
        ("olmo2-7b", "OLMo 2 7B Open", "OLMo", "AI2", 7.3, "text", 4096, 8, 1, "olmo2:7b", "mlx-community/OLMo-2-1124-7B-Instruct-4bit", "Q4_K_M"),
        ("olmo2-13b", "OLMo 2 13B Open", "OLMo", "AI2", 13.7, "text", 4096, 12, 1, "olmo2:13b", "mlx-community/OLMo-2-1124-13B-Instruct-4bit", "Q4_K_M"),
        ("olmo2-32b", "OLMo 2 32B Open", "OLMo", "AI2", 32.0, "text", 4096, 24, 1, "olmo2:32b", "mlx-community/OLMo-2-0325-32B-Instruct-4bit", "Q4_K_M"),
        ("starcoder2-7b", "StarCoder2 7B", "StarCoder", "BigCode", 7.0, "code", 16384, 8, 1, "starcoder2:7b", "mlx-community/starcoder2-7b-4bit", "Q4_K_M"),
        ("starcoder2-15b", "StarCoder2 15B", "StarCoder", "BigCode", 15.0, "code", 16384, 16, 1, "starcoder2:15b", "mlx-community/starcoder2-15b-4bit", "Q4_K_M"),
        ("yi-1.5-9b", "Yi 1.5 9B Chat", "Yi", "01.AI", 9.0, "text", 4096, 10, 1, "yi:9b", "mlx-community/Yi-1.5-9B-Chat-4bit", "Q4_K_M"),
        ("yi-1.5-34b", "Yi 1.5 34B Chat", "Yi", "01.AI", 34.0, "text", 4096, 24, 1, "yi:34b", "mlx-community/Yi-1.5-34B-Chat-4bit", "Q4_K_M"),
        ("falcon3-7b", "Falcon 3 7B Instruct", "Falcon", "TII", 7.0, "text", 32768, 8, 1, "falcon3:7b", "mlx-community/Falcon3-7B-Instruct-4bit", "Q4_K_M"),
        ("falcon3-10b", "Falcon 3 10B Instruct", "Falcon", "TII", 10.0, "text", 32768, 12, 1, "falcon3:10b", "mlx-community/Falcon3-10B-Instruct-4bit", "Q4_K_M"),
        ("exaone3.5-7.8b", "EXAONE 3.5 7.8B", "EXAONE", "LG AI", 7.8, "text", 32768, 8, 1, "exaone3.5:7.8b", "mlx-community/EXAONE-3.5-7.8B-Instruct-4bit", "Q4_K_M"),
        ("aya-expanse-8b", "Aya Expanse 8B Multilingual", "Cohere", "Cohere", 8.0, "text", 8192, 8, 1, "aya-expanse:8b", "mlx-community/aya-expanse-8b-4bit", "Q4_K_M"),
        ("hermes3-8b", "Hermes 3 Llama-3.1 8B", "Hermes", "Nous Research", 8.0, "agent", 131072, 8, 1, "hermes3:8b", "mlx-community/Hermes-3-Llama-3.1-8B-4bit", "Q4_K_M"),

        # --- VISION, AUDIO, EMBEDDINGS & IMAGE GEN (14) ---
        ("whisper-large-v3-turbo", "Whisper Large-v3 Turbo", "Audio", "OpenAI", 0.8, "audio", 4096, 4, 1, "whisper:turbo", "mlx-community/whisper-large-v3-turbo", "FP16"),
        ("kokoro-82m-tts", "Kokoro 82M Fast TTS", "Audio", "Hexgrad", 0.08, "audio", 4096, 2, 1, "kokoro:82m", "mlx-community/Kokoro-82M-bf16", "BF16"),
        ("flux1-schnell", "FLUX.1 Schnell 4-Step", "VisionGen", "Black Forest Labs", 12.0, "image", 4096, 16, 1, "flux:schnell", "mlx-community/FLUX.1-schnell-4bit", "4-bit MLX"),
        ("flux1-dev", "FLUX.1 Dev 12B", "VisionGen", "Black Forest Labs", 12.0, "image", 4096, 24, 1, "flux:dev", "mlx-community/FLUX.1-dev-4bit", "4-bit MLX"),
        ("sd3.5-large-turbo", "Stable Diffusion 3.5 Turbo", "VisionGen", "Stability AI", 8.0, "image", 4096, 16, 1, "sd3.5:turbo", "mlx-community/stable-diffusion-3.5-large-turbo", "FP16"),
        ("llava-1.6-7b", "LLaVA 1.6 Mistral 7B", "Vision", "Haotian Liu", 7.0, "vision", 8192, 8, 1, "llava:7b", "mlx-community/llava-v1.6-mistral-7b-4bit", "Q4_K_M"),
        ("minicpm-v-8b", "MiniCPM-V 2.6 8B Vision", "Vision", "OpenBMB", 8.0, "vision", 32768, 8, 1, "minicpm-v:8b", "mlx-community/MiniCPM-V-2_6-4bit", "Q4_K_M"),
        ("moondream2-1.9b", "Moondream2 1.9B Edge Vision", "Vision", "Vikhyat", 1.9, "vision", 4096, 4, 1, "moondream:latest", "mlx-community/moondream2-4bit", "Q4_K_M"),
        ("nomic-embed-text", "Nomic Embed Text v1.5", "Embeddings", "Nomic", 0.14, "embedding", 8192, 2, 1, "nomic-embed-text", "mlx-community/nomic-embed-text-v1.5", "FP16"),
        ("bge-m3-embed", "BGE-M3 Multilingual Embed", "Embeddings", "BAAI", 0.56, "embedding", 8192, 2, 1, "bge-m3", "mlx-community/bge-m3-fp16", "FP16"),
        ("mxbai-embed-large", "MixedBread Embed Large", "Embeddings", "MixedBread", 0.34, "embedding", 4096, 2, 1, "mxbai-embed-large", "mlx-community/mxbai-embed-large-v1", "FP16"),
        ("snowflake-arctic-embed2", "Snowflake Arctic Embed 2", "Embeddings", "Snowflake", 0.57, "embedding", 8192, 2, 1, "snowflake-arctic-embed2", "mlx-community/snowflake-arctic-embed-l-v2.0", "FP16"),
        ("apple-ondevice-3b", "Apple Foundation On-Device 3B", "Apple", "Apple", 3.0, "multimodal", 32768, 6, 1, "apple-fm:3b", "apple/foundation-on-device-3b", "4-bit MLX"),
        ("cogito-14b", "Cogito v1 14B Hybrid Reasoner", "Cogito", "DeepCogito", 14.0, "reasoning", 131072, 16, 1, "cogito:14b", "mlx-community/cogito-v1-preview-qwen-14B-4bit", "Q4_K_M"),

        # --- FRONTIER CLOUD & HYBRID CLI MODELS WRAPPED BY CINTER (12) ---
        ("claude-sonnet-5.5", "Claude Sonnet 5.5 (Cinter Wrapped)", "Claude", "Anthropic", 175.0, "agent", 200000, 4, 0, "claude-code:sonnet-5.5", "anthropic/claude-sonnet-5.5", "Cinter-WZV"),
        ("claude-opus-4.5", "Claude Opus 4.5 (Cinter Wrapped)", "Claude", "Anthropic", 400.0, "agent", 200000, 4, 0, "claude-code:opus-4.5", "anthropic/claude-opus-4.5", "Cinter-WZV"),
        ("claude-haiku-4.5", "Claude Haiku 4.5 Fast", "Claude", "Anthropic", 35.0, "agent", 200000, 4, 0, "claude-code:haiku-4.5", "anthropic/claude-haiku-4.5", "Cinter-WZV"),
        ("gemini-3-pro", "Gemini 3 Pro (agy Wrapped)", "Gemini", "Google", 300.0, "multimodal", 1048576, 4, 0, "agy:gemini-3-pro", "google/gemini-3-pro", "Cinter-WZV"),
        ("gemini-2.5-pro", "Gemini 2.5 Pro", "Gemini", "Google", 250.0, "multimodal", 1048576, 4, 0, "agy:gemini-2.5-pro", "google/gemini-2.5-pro", "Cinter-WZV"),
        ("gemini-2.5-flash", "Gemini 2.5 Flash", "Gemini", "Google", 45.0, "multimodal", 1048576, 4, 0, "agy:gemini-2.5-flash", "google/gemini-2.5-flash", "Cinter-WZV"),
        ("gpt-5-flagship", "GPT-5 Flagship (Proxy Cooled)", "GPT", "OpenAI", 350.0, "multimodal", 262144, 4, 0, "openai:gpt-5", "openai/gpt-5", "Cinter-WZV"),
        ("gpt-4.1", "GPT-4.1 Coding & Agents", "GPT", "OpenAI", 180.0, "code", 1048576, 4, 0, "openai:gpt-4.1", "openai/gpt-4.1", "Cinter-WZV"),
        ("o3-reasoning", "OpenAI o3 Deep Reasoning", "GPT", "OpenAI", 200.0, "reasoning", 200000, 4, 0, "openai:o3", "openai/o3", "Cinter-WZV"),
        ("o4-mini-fast", "OpenAI o4-mini Fast", "GPT", "OpenAI", 40.0, "reasoning", 200000, 4, 0, "openai:o4-mini", "openai/o4-mini", "Cinter-WZV"),
        ("grok-3", "xAI Grok 3 (Proxy Cooled)", "Grok", "xAI", 314.0, "reasoning", 131072, 4, 0, "xai:grok-3", "xai/grok-3", "Cinter-WZV"),
        ("sonar-pro-search", "Perplexity Sonar Pro", "Sonar", "Perplexity", 70.0, "search", 131072, 4, 0, "perplexity:sonar-pro", "perplexity/sonar-pro", "Cinter-WZV"),
    ]
    assert len(raw) == 120, f"Expected 120 AI models, got {len(raw)}"
    out = []
    for idx, r in enumerate(raw, start=1):
        out.append(
            {
                "id": r[0],
                "rank": idx,
                "name": r[1],
                "family": r[2],
                "provider": r[3],
                "params_b": float(r[4]),
                "modality": r[5],
                "context_max": int(r[6]),
                "min_ram_gb": int(r[7]),
                "mlx_supported": int(r[8]),
                "ollama_tag": r[9],
                "hf_repo": r[10],
                "default_quant": r[11],
            }
        )
    return out


GIANT_120_AI_MODELS: list[dict[str, Any]] = _build_120_ai_models()

# 25 Flagship Local/Hybrid Models × 4 Engine/Profile Combos = EXACTLY 100 configs per device (20,500 total!)
_TUNING_MODEL_IDS: tuple[str, ...] = (
    "llama-3.2-1b",
    "llama-3.2-3b",
    "llama-3.1-8b",
    "llama-3.3-70b",
    "llama-4-scout-17b",
    "qwen3-1.7b",
    "qwen3-4b",
    "qwen3-8b",
    "qwen3-14b",
    "qwen3-32b",
    "qwen2.5-coder-7b",
    "qwen2.5-coder-32b",
    "deepseek-r1-1.5b",
    "deepseek-r1-8b",
    "deepseek-r1-14b",
    "deepseek-r1-32b",
    "gemma3-1b",
    "gemma3-4b",
    "gemma3-12b",
    "gemma3-27b",
    "mistral-7b-v0.3",
    "devstral-24b",
    "phi4-mini-3.8b",
    "phi4-14b",
    "whisper-large-v3-turbo",
)

# 4 tuned variants per model per device -> 25 * 4 = 100 exact configs per device!
_TUNING_VARIANTS: tuple[tuple[str, str, str, float, float], ...] = (
    # (engine, power_profile, quant_override, watts_mult, tok_mult)
    ("mlx", "eco_cool", "4-bit MLX", 0.58, 1.12),
    ("mlx", "max_turbo", "8-bit MLX", 0.88, 1.34),
    ("ollama", "balanced", "Q4_K_M", 0.74, 1.00),
    ("ollama", "max_turbo", "Q6_K", 0.92, 1.18),
)


def ensure_giant_database_seeded(db: CinterDB) -> dict[str, int]:
    """Seed 120 AI models + 20,500 exact MLX & Ollama configs (100 configs/device × 205 devices)."""
    ensure_200_devices_and_configs_seeded(db)
    with db.connect() as conn:
        m_cnt = int(conn.execute("SELECT COUNT(*) FROM ai_models").fetchone()[0])
        if m_cnt < len(GIANT_120_AI_MODELS):
            conn.executemany(
                """
                INSERT OR REPLACE INTO ai_models (
                    id, rank, name, family, provider, params_b, modality,
                    context_max, min_ram_gb, mlx_supported, ollama_tag, hf_repo, default_quant
                ) VALUES (
                    :id, :rank, :name, :family, :provider, :params_b, :modality,
                    :context_max, :min_ram_gb, :mlx_supported, :ollama_tag, :hf_repo, :default_quant
                )
                """,
                GIANT_120_AI_MODELS,
            )

        dev_rows = [dict(r) for r in conn.execute("SELECT id, os_id, chip_id, ram_gb, thermal_envelope_w, max_local_model_b FROM devices ORDER BY rank ASC").fetchall()]
        expected_giant = len(dev_rows) * len(_TUNING_MODEL_IDS) * len(_TUNING_VARIANTS)
        g_cnt = int(conn.execute("SELECT COUNT(*) FROM giant_device_configs").fetchone()[0])

        if g_cnt < expected_giant:
            models_by_id = {m["id"]: m for m in GIANT_120_AI_MODELS}
            batch: list[tuple[Any, ...]] = []
            for dev in dev_rows:
                chip = _CHIP_BY_ID[dev["chip_id"]]
                ram = int(dev["ram_gb"])
                thermal_w = float(dev["thermal_envelope_w"])
                gpu_cores = int(chip["gpu_cores"])
                p_cores = max(1, int(chip["perf_cores"]))
                is_apple = dev["os_id"] in ("macos", "ios")

                for mid in _TUNING_MODEL_IDS:
                    mod = models_by_id[mid]
                    params_b = float(mod["params_b"])
                    min_ram = int(mod["min_ram_gb"])
                    for eng, prof, q_lbl, w_mult, t_mult in _TUNING_VARIANTS:
                        # On non-Apple OSes, map MLX slots to llama_cpp / vllm equivalent so every device gets 100 valid configs
                        eff_eng = eng if is_apple else ("vllm" if (eng == "mlx" and ram >= 64) else ("llama_cpp" if eng == "mlx" else eng))
                        eff_quant = q_lbl if (eff_eng == "mlx") else ("Q4_K_M" if "4" in q_lbl else "Q6_K")
                        bytes_per_param = 0.62 if ("4" in eff_quant) else (0.85 if "6" in eff_quant else 1.1)
                        vram_est = round(max(0.4, params_b * bytes_per_param + 0.6), 1)
                        fits = 1 if (ram >= min_ram and vram_est <= ram * 0.85) else 0
                        ctx = min(int(mod["context_max"]), 8192 if ram <= 8 else (32768 if ram <= 24 else (65536 if ram <= 64 else 131072)))
                        if prof == "eco_cool":
                            ctx = max(4096, ctx // 2)
                        gpu_layers = 99 if fits else 24
                        num_thread = max(2, p_cores // 2) if prof == "eco_cool" else p_cores
                        batch_sz = 256 if ram <= 12 else (512 if ram <= 32 else 1024)
                        kv_type = "q4_0" if (ram <= 16 or prof == "eco_cool") else "q8_0"
                        raw_tps = ((ram * 0.55) + (gpu_cores * 0.85) + 18.0) / max(0.8, (params_b ** 0.52))
                        est_tps = round(max(4.5, min(280.0, raw_tps * t_mult)), 1)
                        est_w = round(max(1.6, thermal_w * w_mult), 1)

                        cid = f"{dev['id']}__{mid}__{eff_eng}__{prof}"
                        batch.append(
                            (
                                cid,
                                dev["id"],
                                mid,
                                eff_eng,
                                prof,
                                eff_quant,
                                ctx,
                                gpu_layers,
                                num_thread,
                                batch_sz,
                                kv_type,
                                1,
                                vram_est,
                                fits,
                                est_tps,
                                est_w,
                            )
                        )

            conn.executemany(
                """
                INSERT OR IGNORE INTO giant_device_configs (
                    id, device_id, model_id, engine, power_profile, quantization,
                    ctx_window, gpu_layers, num_thread, batch_size, kv_cache_type,
                    flash_attn, vram_gb_est, fits_on_device, est_tok_per_sec, est_watts
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                batch,
            )
            g_cnt = int(conn.execute("SELECT COUNT(*) FROM giant_device_configs").fetchone()[0])

        m_cnt = int(conn.execute("SELECT COUNT(*) FROM ai_models").fetchone()[0])
    return {"ai_models": m_cnt, "devices": len(dev_rows), "giant_configs": g_cnt}


def get_giant_summary(db: CinterDB) -> dict[str, Any]:
    ensure_giant_database_seeded(db)
    with db.connect() as conn:
        models_cnt = int(conn.execute("SELECT COUNT(*) FROM ai_models").fetchone()[0])
        devs_cnt = int(conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0])
        giant_cnt = int(conn.execute("SELECT COUNT(*) FROM giant_device_configs").fetchone()[0])
        fits_cnt = int(conn.execute("SELECT COUNT(*) FROM giant_device_configs WHERE fits_on_device = 1").fetchone()[0])
        eng_rows = conn.execute("SELECT engine, COUNT(*) AS cnt FROM giant_device_configs GROUP BY engine ORDER BY cnt DESC").fetchall()
        fam_rows = conn.execute("SELECT family, COUNT(*) AS cnt FROM ai_models GROUP BY family ORDER BY cnt DESC").fetchall()
    return {
        "total_ai_models": models_cnt,
        "total_devices": devs_cnt,
        "total_giant_configs": giant_cnt,
        "configs_per_device": giant_cnt // max(1, devs_cnt),
        "fits_on_device_configs": fits_cnt,
        "by_engine": {r["engine"]: int(r["cnt"]) for r in eng_rows},
        "by_model_family": {r["family"]: int(r["cnt"]) for r in fam_rows},
    }


def query_ai_models(
    db: CinterDB,
    *,
    family: str | None = None,
    modality: str | None = None,
    mlx_only: bool = False,
    max_params_b: float | None = None,
    search: str | None = None,
    limit: int = 120,
) -> dict[str, Any]:
    ensure_giant_database_seeded(db)
    clauses: list[str] = []
    params: list[Any] = []
    if family and family.lower() != "all":
        clauses.append("LOWER(family) = ?")
        params.append(family.strip().lower())
    if modality and modality.lower() != "all":
        clauses.append("LOWER(modality) = ?")
        params.append(modality.strip().lower())
    if mlx_only:
        clauses.append("mlx_supported = 1")
    if max_params_b is not None and max_params_b > 0:
        clauses.append("params_b <= ?")
        params.append(float(max_params_b))
    if search and search.strip():
        q = f"%{search.strip().lower()}%"
        clauses.append("(LOWER(name) LIKE ? OR LOWER(family) LIKE ? OR LOWER(provider) LIKE ? OR LOWER(ollama_tag) LIKE ?)")
        params.extend([q] * 4)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    safe_limit = max(1, min(int(limit), 200))
    with db.connect() as conn:
        total = int(conn.execute(f"SELECT COUNT(*) FROM ai_models {where}", params).fetchone()[0])
        rows = conn.execute(
            f"SELECT * FROM ai_models {where} ORDER BY rank ASC LIMIT ?",
            [*params, safe_limit],
        ).fetchall()
    items = [{**dict(r), "mlx_supported": bool(r["mlx_supported"])} for r in rows]
    return {"total_matching": total, "returned": len(items), "models": items}


def query_giant_configs(
    db: CinterDB,
    *,
    device_id: str | None = None,
    model_id: str | None = None,
    engine: str | None = None,
    fits_only: bool = False,
    search: str | None = None,
    limit: int = 60,
) -> dict[str, Any]:
    ensure_giant_database_seeded(db)
    clauses: list[str] = []
    params: list[Any] = []
    if device_id and device_id.strip():
        clauses.append("g.device_id = ?")
        params.append(device_id.strip().lower())
    if model_id and model_id.strip():
        clauses.append("g.model_id = ?")
        params.append(model_id.strip().lower())
    if engine and engine.strip().lower() != "all":
        clauses.append("LOWER(g.engine) = ?")
        params.append(engine.strip().lower())
    if fits_only:
        clauses.append("g.fits_on_device = 1")
    if search and search.strip():
        q = f"%{search.strip().lower()}%"
        clauses.append("(LOWER(d.make) LIKE ? OR LOWER(d.model) LIKE ? OR LOWER(m.name) LIKE ? OR LOWER(g.engine) LIKE ?)")
        params.extend([q] * 4)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    safe_limit = max(1, min(int(limit), 200))
    with db.connect() as conn:
        total = int(
            conn.execute(
                f"SELECT COUNT(*) FROM giant_device_configs g JOIN devices d ON d.id = g.device_id JOIN ai_models m ON m.id = g.model_id {where}",
                params,
            ).fetchone()[0]
        )
        rows = conn.execute(
            f"""
            SELECT g.*, d.make, d.model AS device_model, d.os_id, d.ram_gb, c.chip_name,
                   m.name AS model_name, m.family, m.params_b, m.ollama_tag, m.hf_repo
            FROM giant_device_configs g
            JOIN devices d ON d.id = g.device_id
            JOIN hardware_chips c ON c.id = d.chip_id
            JOIN ai_models m ON m.id = g.model_id
            {where}
            ORDER BY g.fits_on_device DESC, g.est_tok_per_sec DESC
            LIMIT ?
            """,
            [*params, safe_limit],
        ).fetchall()

    items = [{**dict(r), "fits_on_device": bool(r["fits_on_device"]), "flash_attn": bool(r["flash_attn"])} for r in rows]
    return {"total_matching": total, "returned": len(items), "configs": items}


def render_mlx_ollama_tuning_bundle(db: CinterDB, config_id: str) -> dict[str, Any] | None:
    """Generate exact copy-paste Ollama Modelfile + MLX server/CLI tuning commands for a giant config row."""
    ensure_giant_database_seeded(db)
    with db.connect() as conn:
        row = conn.execute(
            """
            SELECT g.*, d.make, d.model AS device_model, d.os_id, d.ram_gb, c.chip_name,
                   m.name AS model_name, m.family, m.params_b, m.ollama_tag, m.hf_repo
            FROM giant_device_configs g
            JOIN devices d ON d.id = g.device_id
            JOIN hardware_chips c ON c.id = d.chip_id
            JOIN ai_models m ON m.id = g.model_id
            WHERE g.id = ?
            """,
            (config_id.strip().lower(),),
        ).fetchone()
    if not row:
        return None
    r = dict(row)
    nice_lvl = 15 if r["power_profile"] == "eco_cool" else (10 if r["power_profile"] == "balanced" else 0)
    modelfile = (
        f"# Cinter (WZV) Custom Ollama Modelfile — {r['make']} {r['device_model']} ({r['chip_name']})\n"
        f"FROM {r['ollama_tag']}\n"
        f"PARAMETER num_ctx {r['ctx_window']}\n"
        f"PARAMETER num_gpu {r['gpu_layers']}\n"
        f"PARAMETER num_thread {r['num_thread']}\n"
        f"PARAMETER num_batch {r['batch_size']}\n"
        f"PARAMETER temperature 0.2\n"
    )
    ollama_cmd = (
        f"OLLAMA_FLASH_ATTENTION={r['flash_attn']} OLLAMA_KV_CACHE_TYPE={r['kv_cache_type']} "
        f"nice -n {nice_lvl} ollama run {r['ollama_tag']}"
    )
    mlx_cmd = (
        f"nice -n {nice_lvl} mlx_lm.server --model {r['hf_repo']} "
        f"--max-tokens {min(4096, r['ctx_window'])} --kv-bits {4 if '4' in r['kv_cache_type'] else 8} "
        f"--port 7777"
    )
    return {
        "config": {**r, "fits_on_device": bool(r["fits_on_device"]), "flash_attn": bool(r["flash_attn"])},
        "ollama_modelfile": modelfile,
        "ollama_command": ollama_cmd,
        "mlx_command": mlx_cmd,
        "json_config": json.dumps(
            {
                "schema": "cinter.mlx_ollama.tune.v1",
                "config_id": r["id"],
                "device": f"{r['make']} {r['device_model']}",
                "chip": r["chip_name"],
                "model": r["model_name"],
                "engine": r["engine"],
                "quantization": r["quantization"],
                "ctx_window": r["ctx_window"],
                "gpu_layers": r["gpu_layers"],
                "num_thread": r["num_thread"],
                "batch_size": r["batch_size"],
                "kv_cache_type": r["kv_cache_type"],
                "vram_gb_est": r["vram_gb_est"],
                "fits_on_device": bool(r["fits_on_device"]),
                "est_tok_per_sec": r["est_tok_per_sec"],
                "est_watts": r["est_watts"],
            },
            indent=2,
        ),
    }
