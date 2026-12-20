"""Quick check that the MongoDB server is running and shows what is stored:   py check_database.py"""
from database import DB_CONFIG, DatabaseError, get_db

print("Server address :", DB_CONFIG["uri"])
print("Database name  :", DB_CONFIG["database"])
try:
    db = get_db(DB_CONFIG)
    db.client.admin.command("ping")
except DatabaseError as exc:
    print("\nRESULT: NOT CONNECTED - MongoDB is not running.\nStart the 'MongoDB Server' service (see MONGODB_SETUP.md, Step 3).")
    raise SystemExit(1)
print("\nRESULT: CONNECTED to MongoDB", db.client.server_info()["version"])
for name in ("users", "complaints"):
    print(f"  collection {name:<11}: {db[name].count_documents({})} documents")
print("\nLatest complaints:")
for row in db.complaints.find({}, {"_id": 0}).sort("id", -1).limit(5):
    print(f"  #{row['id']:<3} {row['category']:<22} {row['location']:<24} {row['status']}")
