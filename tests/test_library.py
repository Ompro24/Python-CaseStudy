import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from main import Library


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "library.json"
        self.library = Library(self.path)

    def tearDown(self):
        self.folder.cleanup()

    def add_book_loan(self):
        self.library.add_member("M001", "Asha Nair")
        self.library.add_resource("physical_book", "B001", "A Python Book")
        return self.library.issue("B001", "M001", date(2026, 1, 1))

    def test_due_date_has_no_fine_but_next_day_does(self):
        loan = self.add_book_loan()
        self.assertEqual(loan.due_date, date(2026, 1, 15))
        self.library.return_item(loan.loan_id, date(2026, 1, 16))
        self.assertEqual(self.library.reconcile(date(2026, 1, 16))["total_outstanding_fine_rupees"], 2)

    def test_digital_resource_has_its_own_period_and_rate(self):
        self.library.add_member("M001", "Asha Nair")
        self.library.add_resource("digital_resource", "D001", "Python eBook")
        loan = self.library.issue("D001", "M001", date(2026, 1, 1))
        self.assertEqual(loan.due_date, date(2026, 1, 8))
        self.library.return_item(loan.loan_id, date(2026, 1, 10))
        self.assertEqual(self.library.reconcile(date(2026, 1, 10))["total_outstanding_fine_rupees"], 2)

    def test_duplicate_issue_and_second_return_are_rejected(self):
        loan = self.add_book_loan()
        with self.assertRaises(ValueError):
            self.library.issue("B001", "M001", date(2026, 1, 2))
        self.library.return_item(loan.loan_id, date(2026, 1, 15))
        with self.assertRaises(ValueError):
            self.library.return_item(loan.loan_id, date(2026, 1, 16))

    def test_unknown_ids_and_invalid_return_are_rejected(self):
        loan = self.add_book_loan()
        with self.assertRaises(ValueError):
            self.library.issue("MISSING", "M001", date(2026, 1, 2))
        with self.assertRaises(ValueError):
            self.library.return_item(loan.loan_id, date(2025, 12, 31))

    def test_records_survive_restart_and_report_returned_loan(self):
        loan = self.add_book_loan()
        self.library.return_item(loan.loan_id, date(2026, 1, 20))
        restarted = Library(self.path)
        report = restarted.reconcile(date(2026, 1, 20))
        self.assertEqual(restarted.search("M001").name, "Asha Nair")
        self.assertEqual(len(report["returned"]), 1)
        self.assertEqual(report["total_outstanding_fine_rupees"], 10)

    def test_malformed_json_is_not_overwritten(self):
        self.path.write_text("{bad json", encoding="utf-8")
        with self.assertRaises(ValueError):
            Library(self.path)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{bad json")

    def test_generated_loan_id_skips_existing_id(self):
        self.library.add_member("M001", "Asha Nair")
        self.library.add_member("L0001", "Existing ID")
        self.library.add_resource("physical_book", "B001", "A Python Book")
        self.assertEqual(self.library.issue("B001", "M001", date(2026, 1, 1)).loan_id, "L0002")

    def test_sample_report_matches_sample_data(self):
        root = Path(__file__).resolve().parents[1]
        actual = Library(root / "data/sample_library.json").reconcile(date(2026, 11, 27))
        expected = json.loads((root / "reports/sample_reconciliation.json").read_text(encoding="utf-8"))
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
