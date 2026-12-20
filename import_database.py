"""Loads database_export/users.json and complaints.json into MongoDB (only into empty collections)."""
import json
from pathlib import Path

from database import DB_CONFIG, get_db, initialize_database

SRC = Path(__file__).resolve().parent.parent / "database_export"
initialize_database(DB_CONFIG)
db = get_db(DB_CONFIG)
for name in ("users", "complaints"):
    docs = json.loads((SRC / f"{name}.json").read_text(encoding="utf-8"))
    existing = {d["id"] for d in db[name].find({}, {"id": 1})}
    new = [d for d in docs if d["id"] not in existing]
    if name == "users":
        new = [d for d in new if not db.users.find_one({"username": d["username"]})]
    if new:
        db[name].insert_many(new)
    print(f"{name}: {len(new)} documents imported")
