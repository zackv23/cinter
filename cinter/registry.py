"""Top 100 AI Integrations Registry for Cinter (WZV) — Compression Cooling Technology.

Covers 100 real, leading AI models, inference routers, local runtimes, coding agents/CLIs,
agent frameworks, enterprise workflows, multimodal engines, and search/vector/observability tools.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class AIIntegration:
    rank: int
    id: str
    name: str
    vendor: str
    category: str
    protocol: str  # openai_compat | anthropic_messages | google_gemini | local_cli | local_http | mcp_proxy | rest_custom
    base_url: str
    default_model: str
    env_var: str
    input_cost_per_1m: float
    supports_proxy: bool
    integration_modes: tuple[str, ...]
    description: str
    cli_binary: str | None = None
    docs_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["integration_modes"] = list(self.integration_modes)
        return d


CATEGORIES: tuple[str, ...] = (
    "Frontier & Foundation APIs",
    "Inference & Model Routers",
    "Local Runtimes & Edge",
    "Coding Agents, IDEs & CLIs",
    "Agent Frameworks & SDKs",
    "Workflow & Enterprise AI",
    "Multimodal: Vision, Audio & Video",
    "Search, Vector & Observability",
)


def _build_top_100() -> tuple[AIIntegration, ...]:
    raw: list[tuple[Any, ...]] = [
        # =====================================================================
        # 1. FRONTIER & FOUNDATION APIs (18)
        # =====================================================================
        (
            "openai", "OpenAI", "OpenAI", "Frontier & Foundation APIs", "openai_compat",
            "https://api.openai.com/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "GPT-4.1, o3, and o4-mini frontier models cooled via Cinter Tier-0 cache & context compaction.",
            None, "https://platform.openai.com/docs",
        ),
        (
            "anthropic", "Anthropic Claude", "Anthropic", "Frontier & Foundation APIs", "anthropic_messages",
            "https://api.anthropic.com/v1", "claude-sonnet-4-6", "ANTHROPIC_API_KEY", 3.00, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Claude Opus, Sonnet, and Haiku with native /v1/messages compaction and tool-loop breaker.",
            None, "https://docs.anthropic.com",
        ),
        (
            "google-gemini", "Google Gemini", "Google DeepMind", "Frontier & Foundation APIs", "google_gemini",
            "https://generativelanguage.googleapis.com/v1beta", "gemini-2.5-pro", "GEMINI_API_KEY", 1.25, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Gemini 2.5 Pro & Flash long-context models paired with Cinter deterministic context-rot stripping.",
            None, "https://ai.google.dev/gemini-api/docs",
        ),
        (
            "xai-grok", "xAI Grok", "xAI", "Frontier & Foundation APIs", "openai_compat",
            "https://api.x.ai/v1", "grok-3", "XAI_API_KEY", 3.00, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Grok-3 & Grok-3-mini real-time reasoning models routed through Cinter OpenAI-compatible proxy.",
            None, "https://docs.x.ai",
        ),
        (
            "deepseek", "DeepSeek", "DeepSeek", "Frontier & Foundation APIs", "openai_compat",
            "https://api.deepseek.com/v1", "deepseek-reasoner", "DEEPSEEK_API_KEY", 0.55, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "DeepSeek-R1 & V3 reasoning models with Cinter prompt compaction and sub-ms repeat caching.",
            None, "https://api-docs.deepseek.com",
        ),
        (
            "mistral", "Mistral AI", "Mistral AI", "Frontier & Foundation APIs", "openai_compat",
            "https://api.mistral.ai/v1", "mistral-large-latest", "MISTRAL_API_KEY", 2.00, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Mistral Large, Codestral, and Pixtral via native OpenAI-compatible cooling proxy.",
            None, "https://docs.mistral.ai",
        ),
        (
            "meta-llama", "Meta Llama API", "Meta", "Frontier & Foundation APIs", "openai_compat",
            "https://api.llama.com/compat/v1", "Llama-4-Maverick-17B-128E-Instruct-FP8", "LLAMA_API_KEY", 0.40, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Official Meta Llama 4 Maverick & Scout API with Cinter context-rot reduction.",
            None, "https://llama.developer.meta.com",
        ),
        (
            "cohere", "Cohere", "Cohere", "Frontier & Foundation APIs", "openai_compat",
            "https://api.cohere.ai/compatibility/v1", "command-a-03-2025", "COHERE_API_KEY", 2.50, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Cohere Command A & Rerank enterprise RAG models cooled by Cinter dedup.",
            None, "https://docs.cohere.com",
        ),
        (
            "amazon-bedrock", "Amazon Bedrock", "AWS", "Frontier & Foundation APIs", "openai_compat",
            "https://bedrock-runtime.us-east-1.amazonaws.com", "us.anthropic.claude-sonnet-4-20250514-v1:0", "AWS_BEDROCK_API_KEY", 3.00, True,
            ("Drop-in Proxy", "SDK Config", "Env Export"),
            "AWS Bedrock multi-model foundation gateway cooled before cross-AZ token billing.",
            None, "https://docs.aws.amazon.com/bedrock",
        ),
        (
            "azure-openai", "Azure OpenAI", "Microsoft", "Frontier & Foundation APIs", "openai_compat",
            "https://YOUR-RESOURCE.openai.azure.com/openai/v1", "gpt-4.1", "AZURE_OPENAI_API_KEY", 2.00, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Enterprise Azure OpenAI Service deployments with Cinter governance, caching, and compaction.",
            None, "https://learn.microsoft.com/azure/ai-services/openai",
        ),
        (
            "google-vertex", "Google Vertex AI", "Google Cloud", "Frontier & Foundation APIs", "openai_compat",
            "https://us-central1-aiplatform.googleapis.com/v1beta1", "google/gemini-2.5-pro", "GOOGLE_CLOUD_ACCESS_TOKEN", 1.25, True,
            ("Drop-in Proxy", "SDK Config", "Env Export"),
            "Enterprise GCP Vertex AI Model Garden endpoint with Cinter compression layer.",
            None, "https://cloud.google.com/vertex-ai/docs",
        ),
        (
            "ibm-watsonx", "IBM watsonx.ai", "IBM", "Frontier & Foundation APIs", "openai_compat",
            "https://us-south.ml.cloud.ibm.com/ml/v1", "ibm/granite-3-8b-instruct", "WATSONX_API_KEY", 0.60, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "IBM Granite and watsonx enterprise models paired with Cinter audit trails.",
            None, "https://www.ibm.com/docs/en/watsonx",
        ),
        (
            "ai21-labs", "AI21 Labs Jamba", "AI21 Labs", "Frontier & Foundation APIs", "openai_compat",
            "https://api.ai21.com/studio/v1", "jamba-large-1.6", "AI21_API_KEY", 2.00, True,
            ("Direct API", "Drop-in Proxy"),
            "Jamba hybrid SSM-Transformer 256K models with Cinter context-rot trimming.",
            None, "https://docs.ai21.com",
        ),
        (
            "qwen-dashscope", "Alibaba Qwen", "Alibaba Cloud", "Frontier & Foundation APIs", "openai_compat",
            "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "qwen-max", "DASHSCOPE_API_KEY", 1.60, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Qwen 2.5/3 Max & Qwen-Coder models via DashScope OpenAI-compatible endpoint.",
            None, "https://www.alibabacloud.com/help/en/model-studio",
        ),
        (
            "zhipu-glm", "Zhipu AI GLM", "Zhipu AI", "Frontier & Foundation APIs", "openai_compat",
            "https://open.bigmodel.cn/api/paas/v4", "glm-4-plus", "ZHIPU_API_KEY", 1.40, True,
            ("Direct API", "Drop-in Proxy"),
            "GLM-4-Plus bilingual reasoning and tool-use models routed through Cinter.",
            None, "https://open.bigmodel.cn/dev/api",
        ),
        (
            "moonshot-kimi", "Moonshot Kimi", "Moonshot AI", "Frontier & Foundation APIs", "openai_compat",
            "https://api.moonshot.ai/v1", "kimi-k2-0711-preview", "MOONSHOT_API_KEY", 0.60, True,
            ("Direct API", "Drop-in Proxy"),
            "Kimi K2 ultra-long-context coding & agentic models cooled by Cinter compaction.",
            None, "https://platform.moonshot.ai/docs",
        ),
        (
            "01ai-yi", "01.AI Yi", "01.AI", "Frontier & Foundation APIs", "openai_compat",
            "https://api.lingyiwanwu.com/v1", "yi-lightning", "YI_API_KEY", 0.45, True,
            ("Direct API", "Drop-in Proxy"),
            "Yi-Lightning high-throughput foundation models with Tier-0 SQLite memoization.",
            None, "https://platform.01.ai/docs",
        ),
        (
            "minimax", "MiniMax", "MiniMax", "Frontier & Foundation APIs", "openai_compat",
            "https://api.minimaxi.chat/v1", "MiniMax-Text-01", "MINIMAX_API_KEY", 0.40, True,
            ("Direct API", "Drop-in Proxy"),
            "MiniMax 1M-context linear-attention models cooled against repetitive log bloat.",
            None, "https://www.minimax.io/platform/document",
        ),

        # =====================================================================
        # 2. INFERENCE & MODEL ROUTERS (15)
        # =====================================================================
        (
            "openrouter", "OpenRouter", "OpenRouter", "Inference & Model Routers", "openai_compat",
            "https://openrouter.ai/api/v1", "anthropic/claude-sonnet-4", "OPENROUTER_API_KEY", 3.00, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Unified router to 300+ models—supercharged with Cinter local Tier-0 cache & dedup.",
            None, "https://openrouter.ai/docs",
        ),
        (
            "groq", "Groq LPU", "Groq", "Inference & Model Routers", "openai_compat",
            "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile", "GROQ_API_KEY", 0.59, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Ultra-fast LPU inference paired with sub-millisecond Cinter local cache hits.",
            None, "https://console.groq.com/docs",
        ),
        (
            "together-ai", "Together AI", "Together AI", "Inference & Model Routers", "openai_compat",
            "https://api.together.xyz/v1", "meta-llama/Llama-3.3-70B-Instruct-Turbo", "TOGETHER_API_KEY", 0.88, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Open-weight model cloud with Cinter context compaction reducing input token spend.",
            None, "https://docs.together.ai",
        ),
        (
            "fireworks-ai", "Fireworks AI", "Fireworks AI", "Inference & Model Routers", "openai_compat",
            "https://api.fireworks.ai/inference/v1", "accounts/fireworks/models/deepseek-v3", "FIREWORKS_API_KEY", 0.90, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "FireAttention serverless & dedicated inference cooled by Cinter tool-loop breaker.",
            None, "https://docs.fireworks.ai",
        ),
        (
            "perplexity", "Perplexity Sonar", "Perplexity", "Inference & Model Routers", "openai_compat",
            "https://api.perplexity.ai", "sonar-pro", "PERPLEXITY_API_KEY", 3.00, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Web-grounded Sonar & Deep Research APIs memoized locally for repeat research queries.",
            None, "https://docs.perplexity.ai",
        ),
        (
            "cerebras", "Cerebras Inference", "Cerebras", "Inference & Model Routers", "openai_compat",
            "https://api.cerebras.ai/v1", "llama-3.3-70b", "CEREBRAS_API_KEY", 0.85, True,
            ("Direct API", "Drop-in Proxy"),
            "Wafer-scale 2,000+ tok/s inference combined with Cinter zero-token repeat hits.",
            None, "https://inference-docs.cerebras.ai",
        ),
        (
            "sambanova", "SambaNova Cloud", "SambaNova", "Inference & Model Routers", "openai_compat",
            "https://api.sambanova.ai/v1", "Meta-Llama-3.3-70B-Instruct", "SAMBANOVA_API_KEY", 0.60, True,
            ("Direct API", "Drop-in Proxy"),
            "RDU-accelerated inference cloud with Cinter payload compaction.",
            None, "https://docs.sambanova.ai",
        ),
        (
            "replicate", "Replicate", "Replicate", "Inference & Model Routers", "rest_custom",
            "https://api.replicate.com/v1", "meta/meta-llama-3-70b-instruct", "REPLICATE_API_TOKEN", 0.65, True,
            ("Direct API", "Drop-in Proxy"),
            "Run thousands of open-source LLM, image, and audio models with Cinter caching.",
            None, "https://replicate.com/docs",
        ),
        (
            "deepinfra", "DeepInfra", "DeepInfra", "Inference & Model Routers", "openai_compat",
            "https://api.deepinfra.com/v1/openai", "meta-llama/Llama-3.3-70B-Instruct", "DEEPINFRA_API_KEY", 0.35, True,
            ("Direct API", "Drop-in Proxy"),
            "Low-cost serverless open-model inference further compressed by Cinter.",
            None, "https://deepinfra.com/docs",
        ),
        (
            "anyscale", "Anyscale Endpoints", "Anyscale", "Inference & Model Routers", "openai_compat",
            "https://api.endpoints.anyscale.com/v1", "meta-llama/Meta-Llama-3-70B-Instruct", "ANYSCALE_API_KEY", 0.90, True,
            ("Direct API", "Drop-in Proxy"),
            "Ray-powered distributed LLM serving with Cinter context-rot elimination.",
            None, "https://docs.anyscale.com",
        ),
        (
            "baseten", "Baseten", "Baseten", "Inference & Model Routers", "openai_compat",
            "https://inference.baseten.co/v1", "deepseek-ai/DeepSeek-V3-0324", "BASETEN_API_KEY", 0.75, True,
            ("Direct API", "Drop-in Proxy"),
            "Truss high-performance dedicated model inference cooled by Cinter.",
            None, "https://docs.baseten.co",
        ),
        (
            "modal", "Modal AI", "Modal", "Inference & Model Routers", "openai_compat",
            "https://api.modal.com/v1", "vllm-custom-endpoint", "MODAL_TOKEN_ID", 0.50, True,
            ("Drop-in Proxy", "SDK Config"),
            "Serverless GPU containers for custom vLLM/SGLang models behind Cinter proxy.",
            None, "https://modal.com/docs",
        ),
        (
            "cloudflare-ai", "Cloudflare Workers AI", "Cloudflare", "Inference & Model Routers", "openai_compat",
            "https://api.cloudflare.com/client/v4/accounts/ACCOUNT_ID/ai/v1", "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "CLOUDFLARE_API_TOKEN", 0.25, True,
            ("Direct API", "Drop-in Proxy"),
            "Global edge GPU inference with Cinter local Tier-0 memoization.",
            None, "https://developers.cloudflare.com/workers-ai",
        ),
        (
            "huggingface", "Hugging Face Inference", "Hugging Face", "Inference & Model Routers", "openai_compat",
            "https://router.huggingface.co/v1", "Qwen/Qwen2.5-72B-Instruct", "HF_TOKEN", 0.50, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "Hugging Face Inference Router across 100K+ Hub models cooled by Cinter.",
            None, "https://huggingface.co/docs/inference-providers",
        ),
        (
            "nvidia-nim", "NVIDIA NIM", "NVIDIA", "Inference & Model Routers", "openai_compat",
            "https://integrate.api.nvidia.com/v1", "nvidia/llama-3.3-nemotron-super-49b-v1", "NVIDIA_API_KEY", 0.80, True,
            ("Direct API", "Drop-in Proxy", "SDK Config"),
            "TensorRT-LLM NIM microservices paired with Cinter silicon-to-agent cooling.",
            None, "https://docs.api.nvidia.com/nim",
        ),

        # =====================================================================
        # 3. LOCAL RUNTIMES & EDGE ENGINES (10)
        # =====================================================================
        (
            "ollama", "Ollama", "Ollama", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:11434/v1", "llama3.2", "OLLAMA_HOST", 0.00, True,
            ("Local HTTP", "CLI Runner", "Drop-in Proxy"),
            "Local LLM runner on macOS/Linux—Cinter cuts Apple Silicon heat & fan spin via E-core + Tier-0 cache.",
            "ollama", "https://github.com/ollama/ollama",
        ),
        (
            "lm-studio", "LM Studio", "LM Studio", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:1234/v1", "local-model", "LMSTUDIO_API_KEY", 0.00, True,
            ("Local HTTP", "Drop-in Proxy"),
            "Desktop GGUF/MLX model server cooled by Cinter context compaction & repeat memoization.",
            "lms", "https://lmstudio.ai/docs",
        ),
        (
            "llama-cpp", "llama.cpp Server", "ggml-org", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:8080/v1", "default", "LLAMA_CPP_API_KEY", 0.00, True,
            ("Local HTTP", "CLI Runner", "Drop-in Proxy"),
            "Bare-metal Metal/CUDA C++ inference server paired with Cinter E-core cooling.",
            "llama-server", "https://github.com/ggml-org/llama.cpp",
        ),
        (
            "vllm", "vLLM", "vLLM Project", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:8000/v1", "Qwen/Qwen2.5-Coder-32B-Instruct", "VLLM_API_KEY", 0.15, True,
            ("Local HTTP", "Drop-in Proxy"),
            "PagedAttention production serving engine amplified by Cinter upstream prompt compaction.",
            "vllm", "https://docs.vllm.ai",
        ),
        (
            "mlx-lm", "Apple MLX", "Apple", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:8080/v1", "mlx-community/Llama-3.2-3B-Instruct-4bit", "MLX_API_KEY", 0.00, True,
            ("Local HTTP", "CLI Runner", "Drop-in Proxy"),
            "Native Apple Silicon unified-memory inference cooled with Cinter nice/E-core scheduling.",
            "mlx_lm.server", "https://github.com/ml-explore/mlx-lm",
        ),
        (
            "jan-ai", "Jan AI", "Menlo Research", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:1337/v1", "llama3.2-3b-instruct", "JAN_API_KEY", 0.00, True,
            ("Local HTTP", "Drop-in Proxy"),
            "Open-source offline desktop AI assistant connected via Cinter local proxy.",
            None, "https://jan.ai/docs",
        ),
        (
            "localai", "LocalAI", "LocalAI", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:8080/v1", "gpt-4", "LOCALAI_API_KEY", 0.00, True,
            ("Local HTTP", "Drop-in Proxy"),
            "Self-hosted OpenAI drop-in replacement for text, audio, and vision cooled by Cinter.",
            None, "https://localai.io",
        ),
        (
            "gpt4all", "GPT4All", "Nomic AI", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:4891/v1", "Llama 3 8B Instruct", "GPT4ALL_API_KEY", 0.00, True,
            ("Local HTTP", "Drop-in Proxy"),
            "Privacy-first local CPU/GPU desktop models cooled via Cinter cache.",
            None, "https://docs.gpt4all.io",
        ),
        (
            "exo-labs", "Exo Distributed AI", "Exo Labs", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:52415/v1", "llama-3.2-3b", "EXO_API_KEY", 0.00, True,
            ("Local HTTP", "Drop-in Proxy"),
            "Home-cluster distributed Apple Silicon inference cooled with Cinter Tier-0 cache.",
            "exo", "https://github.com/exo-explore/exo",
        ),
        (
            "sglang", "SGLang", "LMSYS", "Local Runtimes & Edge", "local_http",
            "http://127.0.0.1:30000/v1", "default", "SGLANG_API_KEY", 0.15, True,
            ("Local HTTP", "Drop-in Proxy"),
            "RadixAttention structured-generation runtime paired with Cinter client-side dedup.",
            None, "https://docs.sglang.ai",
        ),

        # =====================================================================
        # 4. CODING AGENTS, IDEs & CLIs (16)
        # =====================================================================
        (
            "claude-code", "Claude Code", "Anthropic", "Coding Agents, IDEs & CLIs", "local_cli",
            "http://127.0.0.1:8100", "claude-sonnet-4-6", "ANTHROPIC_API_KEY", 3.00, True,
            ("CLI Runner", "Drop-in Proxy", "Env Export"),
            "Anthropic terminal coding agent—natively runnable inside Cinter Terminal & cooled via ANTHROPIC_BASE_URL.",
            "claude", "https://docs.anthropic.com/en/docs/claude-code",
        ),
        (
            "antigravity-agy", "Antigravity (agy)", "Google DeepMind", "Coding Agents, IDEs & CLIs", "local_cli",
            "http://127.0.0.1:8100/v1", "gemini-2.5-pro", "GEMINI_API_KEY", 1.25, True,
            ("CLI Runner", "Drop-in Proxy", "Env Export"),
            "Google Antigravity agentic CLI—natively runnable inside Cinter Terminal with Tier-0 cache & E-core cool.",
            "agy", "https://antigravity.google",
        ),
        (
            "cursor", "Cursor IDE", "Anysphere", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "OPENAI_API_KEY", 3.00, True,
            ("Drop-in Proxy", "IDE Config"),
            "AI-first code editor—point Cursor OpenAI Base URL at Cinter :8100/v1 for instant token & loop cooling.",
            "cursor", "https://docs.cursor.com",
        ),
        (
            "windsurf", "Windsurf (Codeium)", "Codeium", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "OPENAI_API_KEY", 2.50, True,
            ("Drop-in Proxy", "IDE Config"),
            "Cascade agentic IDE integrated with Cinter cooling proxy & tool-call deduplication.",
            "windsurf", "https://docs.windsurf.com",
        ),
        (
            "github-copilot", "GitHub Copilot", "GitHub / Microsoft", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "https://api.githubcopilot.com", "gpt-4.1", "GITHUB_TOKEN", 2.00, True,
            ("Drop-in Proxy", "IDE Config"),
            "Enterprise Copilot Chat & Agent Mode paired with Cinter MCP & context compaction.",
            "gh", "https://docs.github.com/copilot",
        ),
        (
            "openai-codex-cli", "OpenAI Codex CLI", "OpenAI", "Coding Agents, IDEs & CLIs", "local_cli",
            "http://127.0.0.1:8100/v1", "o4-mini", "OPENAI_API_KEY", 1.10, True,
            ("CLI Runner", "Drop-in Proxy", "Env Export"),
            "OpenAI terminal coding agent routed through Cinter OPENAI_BASE_URL for Tier-0 cache & loop break.",
            "codex", "https://github.com/openai/codex",
        ),
        (
            "gemini-cli", "Google Gemini CLI", "Google", "Coding Agents, IDEs & CLIs", "local_cli",
            "http://127.0.0.1:8100/v1", "gemini-2.5-pro", "GEMINI_API_KEY", 1.25, True,
            ("CLI Runner", "Drop-in Proxy", "Env Export"),
            "Open-source Gemini terminal agent executed and cooled inside Cinter.",
            "gemini", "https://github.com/google-gemini/gemini-cli",
        ),
        (
            "cline", "Cline", "Cline Bot", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "OPENROUTER_API_KEY", 3.00, True,
            ("Drop-in Proxy", "IDE Config"),
            "Autonomous VS Code coding agent—eliminates repeated file-read bloat via Cinter proxy.",
            None, "https://docs.cline.bot",
        ),
        (
            "roo-code", "Roo Code", "Roo Veterinary", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "OPENROUTER_API_KEY", 3.00, True,
            ("Drop-in Proxy", "IDE Config"),
            "Multi-mode VS Code coding agent configured with Cinter OpenAI-compatible cooling endpoint.",
            None, "https://docs.roocode.com",
        ),
        (
            "aider", "Aider", "Paul Gauthier", "Coding Agents, IDEs & CLIs", "local_cli",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "ANTHROPIC_API_KEY", 3.00, True,
            ("CLI Runner", "Drop-in Proxy", "Env Export"),
            "Git-native AI pair programmer—route Aider via Cinter proxy to strip repetitive diff context.",
            "aider", "https://aider.chat/docs",
        ),
        (
            "continue-dev", "Continue.dev", "Continue", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "IDE Config"),
            "Open-source IDE autopilot with drop-in Cinter apiBase configuration.",
            None, "https://docs.continue.dev",
        ),
        (
            "goose-ai", "Goose", "Block", "Coding Agents, IDEs & CLIs", "local_cli",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "ANTHROPIC_API_KEY", 3.00, True,
            ("CLI Runner", "Drop-in Proxy", "Env Export"),
            "Open-source extensible developer agent cooled by Cinter local runner & proxy.",
            "goose", "https://block.github.io/goose",
        ),
        (
            "devin", "Devin", "Cognition AI", "Coding Agents, IDEs & CLIs", "rest_custom",
            "https://api.devin.ai/v1", "devin-v2", "DEVIN_API_KEY", 5.00, False,
            ("Direct API", "Env Export"),
            "Autonomous software engineer API integrated with Cinter prompt pre-compaction.",
            None, "https://docs.devin.ai",
        ),
        (
            "replit-agent", "Replit Agent", "Replit", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "REPLIT_API_KEY", 3.00, True,
            ("Drop-in Proxy", "Env Export"),
            "Full-stack cloud app builder integrated with Cinter compression proxy.",
            None, "https://docs.replit.com",
        ),
        (
            "bolt-new", "Bolt.new", "StackBlitz", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "ANTHROPIC_API_KEY", 3.00, True,
            ("Drop-in Proxy", "Env Export"),
            "Browser full-stack AI app generator—Cinter cuts iterative rebuild token burn.",
            None, "https://support.bolt.new",
        ),
        (
            "lovable", "Lovable", "Lovable", "Coding Agents, IDEs & CLIs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "OPENAI_API_KEY", 3.00, True,
            ("Drop-in Proxy", "Env Export"),
            "AI full-stack product engineer paired with Cinter context compaction.",
            None, "https://docs.lovable.dev",
        ),

        # =====================================================================
        # 5. AGENT FRAMEWORKS & SDKs (14)
        # =====================================================================
        (
            "langchain", "LangChain", "LangChain", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Most widely deployed LLM framework—set base_url=http://127.0.0.1:8100/v1 on ChatOpenAI.",
            None, "https://python.langchain.com/docs",
        ),
        (
            "langgraph", "LangGraph", "LangChain", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "claude-sonnet-4-6", "OPENAI_API_KEY", 3.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Stateful cyclic multi-agent graphs—Cinter breaks runaway graph retry loops automatically.",
            None, "https://langchain-ai.github.io/langgraph",
        ),
        (
            "crewai", "CrewAI", "CrewAI", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Role-based multi-agent crews—Cinter deduplicates redundant cross-agent context handoffs.",
            None, "https://docs.crewai.com",
        ),
        (
            "autogen", "Microsoft AutoGen", "Microsoft", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Conversational multi-agent runtime cooled against chat-history explosion.",
            None, "https://microsoft.github.io/autogen",
        ),
        (
            "semantic-kernel", "Semantic Kernel", "Microsoft", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Enterprise C#/Python AI orchestration SDK pointing at Cinter cooling gateway.",
            None, "https://learn.microsoft.com/semantic-kernel",
        ),
        (
            "llamaindex", "LlamaIndex", "LlamaIndex", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Data & RAG agent framework—Cinter compacts redundant retrieved chunks before dispatch.",
            None, "https://docs.llamaindex.ai",
        ),
        (
            "pydantic-ai", "PydanticAI", "Pydantic", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Type-safe Python agent framework integrated cleanly via OpenAIModel base_url.",
            None, "https://ai.pydantic.dev",
        ),
        (
            "openai-agents-sdk", "OpenAI Agents SDK", "OpenAI", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Official OpenAI handoff & guardrail SDK routed through Cinter for Tier-0 cache & dedup.",
            None, "https://openai.github.io/openai-agents-python",
        ),
        (
            "anthropic-agent-sdk", "Anthropic Agent SDK", "Anthropic", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100", "claude-sonnet-4-6", "ANTHROPIC_API_KEY", 3.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Claude Agent SDK connected directly to Cinter /v1/messages cooling proxy.",
            None, "https://docs.anthropic.com",
        ),
        (
            "google-adk", "Google ADK", "Google", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gemini-2.5-pro", "GEMINI_API_KEY", 1.25, True,
            ("Drop-in Proxy", "SDK Config"),
            "Google Agent Development Kit paired with Cinter multi-agent cooling & telemetry.",
            None, "https://google.github.io/adk-docs",
        ),
        (
            "haystack", "deepset Haystack", "deepset", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Production RAG & document pipelines cooled via Cinter OpenAI generator api_base_url.",
            None, "https://docs.haystack.deepset.ai",
        ),
        (
            "dspy", "DSPy", "Stanford NLP", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "openai/gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Declarative prompt-compilation framework—Cinter Tier-0 cache accelerates optimizer sweeps.",
            None, "https://dspy.ai",
        ),
        (
            "smolagents", "Hugging Face Smolagents", "Hugging Face", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "Qwen/Qwen2.5-Coder-32B-Instruct", "HF_TOKEN", 0.50, True,
            ("Drop-in Proxy", "SDK Config"),
            "Lightweight code-acting agents connected through Cinter OpenAIServerModel.",
            None, "https://huggingface.co/docs/smolagents",
        ),
        (
            "mastra", "Mastra", "Mastra AI", "Agent Frameworks & SDKs", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "TypeScript AI agent & workflow framework routed via Cinter OpenAI-compatible proxy.",
            None, "https://mastra.ai/docs",
        ),

        # =====================================================================
        # 6. WORKFLOW & ENTERPRISE AI (10)
        # =====================================================================
        (
            "n8n-ai", "n8n AI Agents", "n8n", "Workflow & Enterprise AI", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "OPENAI_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Visual workflow automation—point n8n OpenAI credential Base URL to Cinter :8100/v1.",
            None, "https://docs.n8n.io/advanced-ai",
        ),
        (
            "zapier-ai", "Zapier AI / Central", "Zapier", "Workflow & Enterprise AI", "rest_custom",
            "https://hooks.zapier.com/hooks/catch", "zapier-agent", "ZAPIER_NLA_API_KEY", 1.50, True,
            ("Drop-in Proxy", "Env Export"),
            "6,000+ app automations connected with Cinter webhook compaction & Tier-0 caching.",
            None, "https://zapier.com/ai",
        ),
        (
            "make-ai", "Make.com AI", "Make", "Workflow & Enterprise AI", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "MAKE_API_KEY", 2.00, True,
            ("Drop-in Proxy", "Env Export"),
            "Visual enterprise automation scenarios calling Cinter HTTP proxy endpoint.",
            None, "https://www.make.com/en/help/ai",
        ),
        (
            "dify", "Dify", "LangGenius", "Workflow & Enterprise AI", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "DIFY_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Open-source LLMOps & visual agent builder with Cinter added as Custom OpenAI-API-compatible model.",
            None, "https://docs.dify.ai",
        ),
        (
            "flowise", "FlowiseAI", "Flowise", "Workflow & Enterprise AI", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "FLOWISE_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Drag-and-drop LangChain agent flows routed through Cinter local proxy.",
            None, "https://docs.flowiseai.com",
        ),
        (
            "langflow", "Langflow", "DataStax", "Workflow & Enterprise AI", "mcp_proxy",
            "http://127.0.0.1:8100/v1", "gpt-4.1", "LANGFLOW_API_KEY", 2.00, True,
            ("Drop-in Proxy", "SDK Config"),
            "Visual RAG & multi-agent IDE configured with Cinter cooling gateway.",
            None, "https://docs.langflow.org",
        ),
        (
            "m365-copilot", "Microsoft 365 Copilot", "Microsoft", "Workflow & Enterprise AI", "mcp_proxy",
            "https://graph.microsoft.com/v1.0", "copilot-studio", "M365_COPILOT_TOKEN", 3.00, True,
            ("Drop-in Proxy", "Env Export"),
            "Enterprise Copilot Studio custom connectors cooled by Cinter compression middleware.",
            None, "https://learn.microsoft.com/microsoft-copilot-studio",
        ),
        (
            "salesforce-agentforce", "Salesforce Agentforce", "Salesforce", "Workflow & Enterprise AI", "rest_custom",
            "https://api.salesforce.com/einstein/ai-agent/v1", "agentforce-atlas", "SALESFORCE_ACCESS_TOKEN", 3.00, True,
            ("Direct API", "Drop-in Proxy"),
            "CRM autonomous agents paired with Cinter pre-dispatch context deduplication.",
            None, "https://developer.salesforce.com/docs/einstein/genai",
        ),
        (
            "notion-ai", "Notion AI", "Notion", "Workflow & Enterprise AI", "rest_custom",
            "https://api.notion.com/v1", "notion-ai-workspace", "NOTION_API_KEY", 2.00, False,
            ("Direct API", "Env Export"),
            "Workspace knowledge & doc automation paired with Cinter markdown compaction.",
            None, "https://developers.notion.com",
        ),
        (
            "glean", "Glean Enterprise AI", "Glean", "Workflow & Enterprise AI", "rest_custom",
            "https://api.glean.com/rest/api/v1", "glean-assistant", "GLEAN_API_KEY", 2.50, True,
            ("Direct API", "Drop-in Proxy"),
            "Enterprise work AI search & agents cooled via Cinter repeat-query memoization.",
            None, "https://developers.glean.com",
        ),

        # =====================================================================
        # 7. MULTIMODAL: VISION, AUDIO & VIDEO (10)
        # =====================================================================
        (
            "elevenlabs", "ElevenLabs", "ElevenLabs", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.elevenlabs.io/v1", "eleven_multilingual_v2", "ELEVENLABS_API_KEY", 1.80, False,
            ("Direct API", "SDK Config"),
            "Voice AI & Conversational Agents—Cinter deduplicates repeated TTS prompts in Tier-0 cache.",
            None, "https://elevenlabs.io/docs",
        ),
        (
            "openai-whisper", "OpenAI Whisper", "OpenAI", "Multimodal: Vision, Audio & Video", "openai_compat",
            "https://api.openai.com/v1", "whisper-1", "OPENAI_API_KEY", 0.60, True,
            ("Direct API", "Drop-in Proxy"),
            "Speech-to-text transcription paired with Cinter transcript noise compaction.",
            None, "https://platform.openai.com/docs/guides/speech-to-text",
        ),
        (
            "deepgram", "Deepgram Nova", "Deepgram", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.deepgram.com/v1", "nova-3", "DEEPGRAM_API_KEY", 0.45, False,
            ("Direct API", "SDK Config"),
            "Real-time voice STT & Voice Agent API cooled with Cinter transcript compression.",
            None, "https://developers.deepgram.com",
        ),
        (
            "assemblyai", "AssemblyAI", "AssemblyAI", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.assemblyai.com/v2", "universal-2", "ASSEMBLYAI_API_KEY", 0.50, False,
            ("Direct API", "SDK Config"),
            "Speech intelligence & LeMUR LLM analysis routed through Cinter compaction.",
            None, "https://www.assemblyai.com/docs",
        ),
        (
            "runway", "Runway Gen-4", "Runway", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.dev.runwayml.com/v1", "gen4_turbo", "RUNWAYML_API_SECRET", 4.00, False,
            ("Direct API", "SDK Config"),
            "Generative video production API—Cinter caches deterministic prompt-to-shot specs.",
            None, "https://docs.dev.runwayml.com",
        ),
        (
            "kling-ai", "Kling AI", "Kuaishou", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.klingai.com/v1", "kling-v2-master", "KLING_API_KEY", 3.50, False,
            ("Direct API", "SDK Config"),
            "Cinema-grade AI video generation integrated with Cinter prompt optimization.",
            None, "https://docs.qingque.cn",
        ),
        (
            "openai-sora", "OpenAI Sora", "OpenAI", "Multimodal: Vision, Audio & Video", "openai_compat",
            "https://api.openai.com/v1", "sora", "OPENAI_API_KEY", 5.00, True,
            ("Direct API", "Drop-in Proxy"),
            "World-simulator video generation paired with Cinter prompt compaction & caching.",
            None, "https://openai.com/sora",
        ),
        (
            "stability-ai", "Stability AI", "Stability AI", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.stability.ai/v2beta", "sd3.5-large", "STABILITY_API_KEY", 2.00, False,
            ("Direct API", "SDK Config"),
            "Stable Diffusion 3.5 & Stable Audio APIs with Cinter Tier-0 prompt deduplication.",
            None, "https://platform.stability.ai/docs",
        ),
        (
            "black-forest-flux", "Black Forest Labs Flux", "Black Forest Labs", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.bfl.ai/v1", "flux-pro-1.1-ultra", "BFL_API_KEY", 2.50, False,
            ("Direct API", "SDK Config"),
            "FLUX.1 Pro Ultra image generation cooled against redundant batch regeneration.",
            None, "https://docs.bfl.ml",
        ),
        (
            "suno", "Suno AI", "Suno", "Multimodal: Vision, Audio & Video", "rest_custom",
            "https://api.suno.ai/v1", "suno-v4.5", "SUNO_API_KEY", 2.00, False,
            ("Direct API", "SDK Config"),
            "Generative music & audio composition integrated with Cinter prompt caching.",
            None, "https://suno.com",
        ),

        # =====================================================================
        # 8. SEARCH, VECTOR & OBSERVABILITY (7)
        # =====================================================================
        (
            "tavily", "Tavily Search AI", "Tavily", "Search, Vector & Observability", "rest_custom",
            "https://api.tavily.com", "tavily-search-advanced", "TAVILY_API_KEY", 1.00, True,
            ("Direct API", "Drop-in Proxy"),
            "Agent-native web search—Cinter memoizes identical search tool calls & compacts snippets.",
            None, "https://docs.tavily.com",
        ),
        (
            "exa-ai", "Exa Neural Search", "Exa", "Search, Vector & Observability", "rest_custom",
            "https://api.exa.ai", "exa-neural", "EXA_API_KEY", 1.20, True,
            ("Direct API", "Drop-in Proxy"),
            "Neural web search & contents API paired with Cinter context-rot trimming.",
            None, "https://docs.exa.ai",
        ),
        (
            "firecrawl", "Firecrawl", "Mendable", "Search, Vector & Observability", "rest_custom",
            "https://api.firecrawl.dev/v1", "firecrawl-scrape", "FIRECRAWL_API_KEY", 1.00, True,
            ("Direct API", "Drop-in Proxy"),
            "LLM-ready web scraping—Cinter strips boilerplate nav/footer repetition before model ingest.",
            None, "https://docs.firecrawl.dev",
        ),
        (
            "pinecone", "Pinecone Vector DB", "Pinecone", "Search, Vector & Observability", "rest_custom",
            "https://api.pinecone.io", "llama-text-embed-v2", "PINECONE_API_KEY", 0.40, False,
            ("Direct API", "SDK Config"),
            "Serverless vector retrieval paired with Cinter post-retrieval chunk deduplication.",
            None, "https://docs.pinecone.io",
        ),
        (
            "weaviate", "Weaviate", "Weaviate", "Search, Vector & Observability", "rest_custom",
            "http://127.0.0.1:8080/v1", "weaviate-hybrid", "WEAVIATE_API_KEY", 0.30, False,
            ("Direct API", "SDK Config"),
            "Hybrid vector & BM25 AI database cooled via Cinter Tier-0 query caching.",
            None, "https://weaviate.io/developers/weaviate",
        ),
        (
            "qdrant", "Qdrant", "Qdrant", "Search, Vector & Observability", "rest_custom",
            "http://127.0.0.1:6333", "qdrant-vector", "QDRANT_API_KEY", 0.25, False,
            ("Direct API", "SDK Config"),
            "Rust-powered high-speed vector search paired with Cinter RAG context compaction.",
            None, "https://qdrant.tech/documentation",
        ),
        (
            "langsmith", "LangSmith", "LangChain", "Search, Vector & Observability", "rest_custom",
            "https://api.smith.langchain.com", "langsmith-trace", "LANGSMITH_API_KEY", 0.50, True,
            ("Direct API", "Env Export"),
            "LLM tracing & evaluation platform—export Cinter Plain vs. Cool A/B spans side-by-side.",
            None, "https://docs.smith.langchain.com",
        ),
    ]

    assert len(raw) == 100, f"Expected exactly 100 AI integrations, got {len(raw)}"
    items: list[AIIntegration] = []
    seen_ids: set[str] = set()
    for idx, row in enumerate(raw, start=1):
        pid = row[0]
        assert pid not in seen_ids, f"Duplicate integration id: {pid}"
        seen_ids.add(pid)
        items.append(
            AIIntegration(
                rank=idx,
                id=row[0],
                name=row[1],
                vendor=row[2],
                category=row[3],
                protocol=row[4],
                base_url=row[5],
                default_model=row[6],
                env_var=row[7],
                input_cost_per_1m=row[8],
                supports_proxy=row[9],
                integration_modes=row[10],
                description=row[11],
                cli_binary=row[12],
                docs_url=row[13],
            )
        )
    return tuple(items)


TOP_100_AIS: tuple[AIIntegration, ...] = _build_top_100()
TOP_100_BY_ID: dict[str, AIIntegration] = {item.id: item for item in TOP_100_AIS}


def get_integration(provider_id: str) -> AIIntegration | None:
    return TOP_100_BY_ID.get(provider_id.strip().lower())


def list_integrations(
    *,
    category: str | None = None,
    protocol: str | None = None,
    search: str | None = None,
    proxy_only: bool = False,
) -> list[AIIntegration]:
    out: list[AIIntegration] = []
    q = (search or "").strip().lower()
    cat = (category or "").strip().lower()
    proto = (protocol or "").strip().lower()
    for item in TOP_100_AIS:
        if cat and cat != "all" and item.category.lower() != cat:
            continue
        if proto and proto != "all" and item.protocol.lower() != proto:
            continue
        if proxy_only and not item.supports_proxy:
            continue
        if q:
            hay = f"{item.rank} {item.id} {item.name} {item.vendor} {item.category} {item.default_model} {item.description} {item.protocol}".lower()
            if q not in hay:
                continue
        out.append(item)
    return out


def category_counts() -> dict[str, int]:
    counts: dict[str, int] = {c: 0 for c in CATEGORIES}
    for item in TOP_100_AIS:
        counts[item.category] = counts.get(item.category, 0) + 1
    return counts


def build_integration_snippets(item: AIIntegration, host_url: str = "http://127.0.0.1:8100") -> dict[str, str]:
    """Generate ready-to-paste Cinter cooling integration configs for any of the Top 100 AIs."""
    host = host_url.rstrip("/")
    proxy_v1 = f"{host}/v1"

    if item.protocol == "anthropic_messages" or item.id in {"claude-code", "anthropic-agent-sdk"}:
        shell_snippet = (
            f"# Route {item.name} through Cinter Compression Cooling Proxy\n"
            f"export ANTHROPIC_BASE_URL=\"{host}\"\n"
            f"export {item.env_var}=\"${{{item.env_var}:-your-api-key}}\"\n"
            + (f"{item.cli_binary} -p \"Audit latency spikes\"\n" if item.cli_binary else "")
        )
        python_snippet = (
            "import httpx\n\n"
            f"# Native Anthropic /v1/messages via Cinter Compression Cooling\n"
            f"resp = httpx.post(\n"
            f"    \"{host}/v1/messages\",\n"
            f"    headers={{\"x-api-key\": \"YOUR_KEY\", \"X-Cinter-Provider\": \"{item.id}\"}},\n"
            f"    json={{\"model\": \"{item.default_model}\", \"max_tokens\": 512, \"messages\": [{{\"role\": \"user\", \"content\": \"Summarize logs\"}}]}},\n"
            f")\n"
            f"print(resp.json())\n"
        )
        curl_snippet = (
            f"curl -sS {host}/v1/messages \\\n"
            f"  -H 'Content-Type: application/json' \\\n"
            f"  -H 'X-Cinter-Provider: {item.id}' \\\n"
            f"  -d '{{\"model\": \"{item.default_model}\", \"max_tokens\": 256, \"messages\": [{{\"role\": \"user\", \"content\": \"Define compression cooling.\"}}]}}'"
        )
    else:
        shell_snippet = (
            f"# Route {item.name} through Cinter Universal OpenAI-Compatible Cooling Proxy\n"
            f"export OPENAI_BASE_URL=\"{proxy_v1}\"\n"
            f"export CINTER_PROVIDER=\"{item.id}\"\n"
            f"export {item.env_var}=\"${{{item.env_var}:-your-api-key}}\"\n"
            + (f"{item.cli_binary} --version\n" if item.cli_binary else "")
        )
        python_snippet = (
            "import httpx\n\n"
            f"# Universal Cinter Proxy -> {item.name} ({item.default_model})\n"
            f"resp = httpx.post(\n"
            f"    \"{proxy_v1}/chat/completions\",\n"
            f"    headers={{\"Authorization\": \"Bearer YOUR_KEY\", \"X-Cinter-Provider\": \"{item.id}\"}},\n"
            f"    json={{\n"
            f"        \"model\": \"{item.id}/{item.default_model}\",\n"
            f"        \"messages\": [{{\"role\": \"user\", \"content\": \"Analyze deployment logs\"}}],\n"
            f"    }},\n"
            f")\n"
            f"print(resp.json())\n"
        )
        curl_snippet = (
            f"curl -sS {proxy_v1}/chat/completions \\\n"
            f"  -H 'Content-Type: application/json' \\\n"
            f"  -H 'X-Cinter-Provider: {item.id}' \\\n"
            f"  -d '{{\"model\": \"{item.id}/{item.default_model}\", \"messages\": [{{\"role\": \"user\", \"content\": \"Define compression cooling.\"}}]}}'"
        )

    ide_json = (
        "{\n"
        f"  \"cinter_provider\": \"{item.id}\",\n"
        f"  \"name\": \"{item.name} (Cinter Cooled)\",\n"
        f"  \"apiBase\": \"{proxy_v1}\",\n"
        f"  \"model\": \"{item.id}/{item.default_model}\",\n"
        "  \"headers\": {\n"
        f"    \"X-Cinter-Provider\": \"{item.id}\",\n"
        "    \"X-Cinter-Mode\": \"CINTER_FULL\"\n"
        "  }\n"
        "}"
    )

    return {
        "provider_id": item.id,
        "provider_name": item.name,
        "proxy_openai_url": f"{proxy_v1}/chat/completions",
        "proxy_anthropic_url": f"{host}/v1/messages",
        "shell": shell_snippet,
        "python": python_snippet,
        "curl": curl_snippet,
        "ide_json": ide_json,
    }
