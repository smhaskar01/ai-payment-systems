"""
AI Fraud Detection & Payment Monitoring System — REST API
"""
import json
import re
from datetime import datetime
from typing import Optional, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from fraud_detection_ai.main import analyze_transaction, SAMPLE_TRANSACTIONS

app = FastAPI(
    title="AI Fraud Detection & Payment Monitoring API",
    description=(
        "Multi-agent AI system powered by CrewAI + GPT-4o that analyzes payment "
        "transactions for fraud risk. Three specialized agents work in sequence: "
        "Transaction Analyst → Pattern Detector → Fraud Risk Assessor."
    ),
    version="1.0.0",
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

class TransactionRequest(BaseModel):
    transaction_id: str = Field(..., example="TXN-2024-001")
    amount: str = Field(..., example="4850.00")
    currency: str = Field(default="USD", example="USD")
    merchant_name: str = Field(..., example="ElectroWorld Dubai")
    merchant_category: str = Field(..., example="Electronics")
    transaction_location: str = Field(..., example="Dubai, UAE")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    card_type: str = Field(..., example="Visa Credit")
    entry_method: str = Field(..., example="Card Not Present (Online)")
    device_type: str = Field(default="Unknown", example="Mobile Browser")
    customer_id: str = Field(..., example="CUST-78234")
    account_age_days: str = Field(..., example="1825")
    avg_transaction_amount: str = Field(..., example="85.50")
    home_country: str = Field(..., example="United States")
    transaction_history: str = Field(
        default="[]",
        description="JSON string of recent transactions",
        example='[{"id": "TXN-0001", "amount": 92.50, "merchant": "Walmart", "location": "New York, USA"}]'
    )
    txn_count_1h: str = Field(default="1", example="3")
    txn_count_24h: str = Field(default="2", example="8")
    unique_merchants_24h: str = Field(default="1", example="7")
    countries_last_7d: str = Field(default="United States", example="United States")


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
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "analyze": "POST /analyze — Analyze a transaction for fraud",
            "demo": "POST /demo/{scenario} — Run a pre-built demo scenario",
            "scenarios": "GET /scenarios — List available demo scenarios",
            "docs": "GET /docs — Interactive API documentation",
        },
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/scenarios", tags=["Demo"])
def list_scenarios():
    """List available pre-built demo transaction scenarios."""
    return {
        "scenarios": [
            {
                "name": "suspicious",
                "description": "High-value transaction in UAE while cardholder is normally in USA. Avg spend $85, attempted charge $4,850.",
            },
            {
                "name": "clean",
                "description": "Normal grocery purchase consistent with cardholder's established spending patterns.",
            },
            {
                "name": "velocity",
                "description": "Multiple high-value gaming platform purchases within 35 minutes — classic card testing / velocity fraud.",
            },
        ]
    }


@app.post("/demo/{scenario}", response_model=FraudAssessmentResponse, tags=["Demo"])
def run_demo(scenario: str):
    """
    Run fraud analysis on a pre-built demo scenario.
    Use this to quickly test the system without constructing a full transaction payload.
    """
    if scenario not in SAMPLE_TRANSACTIONS:
        raise HTTPException(
            status_code=404,
            detail=f"Scenario '{scenario}' not found. Available: {list(SAMPLE_TRANSACTIONS.keys())}"
        )

    try:
        result = analyze_transaction(SAMPLE_TRANSACTIONS[scenario])
        return _parse_crew_result(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze", response_model=FraudAssessmentResponse, tags=["Analysis"])
def analyze(transaction: TransactionRequest):
    """
    Analyze a payment transaction for fraud risk using the multi-agent AI pipeline.

    The system runs three specialized AI agents in sequence:
    1. **Transaction Analyst** — examines the transaction details for red flags
    2. **Pattern Detector** — checks behavioral anomalies vs. cardholder history
    3. **Fraud Risk Assessor** — produces the final risk score and recommendation

    Returns a structured fraud assessment with risk score (0-100), risk tier,
    recommended action (APPROVE/REVIEW/BLOCK), and key indicators.
    """
    try:
        result = analyze_transaction(transaction.model_dump())
        return _parse_crew_result(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Helper: parse CrewAI output into structured response
# ---------------------------------------------------------------------------

def _parse_crew_result(crew_result) -> FraudAssessmentResponse:
    raw = str(crew_result)

    # Try to extract JSON from the crew output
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

    # Fallback: return raw output wrapped in response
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
