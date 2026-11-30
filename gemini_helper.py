import json
from typing import List
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

class StopItem(BaseModel):
    time: str = Field(description="Time e.g. 09:30 AM")
    title: str = Field(description="Place or activity name")
    note: str = Field(description="Practical tip, distance, or parking advice")
    done: bool = False

class DayPlan(BaseModel):
    day_label: str = Field(description="e.g. Day 1 — Dec 4 (Arrival & Lakes)")
    route_url: str = Field(description="Google Maps directions URL https://www.google.com/maps/dir/...")
    stops: List[StopItem]

class RentalItem(BaseModel):
    name: str
    area: str
    rate: str
    hours: str

class CafeItem(BaseModel):
    name: str
    day: str
    area: str
    specialty: str

class GeneratedTripPlan(BaseModel):
    round_trip_km: float
    toll_cost: float
    rental_cost: float
    ticket_budget: float
    food_budget: float
    days: List[DayPlan]
    rentals: List[RentalItem]
    cafes: List[CafeItem]

class ParsedExpense(BaseModel):
    day_label: str = Field(description="e.g. Day 1, Day 2, or Pre-Trip")
    category: str = Field(description="One of: Fuel, Tolls, Scooty/Cab Rental, Food & Cafes, Tickets & Entry, Shopping, Other")
    description: str
    amount: float
    payment_mode: str = Field(description="One of: UPI, Cash, Credit/Debit Card, FASTag")

def generate_full_trip(api_key: str, origin: str, destination: str, start_date: str, end_date: str,
                       hotel: str, included_meals: str, travel_mode: str, fuel_price: float,
                       mileage: float, notes: str) -> dict:
    client = genai.Client(api_key=api_key)
    prompt = f"""
    Plan a detailed, practical trip from {origin} to {destination} from {start_date} to {end_date}.
    Hotel: {hotel} ({included_meals}).
    Travel mode: {travel_mode}. Car fuel price: ₹{fuel_price}/L, mileage: {mileage} kmpl.
    User preferences: {notes}.
    
    Provide:
    1. Realistic round-trip driving distance in km, highway toll estimate in INR, local rental estimate, entry tickets estimate, and food budget (accounting for {included_meals}).
    2. Day-by-day itinerary with logical geographical routing and working Google Maps multi-stop URLs (https://www.google.com/maps/dir/Place1/Place2).
    3. 3-5 local scooty/bike/cab rental options near the hotel.
    4. 5-8 curated cafes and restaurants right along the daily sightseeing routes.
    """
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GeneratedTripPlan,
            temperature=0.4,
        ),
    )
    return json.loads(response.text)

def parse_natural_expense(api_key: str, text_input: str) -> dict:
    client = genai.Client(api_key=api_key)
    prompt = f"Extract structured expense details in INR from this text: '{text_input}'"
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ParsedExpense,
            temperature=0.1,
        ),
    )
    return json.loads(response.text)