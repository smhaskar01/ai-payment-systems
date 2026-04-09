"""FastAPI REST layer for the airline booking agent."""

import json
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from airline_booking_agent.graph import run_booking
from airline_booking_agent.main import DEMO_SCENARIOS

load_dotenv()

DATA_FILE = Path(__file__).parent.parent.parent / "data" / "flights.json"

app = FastAPI(
    title="Airline Booking Agent API",
    description="Agentic AI flight booking using LangGraph + LangChain + MCP",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────────────────


class BookingRequest(BaseModel):
    query: str


class FlightInfo(BaseModel):
    flight_number: str
    airline: str
    origin: str
    destination: str
    departure: str
    arrival: str
    aircraft: str | None = None
    meal_included: bool = False
    baggage_allowance_kg: int = 23


class BookingResponse(BaseModel):
    booking_id: str
    status: str
    passenger_name: str
    seat: str
    cabin_class: str
    price_paid: float
    currency: str
    payment_method: str
    flight: FlightInfo
    confirmation_message: str


# ── Routes ────────────────────────────────────────────────────────────────────


@app.get("/")
def root():
    return {
        "service": "Airline Booking Agent",
        "version": "1.0.0",
        "description": "Agentic AI flight booking — LangGraph + LangChain + MCP",
        "docs": "/docs",
        "endpoints": ["/book", "/flights", "/scenarios", "/demo/{scenario}"],
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/scenarios")
def list_scenarios():
    return {
        "scenarios": [
            {"name": name, "query": query}
            for name, query in DEMO_SCENARIOS.items()
        ]
    }


@app.get("/flights")
def list_flights():
    with open(DATA_FILE) as f:
        data = json.load(f)
    return {"flights": data["flights"]}


@app.post("/book", response_model=BookingResponse)
async def book_flight(request: BookingRequest):
    """Book a flight using a natural language query.

    Example queries:
    - "Book me the cheapest economy flight from LHR to JFK on April 15 2026. Passenger: John Smith."
    - "I need a business class seat on BA from London to New York on April 15. Name: Alice Chen."
    """
    result = await run_booking(request.query)

    error = result.get("error")
    if error:
        raise HTTPException(status_code=400, detail=error)

    confirmation = result.get("confirmation", {})
    if not confirmation or "booking_id" not in confirmation:
        raise HTTPException(status_code=500, detail="Booking pipeline completed but no confirmation found.")

    flight_data = confirmation.get("flight", {})

    return BookingResponse(
        booking_id=confirmation["booking_id"],
        status=confirmation["status"],
        passenger_name=confirmation["passenger_name"],
        seat=confirmation["seat"],
        cabin_class=confirmation["cabin_class"],
        price_paid=confirmation["price_paid"],
        currency=confirmation["currency"],
        payment_method=confirmation["payment_method"],
        flight=FlightInfo(
            flight_number=flight_data.get("flight_number", ""),
            airline=flight_data.get("airline", ""),
            origin=flight_data.get("origin", ""),
            destination=flight_data.get("destination", ""),
            departure=flight_data.get("departure", ""),
            arrival=flight_data.get("arrival", ""),
            aircraft=flight_data.get("aircraft"),
            meal_included=flight_data.get("meal_included", False),
            baggage_allowance_kg=flight_data.get("baggage_allowance_kg", 23),
        ),
        confirmation_message=confirmation.get("confirmation_message", ""),
    )


@app.post("/demo/{scenario}", response_model=BookingResponse)
async def run_demo(scenario: str):
    """Run a pre-built demo booking scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise HTTPException(
            status_code=404,
            detail=f"Scenario '{scenario}' not found. Available: {list(DEMO_SCENARIOS.keys())}",
        )
    query = DEMO_SCENARIOS[scenario]
    request = BookingRequest(query=query)
    return await book_flight(request)


# ── Entry point ───────────────────────────────────────────────────────────────


def serve():
    uvicorn.run("airline_booking_agent.api:app", host="0.0.0.0", port=8001, reload=True)


if __name__ == "__main__":
    serve()
