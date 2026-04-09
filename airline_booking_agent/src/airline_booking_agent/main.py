"""CLI entry point for the airline booking agent."""

import asyncio
import json

from dotenv import load_dotenv

from airline_booking_agent.graph import run_booking

load_dotenv()

DEMO_SCENARIOS = {
    "cheapest": "Book me the cheapest economy flight from LHR to JFK on April 15 2026. Passenger name: Jane Smith.",
    "business_class": "I need a business class seat on a flight from LHR to JFK on April 15 2026. Passenger: Robert Chen.",
    "virgin": "Book a Virgin Atlantic economy flight from LHR to JFK on April 15 2026. Passenger: Maria Garcia. Prefer window seat.",
    "dubai": "Find me an economy flight from LHR to DXB on April 15 2026. Passenger: Ahmed Al-Rashid.",
}


def _print_result(result: dict) -> None:
    error = result.get("error")
    if error:
        print(f"\n❌ Booking failed: {error}")
        return

    confirmation = result.get("confirmation", {})
    msg = confirmation.get("confirmation_message", "")

    print("\n" + "═" * 60)
    print("  ✈  BOOKING CONFIRMATION")
    print("═" * 60)

    if msg:
        print(msg)
    else:
        print(json.dumps(confirmation, indent=2))

    print("═" * 60)


def run(scenario: str = "cheapest") -> None:
    """Run a demo booking scenario from the CLI."""
    if scenario not in DEMO_SCENARIOS:
        print(f"Unknown scenario '{scenario}'. Available: {list(DEMO_SCENARIOS.keys())}")
        return

    query = DEMO_SCENARIOS[scenario]
    print(f"\nScenario: {scenario}")
    print(f"Query: {query}")
    print("\nStarting booking pipeline...")

    result = asyncio.run(run_booking(query))
    _print_result(result)


def book(query: str) -> None:
    """Book a flight using a custom natural language query."""
    print(f"\nQuery: {query}")
    print("\nStarting booking pipeline...")
    result = asyncio.run(run_booking(query))
    _print_result(result)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        scenario_or_query = " ".join(sys.argv[1:])
        if scenario_or_query in DEMO_SCENARIOS:
            run(scenario_or_query)
        else:
            book(scenario_or_query)
    else:
        run("cheapest")
