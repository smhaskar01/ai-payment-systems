"""LangGraph pipeline — 4-node linear flight booking state machine."""

import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

load_dotenv()

# ── MCP server subprocess config ─────────────────────────────────────────────

_PACKAGE_DIR = Path(__file__).parent


def _mcp_server_config() -> dict:
    """Return MultiServerMCPClient config for the airline MCP server."""
    return {
        "airline": {
            "command": sys.executable,
            "args": ["-m", "airline_booking_agent.mcp_server"],
            "transport": "stdio",
            "env": {**os.environ},
        }
    }


# ── State schema ──────────────────────────────────────────────────────────────


class BookingState(TypedDict):
    query: str                  # original user request
    flights: list               # search results from MCP
    selected_flight: dict       # chosen flight details
    payment_result: dict        # result of create_booking MCP call
    confirmation: dict          # final booking confirmation
    messages: list              # LangChain message history (for context carry-over)
    error: str                  # error message if any node fails


# ── Helpers ───────────────────────────────────────────────────────────────────

def _llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        temperature=0.1,
    )


def _get_tools(config: RunnableConfig) -> list:
    return config["configurable"]["tools"]


async def _call_tool(tools: list, name: str, args: dict) -> Any:
    """Find a tool by name and invoke it asynchronously."""
    tool = next((t for t in tools if t.name == name), None)
    if tool is None:
        raise ValueError(f"Tool '{name}' not found. Available: {[t.name for t in tools]}")
    raw = await tool.ainvoke(args)
    # MCP tools return a list of content blocks: [{'type': 'text', 'text': '...'}]
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and "text" in raw[0]:
        raw = raw[0]["text"]
    if isinstance(raw, str):
        return json.loads(raw)
    return raw


# ── Node 1: search ────────────────────────────────────────────────────────────

async def search_node(state: BookingState, config: RunnableConfig) -> dict:
    """Extract travel details from the user query and search for flights."""
    print("\n[Node 1/4] Searching for flights...")

    tools = _get_tools(config)
    llm = _llm()

    extract_prompt = SystemMessage(content=(
        "You are a flight booking assistant. Extract the travel details from the user's request "
        "and respond with ONLY a JSON object with keys: origin (IATA code), destination (IATA code), "
        "date (YYYY-MM-DD), cabin_class (economy/business/first), passenger_name (or 'Passenger' if not given). "
        "Example: {\"origin\": \"LHR\", \"destination\": \"JFK\", \"date\": \"2026-04-15\", "
        "\"cabin_class\": \"economy\", \"passenger_name\": \"John Smith\"}"
    ))
    user_msg = HumanMessage(content=state["query"])
    response = await llm.ainvoke([extract_prompt, user_msg])

    try:
        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1].lstrip("json").strip()
        params = json.loads(raw)
    except (json.JSONDecodeError, IndexError):
        return {"error": f"Could not parse travel details from query: {state['query']}"}

    origin = params.get("origin", "LHR")
    destination = params.get("destination", "JFK")
    date = params.get("date", "2026-04-15")

    print(f"  Searching {origin} → {destination} on {date}")

    result = await _call_tool(tools, "search_flights", {
        "origin": origin,
        "destination": destination,
        "date": date,
    })

    flights = result.get("flights", [])
    print(f"  Found {len(flights)} flight(s)")

    return {
        "flights": flights,
        "messages": [
            extract_prompt,
            user_msg,
            response,
            HumanMessage(content=f"Search result: {json.dumps(result)}"),
        ],
    }


# ── Node 2: select ────────────────────────────────────────────────────────────

async def select_node(state: BookingState, config: RunnableConfig) -> dict:
    """Pick the best flight and fetch its full details."""
    print("\n[Node 2/4] Selecting best flight...")

    tools = _get_tools(config)
    llm = _llm()

    flights = state.get("flights", [])
    if not flights:
        return {"error": "No flights found for the requested route and date."}

    select_prompt = SystemMessage(content=(
        "You are a flight booking assistant helping select the best flight. "
        "Given the user's request and available flights, choose the best option "
        "and respond with ONLY the flight_id of your choice (e.g. 'FL002')."
    ))
    context = HumanMessage(content=(
        f"User request: {state['query']}\n\n"
        f"Available flights:\n{json.dumps(flights, indent=2)}"
    ))
    response = await llm.ainvoke([select_prompt, context])
    flight_id = response.content.strip().upper().replace('"', "").replace("'", "")

    for flight in flights:
        if flight["flight_id"] in flight_id:
            flight_id = flight["flight_id"]
            break

    print(f"  Selected: {flight_id}")

    details = await _call_tool(tools, "get_flight_details", {"flight_id": flight_id})

    if "error" in details:
        return {"error": details["error"]}

    return {
        "selected_flight": details,
        "messages": state.get("messages", []) + [select_prompt, context, response],
    }


# ── Node 3: payment ───────────────────────────────────────────────────────────

async def payment_node(state: BookingState, config: RunnableConfig) -> dict:
    """Choose a seat, process payment, and create the booking."""
    print("\n[Node 3/4] Processing payment and creating booking...")

    tools = _get_tools(config)
    llm = _llm()

    flight = state.get("selected_flight", {})
    if not flight:
        return {"error": "No flight selected for booking."}

    seat_map = flight.get("seat_map", {})

    cabin_prompt = SystemMessage(content=(
        "You are a flight booking assistant. Given the user's request and available seats, "
        "decide which cabin class and seat to book. "
        "Respond with ONLY JSON: {\"cabin_class\": \"economy\", \"seat\": \"22A\", "
        "\"passenger_name\": \"John Smith\"}. "
        "Use 'Passenger' as name if not specified. Pick from the available seats."
    ))
    cabin_context = HumanMessage(content=(
        f"User request: {state['query']}\n\n"
        f"Available seats: {json.dumps(seat_map)}\n\n"
        f"Flight: {flight.get('flight_number')} {flight.get('airline')} "
        f"{flight.get('origin')} → {flight.get('destination')}"
    ))
    response = await llm.ainvoke([cabin_prompt, cabin_context])

    try:
        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1].lstrip("json").strip()
        booking_params = json.loads(raw)
    except (json.JSONDecodeError, IndexError):
        economy_seats = seat_map.get("economy", [])
        booking_params = {
            "cabin_class": "economy",
            "seat": economy_seats[0] if economy_seats else "22A",
            "passenger_name": "Passenger",
        }

    cabin_class = booking_params.get("cabin_class", "economy")
    seat = booking_params.get("seat", "22A")
    passenger_name = booking_params.get("passenger_name", "Passenger")

    print(f"  Booking {cabin_class} seat {seat} for {passenger_name}")

    result = await _call_tool(tools, "create_booking", {
        "flight_id": flight["flight_id"],
        "passenger_name": passenger_name,
        "cabin_class": cabin_class,
        "seat": seat,
        "payment_method": "credit_card",
        "payment_last4": "4242",
    })

    if "error" in result:
        return {"error": result["error"]}

    print(f"  Booking created: {result.get('booking_id')}")

    return {
        "payment_result": result,
        "messages": state.get("messages", []) + [cabin_prompt, cabin_context, response],
    }


# ── Node 4: confirm ───────────────────────────────────────────────────────────

async def confirm_node(state: BookingState, config: RunnableConfig) -> dict:
    """Fetch the booking confirmation and format a human-readable summary."""
    print("\n[Node 4/4] Generating confirmation...")

    tools = _get_tools(config)
    llm = _llm()

    payment = state.get("payment_result", {})
    booking_id = payment.get("booking_id")

    if not booking_id:
        return {"error": "No booking ID found to confirm."}

    confirmation = await _call_tool(tools, "get_booking_confirmation", {"booking_id": booking_id})

    if "error" in confirmation:
        return {"error": confirmation["error"]}

    confirm_prompt = SystemMessage(content=(
        "You are a flight booking assistant. Write a friendly, concise booking confirmation "
        "message for the passenger. Include all key details: booking reference, flight number, "
        "route, departure/arrival times, seat, cabin class, total price, and payment info."
    ))
    confirm_context = HumanMessage(content=f"Booking details:\n{json.dumps(confirmation, indent=2)}")
    summary_response = await llm.ainvoke([confirm_prompt, confirm_context])

    confirmation["confirmation_message"] = summary_response.content
    print(f"  Confirmation ready: {booking_id}")

    return {
        "confirmation": confirmation,
        "messages": state.get("messages", []) + [confirm_prompt, confirm_context, summary_response],
    }


# ── Graph assembly ─────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    builder = StateGraph(BookingState)
    builder.add_node("search", search_node)
    builder.add_node("select", select_node)
    builder.add_node("payment", payment_node)
    builder.add_node("confirm", confirm_node)

    builder.add_edge(START, "search")
    builder.add_edge("search", "select")
    builder.add_edge("select", "payment")
    builder.add_edge("payment", "confirm")
    builder.add_edge("confirm", END)

    return builder.compile()


# ── Public API ─────────────────────────────────────────────────────────────────

async def run_booking(query: str) -> dict:
    """Run the full booking pipeline for a natural language query."""
    graph = build_graph()

    mcp_client = MultiServerMCPClient(_mcp_server_config())
    tools = await mcp_client.get_tools()

    initial_state: BookingState = {
        "query": query,
        "flights": [],
        "selected_flight": {},
        "payment_result": {},
        "confirmation": {},
        "messages": [],
        "error": "",
    }

    result = await graph.ainvoke(
        initial_state,
        config={"configurable": {"tools": tools}},
    )

    return result
