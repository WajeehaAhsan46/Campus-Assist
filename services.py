"""Application operations. Kept separate from the GUI so they can be tested."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from database import NOCASE, get_db, next_id, verify_password

CATEGORIES = ["Classroom", "Laboratory", "Furniture", "Electricity", "Internet Connectivity", "Other"]
STATUSES = ["Pending", "In Progress", "Resolved"]
FMT = "%Y-%m-%d %H:%M:%S"


class ValidationError(ValueError):
    pass


def _now() -> str:
    return datetime.now().strftime(FMT)


def authenticate(username: str, password: str, db_cfg: dict, role: str | None = None) -> dict[str, Any] | None:
    """Check a login. For students `username` is the registration number (e.g. FA23-BSE-001),
    for the administrator it is the admin ID. When `role` is given the account must have that role,
    so the Student panel never opens an admin account and the other way round."""
    row = get_db(db_cfg).users.find_one({"username": username.strip()}, collation=NOCASE)
    if row and (role is None or row["role"] == role) and verify_password(password, row["password_hash"]):
        return {"id": row["id"], "username": row["username"], "full_name": row["full_name"], "role": row["role"]}
    return None


def submit_complaint(student_id: int, category: str, location: str, description: str, db_cfg: dict) -> int:
    category = category.strip()
    location = location.strip()
    description = description.strip()
    if category not in CATEGORIES:
        raise ValidationError("Please select a valid facility category.")
    if not location:
        raise ValidationError("Location is required.")
    if not description:
        raise ValidationError("Complaint details are required.")
    if len(location) > 100:
        raise ValidationError("Location must be 100 characters or fewer.")
    if len(description) < 10:
        raise ValidationError("Please enter at least 10 characters in the complaint details.")
    if len(description) > 1000:
        raise ValidationError("Complaint details must be 1000 characters or fewer.")
    db = get_db(db_cfg)
    complaint_id = next_id(db.complaints)
    now = _now()
    db.complaints.insert_one({"id": complaint_id, "student_id": student_id, "category": category,
                              "location": location, "description": description, "status": "Pending",
                              "created_at": now, "updated_at": now})
    return complaint_id


def _clean(doc: dict) -> dict:
    doc.pop("_id", None)
    return doc


def get_student_complaints(student_id: int, db_cfg: dict) -> list[dict[str, Any]]:
    rows = get_db(db_cfg).complaints.find({"student_id": student_id}).sort("id", -1)
    return [_clean(r) for r in rows]


def get_all_complaints(db_cfg: dict) -> list[dict[str, Any]]:
    db = get_db(db_cfg)
    students = {u["id"]: u for u in db.users.find()}
    result = []
    for row in db.complaints.find().sort("id", -1):
        owner = students.get(row["student_id"], {})
        row["student_name"] = owner.get("full_name", "Unknown")
        row["student_username"] = owner.get("username", "")
        result.append(_clean(row))
    return result


def update_complaint_status(complaint_id: int, status: str, db_cfg: dict) -> None:
    if status not in STATUSES:
        raise ValidationError("Please select a valid complaint status.")
    res = get_db(db_cfg).complaints.update_one({"id": complaint_id},
                                               {"$set": {"status": status, "updated_at": _now()}})
    if res.matched_count == 0:
        raise ValidationError("The selected complaint no longer exists.")


def get_summary(db_cfg: dict) -> dict[str, Any]:
    complaints = get_db(db_cfg).complaints
    status_counts = {status: 0 for status in STATUSES}
    for row in complaints.aggregate([{"$group": {"_id": "$status", "total": {"$sum": 1}}}]):
        status_counts[row["_id"]] = row["total"]
    categories = [{"category": row["_id"], "total": row["total"]}
                  for row in complaints.aggregate([{"$group": {"_id": "$category", "total": {"$sum": 1}}},
                                                   {"$sort": {"_id": 1}}])]
    return {"total": complaints.count_documents({}), "statuses": status_counts, "categories": categories}
