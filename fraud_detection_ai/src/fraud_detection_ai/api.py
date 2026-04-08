"""
AI Fraud Detection & Payment Monitoring System — REST API

Agents fetch transaction data themselves via the MCP server.
The API only needs to pass a transaction_id.
"""
import json
import re
from datetime import datetime
from typing import Optional, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from fraud_detection_ai.main import analyze_transaction, DEMO_TRANSACTIONS

app = FastAPI(
    title="AI Fraud Detection & Payment Monitoring API",
    description=(
        "Multi-agent AI system powered by CrewAI + GPT-4o that analyzes payment "
        "transactions for fraud risk. Three specialized agents work in sequence:\n\n"
        "**Transaction Analyst** → fetches transaction via MCP tools, examines for red flags\n\n"
        "**Pattern Detector** → fetches customer history via MCP, checks behavioral anomalies\n\n"
        "**Fraud Risk Assessor** → synthesizes findings into a structured risk verdict"
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    transaction_id: str = Field(
        ...,
        description="ID of the transaction to analyze. Must exist in the payment store.",
        example="TXN-2024-001-SUSP",
    )


class FraudAssessmentResponse(BaseModel):
    transaction_id: str
    risk_score: int
    risk_tier: str
    recommended_action: str
    fraud_type: Optional[str]
    confidence: str
    summary: str
    key_indicators: List[str]
    recommended_next_steps: List[str]
    raw_output: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
def root():
    return {
        "service": "AI Fraud Detection & Payment Monitoring System",
        "version": "2.0.0",
        "architecture": "CrewAI multi-agent pipeline with MCP transaction data server",
        "agents": [
            "Transaction Analyst — fetches & examines transaction via MCP",
            "Pattern Detector — fetches history & checks behavioral patterns via MCP",
            "Fraud Risk Assessor — synthesizes findings into risk verdict",
        ],
        "endpoints": {
            "analyze": "POST /analyze — Analyze a transaction by ID",
            "demo": "POST /demo/{scenario} — Run a pre-built demo scenario",
            "transactions": "GET /transactions — List all transactions in the store",
            "scenarios": "GET /scenarios — List available demo scenarios",
            "docs": "GET /docs — Interactive API documentation",
        },
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/scenarios", tags=["Demo"])
def list_scenarios():
    """List available pre-built demo scenarios."""
    return {
        "scenarios": [
            {
                "name": "suspicious",
                "transaction_id": DEMO_TRANSACTIONS["suspicious"],
                "description": "High-value transaction in UAE while cardholder is normally in USA. Avg spend $85, attempted charge $4,850.",
            },
            {
                "name": "clean",
                "transaction_id": DEMO_TRANSACTIONS["clean"],
                "description": "Normal grocery purchase consistent with cardholder's established spending patterns.",
            },
            {
                "name": "velocity",
                "transaction_id": DEMO_TRANSACTIONS["velocity"],
                "description": "Multiple high-value gaming platform purchases within 35 minutes — classic velocity fraud.",
            },
        ]
    }


@app.get("/transactions", tags=["Data"])
def list_transactions():
    """
    List all transactions available in the MCP payment store.
    These are the transaction IDs you can pass to POST /analyze.
    """
    import subprocess, json as _json, sys
    try:
        # Call the MCP server's list_transactions directly for the API response
        from fraud_detection_ai.mcp_server import _load_data
        data = _load_data()
        return {
            "count": len(data["transactions"]),
            "transactions": [
                {
                    "transaction_id": t["transaction_id"],
                    "scenario": t["scenario"],
                    "amount": f"{t['amount']} {t['currency']}",
                    "merchant": t["merchant_name"],
                    "location": t["transaction_location"],
                    "customer_id": t["customer_id"],
                }
                for t in data["transactions"]
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/demo/{scenario}", response_model=FraudAssessmentResponse, tags=["Demo"])
def run_demo(scenario: str):
    """
    Run the multi-agent fraud analysis on a pre-built demo scenario.

    Agents will use MCP tools to fetch the transaction data themselves.
    """
    if scenario not in DEMO_TRANSACTIONS:
        raise HTTPException(
            status_code=404,
            detail=f"Scenario '{scenario}' not found. Available: {list(DEMO_TRANSACTIONS.keys())}"
        )
    try:
        result = analyze_transaction(DEMO_TRANSACTIONS[scenario])
        return _parse_crew_result(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze", response_model=FraudAssessmentResponse, tags=["Analysis"])
def analyze(request: AnalyzeRequest):
    """
    Analyze a payment transaction for fraud risk.

    Pass a `transaction_id` — the agents will fetch the full transaction
    details and customer history from the MCP payment store themselves,
    then run the three-stage analysis pipeline.

    Use `GET /transactions` to see available transaction IDs.
    """
    try:
        result = analyze_transaction(request.transaction_id)
        return _parse_crew_result(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Helper: parse CrewAI output into structured response
# ---------------------------------------------------------------------------

def _parse_crew_result(crew_result) -> FraudAssessmentResponse:
    raw = str(crew_result)

    parsed = None
    json_match = re.search(r'\{[\s\S]*"transaction_id"[\s\S]*\}', raw)
    if json_match:
        try:
            parsed = json.loads(json_match.group())
        except json.JSONDecodeError:
            pass

    if parsed:
        return FraudAssessmentResponse(
            transaction_id=parsed.get("transaction_id", "unknown"),
            risk_score=int(parsed.get("risk_score", 0)),
            risk_tier=parsed.get("risk_tier", "UNKNOWN"),
            recommended_action=parsed.get("recommended_action", "REVIEW"),
            fraud_type=parsed.get("fraud_type"),
            confidence=parsed.get("confidence", "MEDIUM"),
            summary=parsed.get("summary", ""),
            key_indicators=parsed.get("key_indicators", []),
            recommended_next_steps=parsed.get("recommended_next_steps", []),
            raw_output=raw,
        )

    return FraudAssessmentResponse(
        transaction_id="unknown",
        risk_score=0,
        risk_tier="UNKNOWN",
        recommended_action="REVIEW",
        fraud_type=None,
        confidence="LOW",
        summary="Could not parse structured output from AI agents.",
        key_indicators=[],
        recommended_next_steps=["Review raw_output field for agent analysis"],
        raw_output=raw,
    )


def serve():
    import uvicorn
    uvicorn.run("fraud_detection_ai.api:app", host="0.0.0.0", port=8000, reload=True)
