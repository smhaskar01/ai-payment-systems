#!/usr/bin/env python
"""
AI Fraud Detection & Payment Monitoring System
Entry points for CLI usage and programmatic access.

Agents fetch transaction data themselves via the MCP server tools.
Just pass a transaction_id — the agents do the rest.
"""
import sys
import warnings

from fraud_detection_ai.crew import FraudDetectionAi

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

# Available transaction IDs loaded from data/transactions.json
DEMO_TRANSACTIONS = {
    "suspicious": "TXN-2024-001-SUSP",
    "clean":      "TXN-2024-002-CLEAN",
    "velocity":   "TXN-2024-003-VEL",
}


def run(scenario: str = "suspicious"):
    """Run fraud analysis for a named demo scenario."""
    transaction_id = DEMO_TRANSACTIONS.get(scenario)
    if not transaction_id:
        available = ", ".join(DEMO_TRANSACTIONS.keys())
        raise ValueError(f"Unknown scenario '{scenario}'. Available: {available}")

    print(f"\n{'='*60}")
    print(f"  AI Fraud Detection System")
    print(f"  Scenario : {scenario}")
    print(f"  Txn ID   : {transaction_id}")
    print(f"{'='*60}\n")

    try:
        result = FraudDetectionAi().crew().kickoff(
            inputs={"transaction_id": transaction_id}
        )
        print(f"\n{'='*60}")
        print("  FRAUD ANALYSIS COMPLETE")
        print(f"{'='*60}")
        print(result)
        return result
    except Exception as e:
        raise Exception(f"Fraud analysis failed: {e}")


def analyze_transaction(transaction_id: str):
    """
    Programmatic entry point for analyzing a transaction by ID.
    Used by the FastAPI endpoint.
    """
    try:
        result = FraudDetectionAi().crew().kickoff(
            inputs={"transaction_id": transaction_id}
        )
        return result
    except Exception as e:
        raise Exception(f"Fraud analysis failed: {e}")


def train():
    try:
        FraudDetectionAi().crew().train(
            n_iterations=int(sys.argv[1]),
            filename=sys.argv[2],
            inputs={"transaction_id": DEMO_TRANSACTIONS["suspicious"]}
        )
    except Exception as e:
        raise Exception(f"Training failed: {e}")


def replay():
    try:
        FraudDetectionAi().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"Replay failed: {e}")


def test():
    try:
        FraudDetectionAi().crew().test(
            n_iterations=int(sys.argv[1]),
            eval_llm=sys.argv[2],
            inputs={"transaction_id": DEMO_TRANSACTIONS["suspicious"]}
        )
    except Exception as e:
        raise Exception(f"Test failed: {e}")


if __name__ == "__main__":
    scenario = sys.argv[1] if len(sys.argv) > 1 else "suspicious"
    run(scenario)
