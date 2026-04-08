# AI Fraud Detection & Payment Monitoring System

A multi-agent AI system that analyzes payment transactions for fraud risk in real-time. Built with **CrewAI**, **GPT-4o**, **FastAPI**, and an **MCP (Model Context Protocol) server** for transaction data.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  FastAPI REST API                        │
│           POST /analyze  •  POST /demo/{scenario}        │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│              CrewAI Multi-Agent Pipeline                 │
│                                                         │
│  Transaction Analyst → Pattern Detector → Risk Assessor  │
│       (MCP tools)          (MCP tools)       (synthesis) │
└───────────────────────┬─────────────────────────────────┘
                        │ MCP tool calls
                        ▼
┌─────────────────────────────────────────────────────────┐
│           Payment Transaction MCP Server                 │
│  get_transaction • get_transaction_history              │
│  get_transaction_with_history • list_transactions        │
│               reads data/transactions.json               │
└─────────────────────────────────────────────────────────┘
```

### Agents

| Agent | Tools | Responsibility |
|---|---|---|
| **Transaction Analyst** | MCP tools | Fetches transaction from MCP store, examines amount anomalies, merchant risk, geo-plausibility, entry method |
| **Pattern Detector** | MCP tools | Fetches customer history from MCP store, detects velocity spikes, location jumps, behavioral baseline deviations |
| **Fraud Risk Assessor** | — | Synthesizes all findings into a risk score (0–100), risk tier, and recommended action |

### MCP Server Tools

| Tool | Description |
|---|---|
| `get_transaction(id)` | Fetch full transaction details by ID |
| `get_transaction_history(customer_id)` | Fetch a customer's recent transaction history |
| `get_transaction_with_history(id)` | Fetch transaction + customer history in one call (preferred) |
| `list_transactions()` | List all transactions in the payment store |

## Features

- Multi-agent AI reasoning pipeline (CrewAI + GPT-4o)
- MCP server as the transaction data layer — agents actively fetch data via tool calls
- Risk scoring: LOW / MEDIUM / HIGH / CRITICAL
- Recommended actions: APPROVE / REVIEW / BLOCK
- Three built-in demo scenarios: suspicious, clean, velocity fraud
- REST API with interactive Swagger UI
- Structured JSON fraud reports saved to `fraud_report.json`

## Quickstart

### 1. Clone & install

```bash
git clone <repo-url>
cd fraud_detection_ai

pip install uv
uv sync
```

### 2. Configure API key

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 3. Run CLI analysis

```bash
# Analyze the suspicious demo transaction (default)
uv run fraud_detection_ai

# Run a specific scenario: suspicious | clean | velocity
uv run python -m fraud_detection_ai.main suspicious
uv run python -m fraud_detection_ai.main velocity
```

### 4. Start the REST API

```bash
uv run uvicorn fraud_detection_ai.api:app --reload --port 8000
```

Open `http://localhost:8000/docs` for the interactive Swagger UI.

### 5. API endpoints

```bash
# List available demo scenarios
curl http://localhost:8000/scenarios

# List all transactions in the MCP store
curl http://localhost:8000/transactions

# Run a demo analysis (agents fetch data via MCP)
curl -X POST http://localhost:8000/demo/suspicious
curl -X POST http://localhost:8000/demo/velocity

# Analyze any transaction by ID
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"transaction_id": "TXN-2024-001-SUSP"}'
```

### 6. Run the MCP server standalone (optional)

```bash
uv run python -m fraud_detection_ai.mcp_server
```

## Sample Output

```json
{
  "transaction_id": "TXN-2024-001-SUSP",
  "risk_score": 92,
  "risk_tier": "CRITICAL",
  "recommended_action": "BLOCK",
  "fraud_type": "account takeover",
  "confidence": "HIGH",
  "summary": "Transaction exhibits multiple high-risk indicators including significant deviation from cardholder's typical spending pattern, geographic anomaly, and potential account takeover signals. Immediate blocking is recommended.",
  "key_indicators": [
    "Geographic impossibility: USA transaction 2h before Dubai transaction",
    "Amount 56x above customer average ($85 avg vs $4,850 attempted)",
    "Card-not-present on unknown device",
    "Significant increase in transaction velocity"
  ],
  "recommended_next_steps": [
    "Block transaction immediately",
    "Contact the cardholder to verify the transaction",
    "Temporarily freeze card pending verification",
    "File SAR if cardholder confirms unauthorized"
  ]
}
```

## Project Structure

```
fraud_detection_ai/
├── data/
│   └── transactions.json        # Transaction store (read by MCP server)
├── src/fraud_detection_ai/
│   ├── config/
│   │   ├── agents.yaml          # Agent role, goal, backstory definitions
│   │   └── tasks.yaml           # Task prompts (instruct agents to use MCP tools)
│   ├── crew.py                  # CrewAI pipeline — wires agents + MCP tools
│   ├── mcp_server.py            # MCP server exposing transaction data as tools
│   ├── main.py                  # CLI entry point
│   └── api.py                   # FastAPI REST API
├── .env.example
└── pyproject.toml
```

## Adding New Transactions

Add entries to `data/transactions.json` — no code changes needed. The MCP server reads the file at runtime, so new transactions are immediately available to agents and the API.

## Tech Stack

- [CrewAI](https://crewai.com) — Multi-agent orchestration
- [MCP (Model Context Protocol)](https://modelcontextprotocol.io) — Agent tool server for transaction data
- [OpenAI GPT-4o](https://openai.com) — LLM powering all agents
- [FastAPI](https://fastapi.tiangolo.com) — REST API layer
- [Pydantic](https://docs.pydantic.dev) — Data validation
- [uv](https://docs.astral.sh/uv/) — Package management
