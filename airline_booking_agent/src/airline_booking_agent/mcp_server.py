"""MCP Server — exposes flight data as tools via FastMCP."""

import json
import random
import string
from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

DATA_FILE = Path(__file__).parent.parent.parent / "data" / "flights.json"

mcp = FastMCP("Airline Booking MCP Server")


def _load_data() -> dict:
    with open(DATA_FILE) as f:
        return json.load(f)


def _save_data(data: dict) -> None:
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def _generate_booking_id() -> str:
    suffix = "".join(random.choices(string.digits, k=4))
    return f"BK{suffix}"


@mcp.tool()
def search_flights(origin: str, destination: str, date: str) -> str:
    """Search for available flights between two airports on a given date.

    Args:
        origin: IATA airport code for departure (e.g. 'LHR')
        destination: IATA airport code for arrival (e.g. 'JFK')
        date: Travel date in YYYY-MM-DD format

    Returns:
        JSON string with matching flights and their prices/availability.
    """
    data = _load_data()
    origin = origin.upper().strip()
    destination = destination.upper().strip()

    matches = []
    for flight in data["flights"]:
        if flight["origin"] == origin and flight["destination"] == destination:
            dep_date = flight["departure"][:10]
            if dep_date == date:
                total_seats = (
                    flight["seats_economy"]
                    + flight["seats_business"]
                    + flight["seats_first"]
                )
                matches.append({
                    "flight_id": flight["flight_id"],
                    "flight_number": flight["flight_number"],
                    "airline": flight["airline"],
                    "origin": flight["origin"],
                    "destination": flight["destination"],
                    "departure": flight["departure"],
                    "arrival": flight["arrival"],
                    "duration_minutes": flight["duration_minutes"],
                    "stops": flight["stops"],
                    "price_economy": flight["price_economy"],
                    "price_business": flight["price_business"],
                    "price_first": flight["price_first"],
                    "seats_available": total_seats,
                    "meal_included": flight["meal_included"],
                    "baggage_allowance_kg": flight["baggage_allowance_kg"],
                })

    result = {
        "origin": origin,
        "destination": destination,
        "date": date,
        "flights_found": len(matches),
        "flights": matches,
    }
    return json.dumps(result)


@mcp.tool()
def get_flight_details(flight_id: str) -> str:
    """Get full details for a specific flight including available seats.

    Args:
        flight_id: The flight ID (e.g. 'FL001')

    Returns:
        JSON string with complete flight details and seat map.
    """
    data = _load_data()
    flight_id = flight_id.upper().strip()

    flight = next((f for f in data["flights"] if f["flight_id"] == flight_id), None)
    if not flight:
        return json.dumps({"error": f"Flight {flight_id} not found"})

    seat_map = data.get("seat_maps", {}).get(flight_id, {})

    return json.dumps({
        **flight,
        "seat_map": seat_map,
        "origin_info": data["airports"].get(flight["origin"], {}),
        "destination_info": data["airports"].get(flight["destination"], {}),
    })


@mcp.tool()
def get_airport_info(iata_code: str) -> str:
    """Get information about an airport by its IATA code.

    Args:
        iata_code: 3-letter IATA airport code (e.g. 'LHR', 'JFK')

    Returns:
        JSON string with airport name, city, country, and timezone.
    """
    data = _load_data()
    code = iata_code.upper().strip()
    airport = data["airports"].get(code)

    if not airport:
        return json.dumps({"error": f"Airport {code} not found"})

    return json.dumps({"iata_code": code, **airport})


@mcp.tool()
def create_booking(
    flight_id: str,
    passenger_name: str,
    cabin_class: str,
    seat: str,
    payment_method: str,
    payment_last4: str,
) -> str:
    """Create a flight booking and process payment.

    Args:
        flight_id: The flight ID to book (e.g. 'FL001')
        passenger_name: Full name of the passenger
        cabin_class: Cabin class — 'economy', 'business', or 'first'
        seat: Seat number (e.g. '22A')
        payment_method: Payment method — 'credit_card' or 'debit_card'
        payment_last4: Last 4 digits of the payment card

    Returns:
        JSON string with booking confirmation or error details.
    """
    data = _load_data()
    flight_id = flight_id.upper().strip()
    cabin_class = cabin_class.lower().strip()

    flight = next((f for f in data["flights"] if f["flight_id"] == flight_id), None)
    if not flight:
        return json.dumps({"error": f"Flight {flight_id} not found"})

    price_key = f"price_{cabin_class}"
    seats_key = f"seats_{cabin_class}"

    if price_key not in flight or flight[price_key] is None:
        return json.dumps({"error": f"Cabin class '{cabin_class}' not available on this flight"})

    if flight.get(seats_key, 0) <= 0:
        return json.dumps({"error": f"No {cabin_class} seats available on flight {flight_id}"})

    seat_map = data.get("seat_maps", {}).get(flight_id, {})
    available_seats = seat_map.get(cabin_class, [])
    if seat not in available_seats:
        return json.dumps({
            "error": f"Seat {seat} not available. Available {cabin_class} seats: {available_seats}"
        })

    booking_id = _generate_booking_id()
    while any(b["booking_id"] == booking_id for b in data["bookings"]):
        booking_id = _generate_booking_id()

    price = flight[price_key]
    booking = {
        "booking_id": booking_id,
        "flight_id": flight_id,
        "flight_number": flight["flight_number"],
        "passenger_name": passenger_name,
        "seat": seat,
        "cabin_class": cabin_class,
        "price_paid": price,
        "currency": "USD",
        "status": "confirmed",
        "booked_at": datetime.utcnow().isoformat(),
        "payment_method": payment_method,
        "payment_last4": payment_last4,
    }

    # Persist booking and decrement seat count
    data["bookings"].append(booking)
    flight[seats_key] -= 1
    seat_map.get(cabin_class, []).remove(seat)
    _save_data(data)

    return json.dumps({
        "success": True,
        "booking_id": booking_id,
        "message": f"Booking confirmed! Reference: {booking_id}",
        "booking": booking,
        "flight": {
            "flight_number": flight["flight_number"],
            "airline": flight["airline"],
            "origin": flight["origin"],
            "destination": flight["destination"],
            "departure": flight["departure"],
            "arrival": flight["arrival"],
        },
    })


@mcp.tool()
def get_booking_confirmation(booking_id: str) -> str:
    """Retrieve full booking confirmation details.

    Args:
        booking_id: The booking reference (e.g. 'BK1234')

    Returns:
        JSON string with complete booking and flight details.
    """
    data = _load_data()
    booking_id = booking_id.upper().strip()

    booking = next((b for b in data["bookings"] if b["booking_id"] == booking_id), None)
    if not booking:
        return json.dumps({"error": f"Booking {booking_id} not found"})

    flight = next((f for f in data["flights"] if f["flight_id"] == booking["flight_id"]), None)

    origin_info = data["airports"].get(flight["origin"], {}) if flight else {}
    dest_info = data["airports"].get(flight["destination"], {}) if flight else {}

    return json.dumps({
        "booking_id": booking_id,
        "status": booking["status"],
        "passenger_name": booking["passenger_name"],
        "seat": booking["seat"],
        "cabin_class": booking["cabin_class"],
        "price_paid": booking["price_paid"],
        "currency": booking["currency"],
        "payment_method": booking["payment_method"],
        "payment_last4": booking["payment_last4"],
        "booked_at": booking["booked_at"],
        "flight": {
            "flight_number": flight["flight_number"] if flight else "N/A",
            "airline": flight["airline"] if flight else "N/A",
            "origin": flight["origin"] if flight else "N/A",
            "origin_city": origin_info.get("city", ""),
            "destination": flight["destination"] if flight else "N/A",
            "destination_city": dest_info.get("city", ""),
            "departure": flight["departure"] if flight else "N/A",
            "arrival": flight["arrival"] if flight else "N/A",
            "aircraft": flight["aircraft"] if flight else "N/A",
            "meal_included": flight["meal_included"] if flight else False,
            "baggage_allowance_kg": flight["baggage_allowance_kg"] if flight else 0,
        },
    })


if __name__ == "__main__":
    mcp.run()
