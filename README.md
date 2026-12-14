# Cinter (WZV) — Top 100 AI Compression Cooling Platform

**Silicon × Runtime × Agents → 1 Verified Signal.**

Cinter is a full-stack **Universal AI Compression Cooling Platform** integrating with the **Top 100 AI** models, inference routers, local runtimes, coding agents/IDEs, agent frameworks, enterprise workflows, multimodal APIs, and vector/search tools—controlled by **4 independent Plain/Pure toggle switches**.

## Brand Assets
- Vector Gestalt Mark: [assets/cinter_logo.svg](assets/cinter_logo.svg)
- Cool-Blue Brand Mark: [assets/cinter_logo.jpg](assets/cinter_logo.jpg)
- One-Page Executive Brochure: [Cinter_One_Page_Brochure.pdf](Cinter_One_Page_Brochure.pdf)

## 4 Independent Plain/Pure Toggle Switches
1. **Tier-0 Cache (`tier0_cache`)** — SQLite WAL content-hash memoization (`0` tokens, `<1 ms` on repeat API/agent/CLI calls).
2. **Context Compaction (`context_compaction`)** — Deterministic chat/log/RAG deduplication & separator stripping prior to model dispatch (preserves fenced code blocks and structural JSON verbatim).
3. **Tool-Call Dedup (`tool_dedup`)** — Coalesces duplicate read-only tool calls and trips a circuit breaker after `>2` consecutive identical retries (mutating writes are never dropped).
4. **E-Core Cool (`ecore_cool`)** — Low-priority `nice -n 10` scheduling to cut thermal/power overhead on Apple Silicon.

## Broad-Based Full App Architecture (Top 100 AI + Top 100 Devices + Top 5 OS)
1. **Top 100 AI Hub (`/api/integrations`)** — All 100 curated AI platforms across 8 categories (Frontier APIs, Inference Routers, Local Runtimes, Coding Agents/IDEs/CLIs, Agent Frameworks, Enterprise Workflows, Multimodal, Search/Vector/Observability) with live local runtime probing (`/api/integrations/probe`), local masked key management, and 1-click Shell/Python/cURL/IDE setup snippets.
2. **Top 100 Devices & Top 5 OS SQL Engine (`/api/devices`, `/api/os`, `/api/chips`, `/api/devices/analytics`, `/api/devices/autodetect`, `/api/devices/profile`)** — Normalized SQLite WAL tables (`operating_systems`, `hardware_chips`, `devices`, `device_active_config`) covering **30 Phones, 20 Tablets, 30 Laptops, and 20 Desktops** across **macOS, Windows, iOS/iPadOS, Android, and Linux** with full make, model, chip, CPU, GPU, RAM, storage, display, and thermal specs. Includes real host + browser auto-detection, a global Auto-Detect dropdown, and full granular Manual Override config + responsive Mobile/Tablet/Laptop/Desktop UI layouts.
3. **Universal Drop-In Cooling Proxy (`/v1/chat/completions`, `/v1/messages`, `/v1/models`)** — Point Cursor, Windsurf, Cline, Roo Code, Claude Code, Codex CLI, LangChain, CrewAI, AutoGen, LlamaIndex, PydanticAI, n8n, or Dify directly at `http://127.0.0.1:8100/v1` (or `http://127.0.0.1:8100` for Anthropic) to cool any upstream AI with zero code rewrites.
4. **Universal Playground & Multi-AI Arena (`/api/ai/dispatch`, `/api/ai/compare`)** — Dispatch to any of the 100 AIs or fan out in parallel across up to 8 AIs simultaneously to compare Plain vs. Cinter token savings, cache hits, latency, and exact per-provider USD cost.
5. **Multi-AI Compression Pipelines (`/api/pipelines`)** — Chain multiple AIs (e.g., OpenAI → Anthropic → Gemini, Perplexity → Claude Code → DeepSeek, Ollama → MLX → llama.cpp) with automatic compaction and Tier-0 memoization at every hop.
6. **Embedded Local Terminal (`/api/terminal/exec`, `/api/terminal/ab`)** — Invoke local `claude`, `agy`, `shell`, and detected AI CLIs (`ollama`, `codex`, `gemini`, `aider`, `goose`) with live Plain vs. Cold vs. Warm A/B measurement.
7. **Paired A/B Benchmarks & Fleet ROI (`/api/benchmarks/*`, `/api/roi/calculate`)** — Reproducible 6-Mode Ablation Matrix, VC Markdown/JSON exports, and Top 100 Fleet ROI Calculator.

## Run Locally
```bash
cd /Users/zack/developer/cinter
.venv/bin/python -m cinter.cli serve --host 127.0.0.1 --port 8100
```
Open `http://127.0.0.1:8100`.

## CLI Commands & Tests
```bash
# List or search the Top 100 AI integrations
.venv/bin/python -m cinter.cli providers --search deepseek

# Dispatch a prompt through Cinter to any of the Top 100 AIs
.venv/bin/python -m cinter.cli dispatch openai "Summarize deployment latency spikes"

# Run full unit & API integration test suite
.venv/bin/python -m unittest discover -s tests -v

# Run paired A/B benchmark and save VC Markdown report
.venv/bin/python -m cinter.cli benchmark --save-md benchmarks/baseline_report.md
```
