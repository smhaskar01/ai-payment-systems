# AI Fraud Detection & Payment Monitoring System

A multi-agent AI system that analyzes payment transactions for fraud risk in real-time. Built with **CrewAI**, **GPT-4o**, and **FastAPI**.

## Architecture

Three specialized AI agents work in a sequential pipeline:

```
Transaction Analyst → Pattern Detector → Fraud Risk Assessor
```

| Agent | Responsibility |
|---|---|
| **Transaction Analyst** | Examines individual transaction details — amount anomalies, merchant category risk, geographic plausibility, entry method |
| **Pattern Detector** | Analyzes behavioral patterns — velocity spikes, location jumps, deviations from spending baseline |
| **Fraud Risk Assessor** | Synthesizes all findings into a risk score (0–100), risk tier, and recommended action |

## Features

- Multi-agent AI reasoning pipeline (CrewAI + GPT-4o)
- Risk scoring: LOW / MEDIUM / HIGH / CRITICAL
- Recommended actions: APPROVE / REVIEW / BLOCK
- Three built-in demo scenarios: suspicious, clean, velocity fraud
- REST API with interactive Swagger UI
- Structured JSON fraud reports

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
# Analyze a suspicious transaction (default)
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

### 5. Demo endpoints

```bash
# List available scenarios
curl http://localhost:8000/scenarios

# Run a demo analysis
curl -X POST http://localhost:8000/demo/suspicious
curl -X POST http://localhost:8000/demo/velocity

# Analyze a custom transaction
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "TXN-TEST-001",
    "amount": "4850.00",
    "currency": "USD",
    "merchant_name": "ElectroWorld Dubai",
    "merchant_category": "Electronics",
    "transaction_location": "Dubai, UAE",
    "card_type": "Visa Credit",
    "entry_method": "Card Not Present (Online)",
    "customer_id": "CUST-78234",
    "account_age_days": "1825",
    "avg_transaction_amount": "85.50",
    "home_country": "United States",
    "txn_count_1h": "3",
    "txn_count_24h": "8",
    "unique_merchants_24h": "7",
    "countries_last_7d": "United States"
  }'
```

## Sample Output

```json
{
  "transaction_id": "TXN-2024-001-SUSP",
  "risk_score": 92,
  "risk_tier": "CRITICAL",
  "recommended_action": "BLOCK",
  "fraud_type": "Geographic Fraud / Card-Not-Present",
  "confidence": "HIGH",
  "summary": "Transaction is highly inconsistent with cardholder's established patterns. Cardholder is US-based with average spend of $85, but a $4,850 CNP transaction was attempted from Dubai within 2 hours of a US transaction.",
  "key_indicators": [
    "Geographic impossibility: USA transaction 2h before Dubai transaction",
    "Amount 56x above customer average ($85 avg vs $4,850 attempted)",
    "Card-not-present on unknown device",
    "High-risk merchant location"
  ],
  "recommended_next_steps": [
    "Block transaction immediately",
    "Trigger cardholder identity verification call",
    "Temporarily freeze card pending verification",
    "File SAR if cardholder confirms unauthorized"
  ]
}
```

## Project Structure

```
fraud_detection_ai/
├── src/fraud_detection_ai/
│   ├── config/
│   │   ├── agents.yaml      # Agent definitions
│   │   └── tasks.yaml       # Task definitions
│   ├── crew.py              # CrewAI pipeline
│   ├── main.py              # CLI entry point + sample transactions
│   └── api.py               # FastAPI REST endpoint
├── .env.example
└── pyproject.toml
```

## Tech Stack

- [CrewAI](https://crewai.com) — Multi-agent orchestration
- [OpenAI GPT-4o](https://openai.com) — LLM powering all agents
- [FastAPI](https://fastapi.tiangolo.com) — REST API layer
- [Pydantic](https://docs.pydantic.dev) — Data validation
- [uv](https://docs.astral.sh/uv/) — Package management
