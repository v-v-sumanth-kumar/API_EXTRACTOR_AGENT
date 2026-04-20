# AI API Extractor Agent v2 — Multi-Agent Architecture

An autonomous multi-agent system that analyzes any GitHub repository and extracts all API endpoints with request/response schemas.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Orchestrator                       │
│  Sequences sub-agents, passes context between them   │
└──────────┬──────────────┬──────────────┬────────────┘
           │              │              │
    ┌──────▼──────┐ ┌─────▼──────┐ ┌────▼───────────┐
    │  Discovery  │ │   Route    │ │    Schema       │
    │   Agent     │ │   Agent    │ │    Agent        │
    │             │ │            │ │  (batched)      │
    │ Explores    │ │ Reads route│ │ Reads models +  │
    │ repo tree,  │ │ files,     │ │ handlers,       │
    │ finds stack │ │ extracts   │ │ builds req/res  │
    │ & key files │ │ endpoints  │ │ schemas         │
    └─────────────┘ └────────────┘ └─────────────────┘
```

Each sub-agent runs in a **ReAct loop** (Reason → Act → Observe → Repeat):

| Tool | Purpose |
|------|---------|
| `list_directory` | Explore repo file structure |
| `read_file` | Read source code files |
| `search_files` | Grep regex patterns across the codebase |
| `done` | Return final result and exit the loop |

## LLM: xAI Grok

Uses **grok-3-fast** via xAI's OpenAI-compatible API:
- 620 RPM, 10M TPM — no rate limit issues
- 131K context window
- Native tool/function calling
- Get a key at [console.x.ai](https://console.x.ai)

## Setup

```bash
pip install -r requirements.txt
# Linux/macOS
cp .env.example .env

# Windows (PowerShell)
copy .env.example .env

# Edit .env and set:
# XAI_API_KEY=your_key_here
```

## Usage

```bash
# Run the extractor against a GitHub repository URL
python main.py --url https://github.com/juice-shop/juice-shop

# Custom output directory
python main.py --url https://github.com/juice-shop/juice-shop --output ./results
```

## Output

- `output/<repo>_<timestamp>.json` — structured endpoint data
- `output/<repo>_<timestamp>.html` — interactive visual report

## Requirements
- Python 3.10+
- Git (for cloning)
- xAI API key from console.x.ai
