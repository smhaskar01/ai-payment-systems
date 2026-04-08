"""
Payment Transaction MCP Server

Exposes transaction data as MCP tools that CrewAI agents can call
to fetch transaction details, history, and portfolio summaries.

Run standalone:
    uv run python -m fraud_detection_ai.mcp_server
"""
import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Load transaction data from JSON file
# ---------------------------------------------------------------------------

DATA_FILE = Path(__file__).parent.parent.parent / "data" / "transactions.json"


def _load_data() -> dict:
    with open(DATA_FILE, "r") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------

mcp = FastMCP("Payment Transaction Store")


@mcp.tool()
def list_transactions() -> str:
    """
    List all available transactions in the payment store.
    Returns a summary of each transaction: ID, amount, merchant, location, scenario.
    """
    data = _load_data()
    summaries = [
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
    return json.dumps(summaries, indent=2)


@mcp.tool()
def get_transaction(transaction_id: str) -> str:
    """
    Retrieve full details of a specific payment transaction by its ID.

    Args:
        transaction_id: The unique transaction identifier (e.g. TXN-2024-001-SUSP)

    Returns:
        Full transaction record as JSON, or an error message if not found.
    """
    data = _load_data()
    for txn in data["transactions"]:
        if txn["transaction_id"] == transaction_id:
            return json.dumps(txn, indent=2)
    return json.dumps({"error": f"Transaction '{transaction_id}' not found."})


@mcp.tool()
def get_transaction_history(customer_id: str) -> str:
    """
    Retrieve the recent transaction history for a specific customer.
    Used for behavioral pattern analysis and baseline comparison.

    Args:
        customer_id: The customer identifier (e.g. CUST-78234)

    Returns:
        List of recent transactions for this customer as JSON.
    """
    data = _load_data()
    history = data["transaction_history"].get(customer_id, [])
    if not history:
        return json.dumps({"message": f"No transaction history found for customer '{customer_id}'."})
    return json.dumps(history, indent=2)


@mcp.tool()
def get_transaction_with_history(transaction_id: str) -> str:
    """
    Retrieve a transaction AND its customer's full history in a single call.
    This is the preferred tool for fraud analysis — it gives agents everything
    they need in one fetch.

    Args:
        transaction_id: The unique transaction identifier

    Returns:
        Combined JSON with transaction details + customer history.
    """
    data = _load_data()

    txn = next((t for t in data["transactions"] if t["transaction_id"] == transaction_id), None)
    if not txn:
        return json.dumps({"error": f"Transaction '{transaction_id}' not found."})

    customer_id = txn["customer_id"]
    history = data["transaction_history"].get(customer_id, [])

    return json.dumps({
        "transaction": txn,
        "customer_history": history,
        "history_count": len(history),
    }, indent=2)


if __name__ == "__main__":
    mcp.run()
