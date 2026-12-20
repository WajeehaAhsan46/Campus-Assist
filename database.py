"""MongoDB (Community Server, local) setup for the Campus Complaint & Maintenance Management System.

The data is stored on the local MongoDB server (mongodb://localhost:27017), database
`campus_complaints`, with exactly 2 collections: `users` and `complaints`.
View it with MongoDB Compass or mongosh (see MONGODB_SETUP.md).
Connection settings are read from db_config.ini.
"""
from __future__ import annotations

import configparser
import hashlib
import os
from pathlib import Path

from pymongo import ASCENDING, MongoClient
from pymongo.collation import Collation
from pymongo.errors import PyMongoError

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "db_config.ini"
DatabaseError = PyMongoError
# usernames (registration numbers) are compared without regard to upper/lower case
NOCASE = Collation(locale="en", strength=2)


def load_config() -> dict:
    """Read db_config.ini (environment variables CAMPUS_DB_* override it, used by the tests)."""
    parser = configparser.ConfigParser()
    parser.read(CONFIG_FILE)
    sec = parser["mongodb"] if parser.has_section("mongodb") else {}
    return {
        "uri": os.environ.get("CAMPUS_DB_URI", sec.get("uri", "mongodb://localhost:27017")),
        "database": os.environ.get("CAMPUS_DB_NAME", sec.get("database", "campus_complaints")),
    }


DB_CONFIG = load_config()
_CLIENTS: dict[str, MongoClient] = {}


def get_db(cfg: dict = DB_CONFIG):
    """Return the database object (one shared client per server address)."""
    client = _CLIENTS.get(cfg["uri"])
    if client is None:
        client = _CLIENTS[cfg["uri"]] = MongoClient(cfg["uri"], serverSelectionTimeoutMS=3000)
    return client[cfg["database"]]


def next_id(collection) -> int:
    """Simple running number (1, 2, 3 ...) used as the visible ID of users and complaints."""
    last = collection.find_one(sort=[("id", -1)], projection={"id": 1})
    return (last["id"] + 1) if last else 1


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 180_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 180_000)
        return actual.hex() == digest_hex
    except (ValueError, TypeError):
        return False


def add_user(db, username: str, password: str, full_name: str, role: str) -> int:
    uid = next_id(db.users)
    db.users.insert_one({"id": uid, "username": username, "password_hash": hash_password(password),
                         "full_name": full_name, "role": role})
    return uid


def initialize_database(cfg: dict = DB_CONFIG) -> None:
    """Connect to the server, create the 2 collections/indexes and the demo accounts if missing."""
    db = get_db(cfg)
    db.client.admin.command("ping")                      # fails fast if MongoDB is not running
    db.users.create_index([("username", ASCENDING)], unique=True, collation=NOCASE)
    db.complaints.create_index([("id", ASCENDING)], unique=True)
    db.complaints.create_index([("student_id", ASCENDING)])
    # students log in with their registration number, the administrator with an admin ID
    for username, password, full_name, role in (
        ("admin", "admin123", "System Administrator", "Admin"),
        ("FA23-BSE-001", "student123", "Demo Student", "Student"),
    ):
        if not db.users.find_one({"username": username}, collation=NOCASE):
            add_user(db, username, password, full_name, role)
