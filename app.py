import json
import uuid
from datetime import date, datetime
import pandas as pd
import streamlit as st
from db import init_db, get_all_trips, save_trip, delete_trip, get_expenses, add_expense, delete_expense
from gemini_helper import generate_full_trip, parse_natural_expense

st.set_page_config(page_title="Yatra AI — Trip Planner & Expense Tracker", page_icon="🧭", layout="wide")
init_db()

# --- SIDEBAR: TRIP SWITCHER, API KEY & NEW TRIP CREATOR ---
with st.sidebar:
    st.title("🧭 Yatra AI")
    st.caption("Multi-Trip Planner & Expense Database")

    default_key = st.secrets.get("GEMINI_API_KEY1", "") if "GEMINI_API_KEY1" in st.secrets else ""
    api_key = st.text_input("Gemini API Key", value=default_key, type="password", help="Get free key at aistudio.google.com")

    trips = get_all_trips()
    trip_map = {f"{t['title']} ({t['start_date']})": t for t in trips}
    selected_label = st.selectbox("Active Trip", list(trip_map.keys()))
    trip = trip_map[selected_label]

    st.divider()
    with st.expander("➕ Plan a New Trip (Gemini AI)", expanded=False):
        with st.form("new_trip_form"):
            n_title = st.text_input("Trip Name", placeholder="e.g., Mount Abu Weekend")
            n_origin = st.text_input("Origin", value="Nasirabad, Rajasthan")
            n_dest = st.text_input("Destination", placeholder="e.g., Mount Abu, Rajasthan")
            c1, c2 = st.columns(2)
            n_start = c1.date_input("Start Date", value=date(2026, 12, 18))
            n_end = c2.date_input("End Date", value=date(2026, 12, 20))
            n_hotel = st.text_input("Hotel Name", placeholder="e.g., Sterling Mount Abu")
            n_meals = st.selectbox("Included Meals", ["Breakfast & Dinner included", "Breakfast only", "Room only"])
            n_mode = st.selectbox("Travel Mode", ["Car + Local Scooty", "Car Only", "Train + Local Scooty/Cab"])
            c3, c4 = st.columns(2)
            n_fuel = c3.number_input("Petrol (₹/L)", value=120.0, step=1.0)
            n_kmpl = c4.number_input("Car Avg (kmpl)", value=12.0, step=0.5)
            n_notes = st.text_area("Preferences", placeholder="Family trip, vegetarian lunches, sunset points...")
            submitted = st.form_submit_button("✨ Generate Trip with Gemini", use_container_width=True)

            if submitted:
                if not api_key:
                    st.error("Enter your Gemini API Key above first.")
                elif not n_dest:
                    st.error("Please enter a destination.")
                else:
                    with st.spinner("Gemini is building your itinerary, routes, rentals & budget..."):
                        ai_data = generate_full_trip(
                            api_key, n_origin, n_dest, str(n_start), str(n_end),
                            n_hotel or f"Hotel in {n_dest}", n_meals, n_mode, n_fuel, n_kmpl, n_notes
                        )
                        new_trip = {
                            "id": f"trip-{uuid.uuid4().hex[:8]}",
                            "title": n_title or f"{n_dest} Trip",
                            "origin": n_origin,
                            "destination": n_dest,
                            "start_date": str(n_start),
                            "end_date": str(n_end),
                            "hotel": n_hotel or f"Hotel in {n_dest}",
                            "included_meals": n_meals,
                            "travel_mode": n_mode,
                            "fuel_price": n_fuel,
                            "mileage": n_kmpl,
                            **ai_data
                        }
                        save_trip(new_trip)
                        st.success("Trip created and saved to database!")
                        st.rerun()

# --- HEADER SUMMARY ---
st.header(f"{trip['title']}  |  {trip['start_date']} → {trip['end_date']}")
st.markdown(f"**Route:** {trip['origin']} ⇄ {trip['destination']}  •  **Stay:** {trip['hotel']} ({trip['included_meals']})  •  **Mode:** {trip['travel_mode']}")

# --- LIVE BUDGET VS ACTUAL METRICS ---
fuel_est = round((trip.get("round_trip_km", 0) / max(trip.get("mileage", 12), 1)) * trip.get("fuel_price", 120))
total_est = fuel_est + trip.get("toll_cost", 0) + trip.get("rental_cost", 0) + trip.get("ticket_budget", 0) + trip.get("food_budget", 0)
expenses = get_expenses(trip["id"])
total_spent = sum(e["amount"] for e in expenses)
remaining = total_est - total_spent

m1, m2, m3, m4 = st.columns(4)
m1.metric("Estimated Budget", f"₹{total_est:,.0f}")
m2.metric("Actual Spent (DB)", f"₹{total_spent:,.0f}")
m3.metric("Remaining Balance", f"₹{remaining:,.0f}", delta=f"{remaining:,.0f}")
m4.metric("Highway Fuel Est.", f"₹{fuel_est:,.0f}", help=f"{trip.get('round_trip_km')} km @ {trip.get('mileage')} kmpl × ₹{trip.get('fuel_price')}/L")

# --- MAIN TABS ---
tab_itin, tab_exp, tab_budget, tab_places = st.tabs([
    "🗺️ Itinerary & Maps", "💳 Expense Tracker (DB)", "🧮 Budget Estimator", "🛵 Rentals & Cafes"
])

# TAB 1: ITINERARY & MAPS
with tab_itin:
    updated = False
    for d_idx, day in enumerate(trip.get("days", [])):
        col_h, col_btn = st.columns([4, 1])
        col_h.subheader(day["day_label"])
        if day.get("route_url"):
            col_btn.link_button("📍 Open Route in Maps", day["route_url"], use_container_width=True)

        for s_idx, stop in enumerate(day.get("stops", [])):
            checked = st.checkbox(
                f"**{stop['time']} — {stop['title']}**  —  _{stop['note']}_",
                value=stop.get("done", False),
                key=f"{trip['id']}_d{d_idx}_s{s_idx}"
            )
            if checked != stop.get("done", False):
                trip["days"][d_idx]["stops"][s_idx]["done"] = checked
                updated = True
        st.divider()

    if updated:
        save_trip(trip)
        st.toast("Progress saved to database!")

    with st.expander("➕ Add Custom Stop to Itinerary"):
        with st.form("add_stop_form"):
            day_names = [d["day_label"] for d in trip.get("days", [])]
            target_day = st.selectbox("Select Day", day_names)
            s_time = st.text_input("Time", value="04:00 PM")
            s_title = st.text_input("Place / Activity")
            s_note = st.text_input("Notes / Tips")
            if st.form_submit_button("Add Stop"):
                for d in trip["days"]:
                    if d["day_label"] == target_day and s_title:
                        d["stops"].append({"time": s_time, "title": s_title, "note": s_note, "done": False})
                save_trip(trip)
                st.rerun()

# TAB 2: EXPENSE TRACKER (DATABASE-BACKED)
with tab_exp:
    st.subheader("Log a Trip Expense")

    # Gemini Natural Language Quick-Fill
    with st.expander("✨ Quick-Fill Expense with Gemini AI", expanded=False):
        nl_text = st.text_input("Describe your expense naturally", placeholder="e.g., Paid 480 via UPI at Sai Sagar Coffee for cold coffee and snacks on Day 1")
        if st.button("Parse & Save with Gemini"):
            if not api_key:
                st.error("Add your Gemini API Key in the sidebar first.")
            elif nl_text:
                with st.spinner("Parsing expense..."):
                    parsed = parse_natural_expense(api_key, nl_text)
                    add_expense(
                        trip["id"], date.today(), parsed["day_label"], parsed["category"],
                        parsed["description"], parsed["amount"], parsed["payment_mode"], "Akshat"
                    )
                    st.success(f"Saved: ₹{parsed['amount']} ({parsed['category']} — {parsed['description']})")
                    st.rerun()

    # Manual Expense Form
    with st.form("expense_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        e_date = c1.date_input("Date", value=date.today())
        e_day = c2.selectbox("Trip Day", ["Pre-Trip", "Day 1", "Day 2", "Day 3", "Day 4", "Day 5"])
        e_cat = c3.selectbox("Category", ["Fuel", "Tolls", "Scooty/Cab Rental", "Food & Cafes", "Tickets & Entry", "Shopping", "Other"])
        e_amt = c4.number_input("Amount (₹)", min_value=0.0, step=50.0)

        c5, c6, c7 = st.columns([3, 1, 1])
        e_desc = c5.text_input("Description / Merchant", placeholder="e.g., Petrol refill at Nasirabad / City Palace tickets")
        e_mode = c6.selectbox("Payment Mode", ["UPI", "Cash", "FASTag", "Credit/Debit Card"])
        e_by = c7.text_input("Paid By", value="Akshat")

        if st.form_submit_button("💾 Save Expense to Database", use_container_width=True):
            if e_amt > 0 and e_desc:
                add_expense(trip["id"], e_date, e_day, e_cat, e_desc, e_amt, e_mode, e_by)
                st.success("Expense saved!")
                st.rerun()
            else:
                st.warning("Enter both an amount greater than 0 and a description.")

    st.divider()
    if expenses:
        df = pd.DataFrame(expenses)
        col_chart, col_table = st.columns([1, 2])
        with col_chart:
            st.markdown("**Spend by Category (₹)**")
            cat_summary = df.groupby("category")["amount"].sum().sort_values(ascending=False)
            st.bar_chart(cat_summary)

        with col_table:
            st.markdown("**Expense Ledger**")
            st.dataframe(df[["date", "day_label", "category", "description", "amount", "payment_mode", "paid_by"]], use_container_width=True, hide_index=True)

            csv_data = df.to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Download Expenses CSV", data=csv_data, file_name=f"{trip['id']}_expenses.csv", mime="text/csv")

        with st.expander("🗑️ Delete an Expense Entry"):
            del_options = {f"#{e['id']} — {e['day_label']} | {e['category']} | ₹{e['amount']} ({e['description']})": e["id"] for e in expenses}
            del_choice = st.selectbox("Select entry to remove", list(del_options.keys()))
            if st.button("Confirm Delete"):
                delete_expense(del_options[del_choice])
                st.rerun()
    else:
        st.info("No expenses logged for this trip yet. Add your first expense above!")

# TAB 3: BUDGET ESTIMATOR
with tab_budget:
    st.subheader("Adjust Trip Budget Parameters")
    with st.form("budget_form"):
        b1, b2, b3 = st.columns(3)
        new_km = b1.number_input("Total Driving Distance (km)", value=float(trip.get("round_trip_km", 548)), step=10.0)
        new_price = b2.number_input("Petrol Price (₹/L)", value=float(trip.get("fuel_price", 120)), step=1.0)
        new_kmpl = b3.number_input("Car Mileage (kmpl)", value=float(trip.get("mileage", 12)), step=0.5)

        b4, b5, b6, b7 = st.columns(4)
        new_toll = b4.number_input("Tolls (₹)", value=float(trip.get("toll_cost", 2300)), step=100.0)
        new_rent = b5.number_input("Scooty/Cab Rental (₹)", value=float(trip.get("rental_cost", 1000)), step=100.0)
        new_tix = b6.number_input("Entry Tickets & Boat (₹)", value=float(trip.get("ticket_budget", 3800)), step=200.0)
        new_food = b7.number_input("Lunches & Cafes (₹)", value=float(trip.get("food_budget", 2000)), step=200.0)

        if st.form_submit_button("Update Budget in Database"):
            trip.update({
                "round_trip_km": new_km, "fuel_price": new_price, "mileage": new_kmpl,
                "toll_cost": new_toll, "rental_cost": new_rent, "ticket_budget": new_tix, "food_budget": new_food
            })
            save_trip(trip)
            st.success("Budget updated!")
            st.rerun()

# TAB 4: RENTALS & CAFES
with tab_places:
    c_rent, c_cafe = st.columns(2)
    with c_rent:
        st.subheader("🛵 Local Scooty / Bike Rentals")
        for r in trip.get("rentals", []):
            st.markdown(f"**{r['name']}**  \n📍 {r['area']} • 💰 {r['rate']} • 🕒 {r['hours']}")
            st.divider()

    with c_cafe:
        st.subheader("☕ Cafes & Lunch Stops Along Route")
        for c in trip.get("cafes", []):
            st.markdown(f"**{c['name']}** ({c['day']})  \n📍 {c['area']} • 🍽️ {c['specialty']}")
            st.divider()