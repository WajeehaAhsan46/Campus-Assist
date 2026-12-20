import os
import unittest

from database import DB_CONFIG, get_db, initialize_database
from services import (
    authenticate, submit_complaint, get_student_complaints,
    update_complaint_status, get_summary, ValidationError,
)

TEST_DB = dict(DB_CONFIG, database="campus_complaints_test")   # separate database, real data is never touched


class ComplaintSystemTests(unittest.TestCase):
    def setUp(self):
        self.db = TEST_DB
        initialize_database(self.db)
        get_db(self.db).complaints.delete_many({})
        self.student = authenticate("FA23-BSE-001", "student123", self.db, role="Student")

    def test_student_can_submit_and_view_complaint(self):
        complaint_id = submit_complaint(self.student["id"], "Classroom", "Block A Room 12",
                                        "Ceiling fan is not working properly.", self.db)
        complaints = get_student_complaints(self.student["id"], self.db)
        self.assertEqual(complaints[0]["id"], complaint_id)
        self.assertEqual(complaints[0]["status"], "Pending")

    def test_blank_complaint_is_rejected_negative_case(self):
        with self.assertRaises(ValidationError):
            submit_complaint(self.student["id"], "Classroom", "", "", self.db)

    def test_admin_status_update_changes_summary(self):
        complaint_id = submit_complaint(self.student["id"], "Internet Connectivity", "Library",
                                        "Wi-Fi connection keeps disconnecting.", self.db)
        update_complaint_status(complaint_id, "Resolved", self.db)
        summary = get_summary(self.db)
        self.assertEqual(summary["total"], 1)
        self.assertEqual(summary["statuses"]["Resolved"], 1)

    def test_student_cannot_open_admin_panel_negative_case(self):
        self.assertIsNone(authenticate("FA23-BSE-001", "student123", self.db, role="Admin"))
        self.assertIsNone(authenticate("admin", "wrong-password", self.db, role="Admin"))
        self.assertIsNotNone(authenticate("admin", "admin123", self.db, role="Admin"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
