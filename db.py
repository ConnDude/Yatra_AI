import json
import os
from datetime import datetime
import streamlit as st
from sqlalchemy import create_engine, text

def get_engine():
    db_url = None
    try:
        if "DATABASE_URL" in st.secrets and st.secrets["DATABASE_URL"]:
            db_url = st.secrets["DATABASE_URL"]
    except Exception:
        pass

    if not db_url:
        db_url = os.getenv("DATABASE_URL", "sqlite:///yatra_trips.db")

    # Ensure SQLAlchemy uses postgresql:// scheme
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)

    connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    return create_engine(db_url, connect_args=connect_args, pool_pre_ping=True)

engine = get_engine()

DEFAULT_UDAIPUR_TRIP = {
    "id": "udaipur-dec-2026",
    "title": "Udaipur Road Trip",
    "origin": "Nasirabad, Rajasthan",
    "destination": "Udaipur, Rajasthan",
    "start_date": "2026-12-04",
    "end_date": "2026-12-06",
    "hotel": "Sterling Jaisinghgarh - Udaipur (Haridas Ji Ki Magri)",
    "included_meals": "Breakfast & Dinner included at Hotel",
    "travel_mode": "Car + Local Scooty",
    "fuel_price": 120.0,
    "mileage": 12.0,
    "round_trip_km": 548.0,
    "toll_cost": 2300.0,
    "rental_cost": 1000.0,
    "ticket_budget": 3800.0,
    "food_budget": 2000.0,
    "days": [
        {
            "day_label": "Day 1 — Dec 4 (Drive + Evening Lakes)",
            "route_url": "https://www.google.com/maps/dir/Nasirabad,+Rajasthan/Sterling+Jaisinghgarh+-+Udaipur",
            "stops": [
                {"time": "07:30 AM", "title": "Depart Nasirabad by Car", "note": "271 km via NH 48 / NH 758 (~4.5 hrs). Tea halt near Bhilwara.", "done": False},
                {"time": "01:00 PM", "title": "Check-in at Sterling Jaisinghgarh & Rent Scooty", "note": "Pick up scooty from Perfect Bike Rental (Malla Talai, 1 km away).", "done": False},
                {"time": "04:30 PM", "title": "Karni Mata Ropeway Sunset", "note": "Ride scooty to Doodh Talai for panoramic lake sunset views.", "done": False},
                {"time": "07:00 PM", "title": "Fateh Sagar Promenade & Hotel Dinner", "note": "Cold coffee at Sai Sagar Coffee, then return to hotel for dinner.", "done": False}
            ]
        },
        {
            "day_label": "Day 2 — Dec 5 (Royal Heritage Loop by Scooty)",
            "route_url": "https://www.google.com/maps/dir/Sterling+Jaisinghgarh+-+Udaipur/City+Palace,+Udaipur/Saheliyon+ki+bari,+Udaipur/Sterling+Jaisinghgarh+-+Udaipur",
            "stops": [
                {"time": "09:30 AM", "title": "City Palace & Jagdish Temple", "note": "Park scooty once near Jagdish Chowk; walk between palace & temple.", "done": False},
                {"time": "01:30 PM", "title": "Old City Lunch", "note": "Millets of Mewar or Marwadi Bhojanalaya near Jagdish Chowk.", "done": False},
                {"time": "03:30 PM", "title": "Saheliyon ki Bari & Lake Pichola Boat Ride", "note": "15-min scooty ride north, then return to ghats for sunset boat ride.", "done": False},
                {"time": "07:00 PM", "title": "Bagore Ki Haveli Dharohar Show", "note": "Reach by 6:15 PM for tickets; dinner back at Sterling Jaisinghgarh.", "done": False}
            ]
        },
        {
            "day_label": "Day 3 — Dec 6 (Monsoon Palace & Return Drive)",
            "route_url": "https://www.google.com/maps/dir/Sterling+Jaisinghgarh+-+Udaipur/Monsoon+Palace,+Udaipur/Nasirabad,+Rajasthan",
            "stops": [
                {"time": "09:00 AM", "title": "Return Scooty & Checkout", "note": "Have hotel breakfast, return scooty, load luggage in car.", "done": False},
                {"time": "10:00 AM", "title": "Monsoon Palace (Sajjangarh)", "note": "Only 5 km from hotel; great Aravalli morning views.", "done": False},
                {"time": "12:15 PM", "title": "Lunch on Sajjangarh Road & Drive Home", "note": "Lunch at Suryavanshi Rooftop / Sankalp, then 4.5 hr drive to Nasirabad.", "done": False}
            ]
        }
    ],
    "rentals": [
        {"name": "Perfect Bike Rental Service", "area": "Sajjangarh Rd, Malla Talai (1 km)", "rate": "₹400–₹500/day", "hours": "Open 24 Hours"},
        {"name": "Sailani Bike on Rent", "area": "Outside Chandpole, Ambamata (2 km)", "rate": "₹400–₹550/day", "hours": "6:30 AM – 10:30 PM"},
        {"name": "Krishna Bike Rental Udaipur", "area": "Jada Ganesh Ji Chowk, Chandpole (2 km)", "rate": "₹450–₹600/day", "hours": "Open 24 Hours"}
    ],
    "cafes": [
        {"name": "Sai Sagar Coffee & More", "day": "Day 1", "area": "Fateh Sagar Lake", "specialty": "Cold coffee, kulhad chai, Maggi"},
        {"name": "Hello Boho Lakeview Rooftop", "day": "Day 1", "area": "Imli Ghat", "specialty": "Sunset views, wood-fired pizza"},
        {"name": "Millets Of Mewar", "day": "Day 2", "area": "City Palace Rd", "specialty": "Rajasthani thali & healthy millet meals"},
        {"name": "Marwadi Bhojanalaya", "day": "Day 2", "area": "Jagdish Chowk", "specialty": "Authentic Dal Baati Churma"},
        {"name": "The Suryavanshi Rooftop", "day": "Day 3", "area": "Monsoon Palace Rd", "specialty": "North Indian lunch before highway exit"}
    ]
}

def init_db():
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS trips (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                destination TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                data_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id TEXT NOT NULL,
                expense_date TEXT NOT NULL,
                day_label TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                payment_mode TEXT NOT NULL,
                paid_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """) if engine.url.drivername.startswith("sqlite") else text("""
            CREATE TABLE IF NOT EXISTS expenses (
                id SERIAL PRIMARY KEY,
                trip_id TEXT NOT NULL,
                expense_date TEXT NOT NULL,
                day_label TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                amount DOUBLE PRECISION NOT NULL,
                payment_mode TEXT NOT NULL,
                paid_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """))

        existing = conn.execute(text("SELECT COUNT(*) FROM trips WHERE id = :id"), {"id": DEFAULT_UDAIPUR_TRIP["id"]}).scalar()
        if existing == 0:
            conn.execute(
                text("INSERT INTO trips (id, title, destination, start_date, end_date, data_json, created_at) VALUES (:id, :title, :dest, :sd, :ed, :dj, :ca)"),
                {
                    "id": DEFAULT_UDAIPUR_TRIP["id"],
                    "title": DEFAULT_UDAIPUR_TRIP["title"],
                    "dest": DEFAULT_UDAIPUR_TRIP["destination"],
                    "sd": DEFAULT_UDAIPUR_TRIP["start_date"],
                    "ed": DEFAULT_UDAIPUR_TRIP["end_date"],
                    "dj": json.dumps(DEFAULT_UDAIPUR_TRIP),
                    "ca": datetime.utcnow().isoformat()
                }
            )

def get_all_trips():
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT id, title, destination, start_date, end_date, data_json FROM trips ORDER BY start_date DESC")).fetchall()
    return [json.loads(r[5]) for r in rows]

def save_trip(trip_dict):
    with engine.begin() as conn:
        exists = conn.execute(text("SELECT COUNT(*) FROM trips WHERE id = :id"), {"id": trip_dict["id"]}).scalar()
        if exists:
            conn.execute(
                text("UPDATE trips SET title=:title, destination=:dest, start_date=:sd, end_date=:ed, data_json=:dj WHERE id=:id"),
                {
                    "id": trip_dict["id"],
                    "title": trip_dict["title"],
                    "dest": trip_dict["destination"],
                    "sd": trip_dict["start_date"],
                    "ed": trip_dict["end_date"],
                    "dj": json.dumps(trip_dict)
                }
            )
        else:
            conn.execute(
                text("INSERT INTO trips (id, title, destination, start_date, end_date, data_json, created_at) VALUES (:id, :title, :dest, :sd, :ed, :dj, :ca)"),
                {
                    "id": trip_dict["id"],
                    "title": trip_dict["title"],
                    "dest": trip_dict["destination"],
                    "sd": trip_dict["start_date"],
                    "ed": trip_dict["end_date"],
                    "dj": json.dumps(trip_dict),
                    "ca": datetime.utcnow().isoformat()
                }
            )

def delete_trip(trip_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM expenses WHERE trip_id = :id"), {"id": trip_id})
        conn.execute(text("DELETE FROM trips WHERE id = :id"), {"id": trip_id})

def get_expenses(trip_id):
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT id, expense_date, day_label, category, description, amount, payment_mode, paid_by FROM expenses WHERE trip_id = :tid ORDER BY id DESC"),
            {"tid": trip_id}
        ).fetchall()
    return [
        {
            "id": r[0], "date": r[1], "day_label": r[2], "category": r[3],
            "description": r[4], "amount": float(r[5]), "payment_mode": r[6], "paid_by": r[7]
        }
        for r in rows
    ]

def add_expense(trip_id, expense_date, day_label, category, description, amount, payment_mode, paid_by):
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO expenses (trip_id, expense_date, day_label, category, description, amount, payment_mode, paid_by, created_at)
                VALUES (:tid, :ed, :dl, :cat, :desc, :amt, :pm, :pb, :ca)
            """),
            {
                "tid": trip_id, "ed": str(expense_date), "dl": day_label,
                "cat": category, "desc": description, "amt": float(amount),
                "pm": payment_mode, "pb": paid_by, "ca": datetime.utcnow().isoformat()
            }
        )

def delete_expense(expense_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM expenses WHERE id = :id"), {"id": expense_id})