"""Exports the MongoDB database to JSON files (for the 'database export' submission item).

    py export_database.py        ->  creates the folder ../database_export/ with users.json and complaints.json
Restore later with MongoDB Compass (Add Data -> Import JSON) or: py import_database.py
"""
import json
from pathlib import Path

from bson import json_util

from database import DB_CONFIG, get_db, initialize_database

OUT = Path(__file__).resolve().parent.parent / "database_export"
OUT.mkdir(exist_ok=True)
initialize_database(DB_CONFIG)
db = get_db(DB_CONFIG)
for name in ("users", "complaints"):
    docs = list(db[name].find({}, {"_id": 0}).sort("id", 1))
    (OUT / f"{name}.json").write_text(json.dumps(docs, indent=2, default=json_util.default), encoding="utf-8")
    print(f"{name}: {len(docs)} documents -> {OUT / (name + '.json')}")
