#!/usr/bin/env python
"""
AI Fraud Detection & Payment Monitoring System
Entry points for CLI usage and programmatic access.
"""
import sys
import json
import warnings
from datetime import datetime, timedelta
from typing import Optional

from fraud_detection_ai.crew import FraudDetectionAi

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


# ---------------------------------------------------------------------------
# Sample transaction scenarios for testing
# ---------------------------------------------------------------------------

SAMPLE_TRANSACTIONS = {
    "suspicious": {
        "transaction_id": "TXN-2024-001-SUSP",
        "amount": "4850.00",
        "currency": "USD",
        "merchant_name": "ElectroWorld Dubai",
        "merchant_category": "Electronics",
        "transaction_location": "Dubai, UAE",
        "timestamp": datetime.now().isoformat(),
        "card_type": "Visa Credit",
        "entry_method": "Card Not Present (Online)",
        "device_type": "Unknown Device",
        "customer_id": "CUST-78234",
        "account_age_days": "1825",
        "avg_transaction_amount": "85.50",
        "home_country": "United States",
        "transaction_history": json.dumps([
            {"id": "TXN-0001", "amount": 92.50, "merchant": "Walmart", "location": "New York, USA", "time": (datetime.now() - timedelta(hours=2)).isoformat()},
            {"id": "TXN-0002", "amount": 15.00, "merchant": "Starbucks", "location": "New York, USA", "time": (datetime.now() - timedelta(days=1)).isoformat()},
            {"id": "TXN-0003", "amount": 120.00, "merchant": "Amazon", "location": "Online, USA", "time": (datetime.now() - timedelta(days=2)).isoformat()},
            {"id": "TXN-0004", "amount": 45.00, "merchant": "CVS Pharmacy", "location": "New York, USA", "time": (datetime.now() - timedelta(days=3)).isoformat()},
            {"id": "TXN-0005", "amount": 200.00, "merchant": "Whole Foods", "location": "New York, USA", "time": (datetime.now() - timedelta(days=5)).isoformat()},
        ], indent=2),
        "txn_count_1h": "3",
        "txn_count_24h": "8",
        "unique_merchants_24h": "7",
        "countries_last_7d": "United States (all prior transactions)",
    },
    "clean": {
        "transaction_id": "TXN-2024-002-CLEAN",
        "amount": "89.99",
        "currency": "USD",
        "merchant_name": "Whole Foods Market",
        "merchant_category": "Grocery",
        "transaction_location": "Austin, TX, USA",
        "timestamp": datetime.now().isoformat(),
        "card_type": "Mastercard Debit",
        "entry_method": "Chip & PIN",
        "device_type": "N/A (in-store)",
        "customer_id": "CUST-12345",
        "account_age_days": "2190",
        "avg_transaction_amount": "95.00",
        "home_country": "United States",
        "transaction_history": json.dumps([
            {"id": "TXN-0010", "amount": 102.50, "merchant": "HEB Grocery", "location": "Austin, TX, USA", "time": (datetime.now() - timedelta(days=7)).isoformat()},
            {"id": "TXN-0011", "amount": 85.00, "merchant": "Whole Foods", "location": "Austin, TX, USA", "time": (datetime.now() - timedelta(days=14)).isoformat()},
            {"id": "TXN-0012", "amount": 45.00, "merchant": "Target", "location": "Austin, TX, USA", "time": (datetime.now() - timedelta(days=15)).isoformat()},
        ], indent=2),
        "txn_count_1h": "1",
        "txn_count_24h": "2",
        "unique_merchants_24h": "2",
        "countries_last_7d": "United States",
    },
    "velocity": {
        "transaction_id": "TXN-2024-003-VEL",
        "amount": "299.00",
        "currency": "USD",
        "merchant_name": "Steam Gaming",
        "merchant_category": "Digital Goods / Gaming",
        "transaction_location": "Online",
        "timestamp": datetime.now().isoformat(),
        "card_type": "Visa Debit",
        "entry_method": "Card Not Present (Online)",
        "device_type": "Mobile Browser",
        "customer_id": "CUST-55678",
        "account_age_days": "180",
        "avg_transaction_amount": "30.00",
        "home_country": "Germany",
        "transaction_history": json.dumps([
            {"id": "TXN-0020", "amount": 299.00, "merchant": "Steam Gaming", "location": "Online", "time": (datetime.now() - timedelta(minutes=5)).isoformat()},
            {"id": "TXN-0021", "amount": 299.00, "merchant": "PlayStation Store", "location": "Online", "time": (datetime.now() - timedelta(minutes=12)).isoformat()},
            {"id": "TXN-0022", "amount": 150.00, "merchant": "Xbox Store", "location": "Online", "time": (datetime.now() - timedelta(minutes=20)).isoformat()},
            {"id": "TXN-0023", "amount": 50.00, "merchant": "Netflix", "location": "Online", "time": (datetime.now() - timedelta(minutes=35)).isoformat()},
        ], indent=2),
        "txn_count_1h": "5",
        "txn_count_24h": "12",
        "unique_merchants_24h": "8",
        "countries_last_7d": "Germany",
    },
}


def run(scenario: str = "suspicious"):
    """Run fraud analysis on a sample transaction scenario."""
    if scenario not in SAMPLE_TRANSACTIONS:
        available = ", ".join(SAMPLE_TRANSACTIONS.keys())
        raise ValueError(f"Unknown scenario '{scenario}'. Available: {available}")

    inputs = SAMPLE_TRANSACTIONS[scenario]
    print(f"\n{'='*60}")
    print(f"  AI Fraud Detection System")
    print(f"  Analyzing transaction: {inputs['transaction_id']}")
    print(f"{'='*60}\n")

    try:
        result = FraudDetectionAi().crew().kickoff(inputs=inputs)
        print(f"\n{'='*60}")
        print("  FRAUD ANALYSIS COMPLETE")
        print(f"{'='*60}")
        print(result)
        return result
    except Exception as e:
        raise Exception(f"Fraud analysis failed: {e}")


def analyze_transaction(transaction_data: dict):
    """
    Programmatic entry point for analyzing a custom transaction.
    Used by the FastAPI endpoint.
    """
    try:
        result = FraudDetectionAi().crew().kickoff(inputs=transaction_data)
        return result
    except Exception as e:
        raise Exception(f"Fraud analysis failed: {e}")


def train():
    inputs = SAMPLE_TRANSACTIONS["suspicious"]
    try:
        FraudDetectionAi().crew().train(
            n_iterations=int(sys.argv[1]),
            filename=sys.argv[2],
            inputs=inputs
        )
    except Exception as e:
        raise Exception(f"Training failed: {e}")


def replay():
    try:
        FraudDetectionAi().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"Replay failed: {e}")


def test():
    inputs = SAMPLE_TRANSACTIONS["suspicious"]
    try:
        FraudDetectionAi().crew().test(
            n_iterations=int(sys.argv[1]),
            eval_llm=sys.argv[2],
            inputs=inputs
        )
    except Exception as e:
        raise Exception(f"Test failed: {e}")


if __name__ == "__main__":
    scenario = sys.argv[1] if len(sys.argv) > 1 else "suspicious"
    run(scenario)
