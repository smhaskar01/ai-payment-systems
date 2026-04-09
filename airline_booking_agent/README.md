# Airline Booking Agent

An agentic AI flight booking system built with **LangGraph**, **LangChain**, and **MCP (Model Context Protocol)**. The agent processes natural language booking requests through a multi-step pipeline — searching flights, selecting the best option, processing payment, and generating a confirmation.

## Architecture

```
Natural Language Query
        │
        ▼
┌───────────────────────────────────────────────────────┐
│                  LangGraph Pipeline                    │
│                                                        │
│   Search → Select → Payment → Confirm                 │
│     │         │        │         │                    │
│     └─────────┴────────┴─────────┘                    │
│              MCP Tool Calls                            │
└───────────────────────────────────────────────────────┘
        │
        ▼
   Booking Confirmation
```

### Pipeline Nodes

| Node | Responsibility |
|------|---------------|
| **Search** | Extracts travel details from the query; calls `search_flights` to find matching flights |
| **Select** | LLM picks the best flight match; calls `get_flight_details` for seat map and pricing |
| **Payment** | Selects cabin class and seat; calls `create_booking` to process the reservation |
| **Confirm** | Retrieves booking via `get_booking_confirmation`; generates a friendly summary |

### MCP Tools

The MCP server (`FastMCP`) exposes these tools over the flight data store:

- `search_flights(origin, destination, date)` — find available flights
- `get_flight_details(flight_id)` — full flight info including seat map
- `get_airport_info(iata_code)` — airport metadata
- `create_booking(...)` — reserve a seat and record payment
- `get_booking_confirmation(booking_id)` — retrieve a confirmed booking

## Tech Stack

- **LangGraph** — agentic state machine
- **LangChain + LangChain-OpenAI** — LLM interactions
- **LangChain-MCP-Adapters** — bridge between LangChain agents and MCP tools
- **FastMCP** — lightweight MCP server
- **FastAPI + Uvicorn** — REST API
- **uv** — Python package manager

## Prerequisites

- Python 3.10–3.13
- [uv](https://github.com/astral-sh/uv) (`pip install uv`)
- OpenAI API key

## Setup

```bash
# Clone the repo and enter the project
cd airline_booking_agent

# Install dependencies
uv sync

# Configure environment
cp .env.example .env   # or edit .env directly
```

**.env**
```
OPENAI_API_KEY=sk-proj-...
OPENAI_MODEL=gpt-4o      # optional, default: gpt-4o
PORT=8001                # optional, default: 8001
```

## Usage

### REST API

```bash
uv run serve
# Server runs at http://localhost:8001
```

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Service info |
| GET | `/health` | Health check |
| GET | `/flights` | List all available flights |
| GET | `/scenarios` | List pre-built demo scenarios |
| POST | `/book` | Book a flight with a natural language query |
| POST | `/demo/{scenario}` | Run a pre-built demo |

**Book a flight:**
```bash
curl -X POST http://localhost:8001/book \
  -H "Content-Type: application/json" \
  -d '{"query": "Book me the cheapest economy flight from LHR to JFK on April 15 2026 for Jane Smith"}'
```

**Response:**
```json
{
  "booking_id": "BK4191",
  "status": "confirmed",
  "passenger_name": "Jane Smith",
  "seat": "18B",
  "cabin_class": "economy",
  "price_paid": 310.0,
  "currency": "USD",
  "payment_method": "credit_card",
  "flight": {
    "flight_number": "VS0003",
    "airline": "Virgin Atlantic",
    "origin": "LHR",
    "destination": "JFK",
    "departure": "2026-04-15T14:30:00",
    "arrival": "2026-04-15T18:00:00",
    "aircraft": "Airbus A350-1000",
    "meal_included": true,
    "baggage_allowance_kg": 23
  },
  "confirmation_message": "Hello Jane Smith,\n\nYour flight booking is confirmed!\n\n- Booking Reference: BK4191\n- Flight: VS0003 — Virgin Atlantic\n- Route: London (LHR) → New York (JFK)\n- Departure: April 15, 2026 at 14:30\n- Arrival: April 15, 2026 at 18:00\n- Seat: 18B (Economy)\n- Total: $310.00 USD — Credit Card ending in 4242\n\nSafe travels!"
}
```

### CLI

```bash
# Run a pre-built demo scenario
uv run airline_booking_agent cheapest
uv run airline_booking_agent business_class
uv run airline_booking_agent virgin
uv run airline_booking_agent dubai

# Or pass a custom query
uv run airline_booking_agent "Book me a window seat on a Virgin Atlantic flight from London to New York"
```

### Demo Scenarios

| Scenario | Description |
|----------|-------------|
| `cheapest` | Cheapest economy seat LHR → JFK for Jane Smith |
| `business_class` | Business class LHR → JFK for Robert Chen |
| `virgin` | Virgin Atlantic economy with window seat preference |
| `dubai` | Economy flight LHR → DXB for Ahmed Al-Rashid |

## Project Structure

```
airline_booking_agent/
├── data/
│   └── flights.json              # Flight catalog, seat maps, airports, bookings
├── src/
│   └── airline_booking_agent/
│       ├── main.py               # CLI entry point
│       ├── api.py                # FastAPI server
│       ├── graph.py              # LangGraph 4-node pipeline
│       └── mcp_server.py         # FastMCP tool server
├── pyproject.toml
└── .env
```
