"""Optional: load realistic sample data so the dashboard looks populated.

Run once from this folder:   py demo_data.py
Adds a few student accounts (login = registration number) and sample complaints. It does nothing if
complaints already exist (use  py demo_data.py --force  to add them anyway).
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta

from database import DB_CONFIG, NOCASE, add_user, get_db, initialize_database, next_id

STUDENTS = [
    ("FA23-BSE-014", "Ayesha Khan"),
    ("FA23-BSE-027", "Hamza Ali"),
    ("FA23-BSE-033", "Fatima Noor"),
    ("FA23-BSE-041", "Usman Tariq"),
    ("FA23-BSE-052", "Sara Malik"),
]

# (student reg. no., category, location, description, status, days_ago, hours_to_update)
COMPLAINTS = [
    ("FA23-BSE-014", "Classroom", "Block A - Room 12", "The ceiling fan is making a loud noise and runs very slowly during lectures.", "Resolved", 9, 30),
    ("FA23-BSE-027", "Laboratory", "CS Lab 2", "Six computers in the second row do not boot and show a black screen.", "In Progress", 7, 20),
    ("FA23-BSE-033", "Internet Connectivity", "Library - Ground Floor", "Wi-Fi keeps disconnecting every few minutes and speed is extremely slow.", "In Progress", 6, 15),
    ("FA23-BSE-041", "Electricity", "Block B - Corridor 1", "Two tube lights are not working, the corridor is dark in the evening.", "Pending", 5, 0),
    ("FA23-BSE-052", "Furniture", "Block A - Room 07", "Several chairs have broken armrests and one desk is wobbly.", "Resolved", 5, 40),
    ("FA23-BSE-014", "Electricity", "Girls Common Room", "Power sockets near the window give sparks when a charger is plugged in.", "Pending", 4, 0),
    ("FA23-BSE-027", "Classroom", "Block C - Room 21", "The multimedia projector is not displaying any image, only a blue screen.", "In Progress", 4, 10),
    ("FA23-BSE-033", "Laboratory", "Networking Lab", "Network switch in the lab is faulty, half of the ports do not respond.", "Pending", 3, 0),
    ("FA23-BSE-041", "Internet Connectivity", "Block B - Room 04", "No Wi-Fi signal inside the classroom during morning sessions.", "Resolved", 3, 26),
    ("FA23-BSE-052", "Other", "Cafeteria", "Drinking water cooler is leaking and the floor stays wet.", "In Progress", 2, 6),
    ("FA23-BSE-014", "Furniture", "Seminar Hall", "The podium is damaged and the microphone stand is missing.", "Pending", 2, 0),
    ("FA23-BSE-027", "Electricity", "CS Lab 1", "The air conditioner trips the breaker every time the lab is full.", "Pending", 1, 0),
    ("FA23-BSE-033", "Classroom", "Block A - Room 15", "Whiteboard is badly stained and markers are never available.", "Resolved", 1, 8),
    ("FA23-BSE-041", "Internet Connectivity", "Hostel Common Area", "Internet is down since yesterday evening, we cannot access the portal.", "Pending", 0, 0),
]


def main(force: bool = False) -> None:
    initialize_database(DB_CONFIG)
    db = get_db(DB_CONFIG)
    if db.complaints.count_documents({}) and not force:
        print("Complaints already exist - nothing added. Use --force to add anyway.")
        return
    ids = {}
    for reg_no, full_name in STUDENTS:
        row = db.users.find_one({"username": reg_no}, collation=NOCASE)
        ids[reg_no] = row["id"] if row else add_user(db, reg_no, "student123", full_name, "Student")
    now = datetime.now()
    next_cid = next_id(db.complaints)
    for i, (user, cat, loc, desc, status, days, hrs) in enumerate(COMPLAINTS):
        created = now - timedelta(days=days, hours=(i * 3) % 9 + 1)
        updated = created + timedelta(hours=hrs) if status != "Pending" else created
        db.complaints.insert_one({
            "id": next_cid + i, "student_id": ids[user], "category": cat, "location": loc,
            "description": desc, "status": status,
            "created_at": created.strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": min(updated, now).strftime("%Y-%m-%d %H:%M:%S")})
    print(f"Added {len(STUDENTS)} demo students (password: student123) and {len(COMPLAINTS)} sample complaints.")


if __name__ == "__main__":
    main("--force" in sys.argv)
