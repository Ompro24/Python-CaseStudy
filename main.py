import argparse
import json
from abc import ABC, abstractmethod
from datetime import date, timedelta
from pathlib import Path


def clean_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} cannot be empty.")
    return value.strip()


def parse_date(value, label, default_today=False):
    if value is None and default_today:
        return date.today()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise ValueError(f"{label} must use YYYY-MM-DD format.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{label} must use YYYY-MM-DD format.") from error
    if parsed.isoformat() != value:
        raise ValueError(f"{label} must use YYYY-MM-DD format.")
    return parsed


class Member:
    def __init__(self, member_id, name, active=True):
        self.member_id = clean_text(member_id, "Member ID")
        self.name = clean_text(name, "Member name")
        self.active = active

    def __str__(self):
        status = "active" if self.active else "inactive"
        return f"{self.member_id} - {self.name} ({status})"

    def to_dict(self):
        return {"member_id": self.member_id, "name": self.name, "active": self.active}


class Resource(ABC):
    def __init__(self, resource_id, title):
        self.resource_id = clean_text(resource_id, "Resource ID")
        self.title = clean_text(title, "Resource title")

    @abstractmethod
    def loan_period_days(self):
        pass

    @abstractmethod
    def daily_fine_rupees(self):
        pass

    def due_date(self, issue_date):
        return issue_date + timedelta(days=self.loan_period_days())

    def calculate_fine(self, due_date, as_of_date):
        overdue_days = max(0, (as_of_date - due_date).days)
        return overdue_days * self.daily_fine_rupees()

    def __str__(self):
        return f"{self.resource_id} - {self.title} ({self.kind})"

    def to_dict(self):
        return {"resource_id": self.resource_id, "title": self.title, "kind": self.kind}


class PhysicalBook(Resource):
    kind = "physical_book"

    def loan_period_days(self):
        return 14

    def daily_fine_rupees(self):
        return 2


class DigitalResource(Resource):
    kind = "digital_resource"

    def loan_period_days(self):
        return 7

    def daily_fine_rupees(self):
        return 1


RESOURCE_TYPES = {
    "physical_book": PhysicalBook,
    "digital_resource": DigitalResource,
}


class Loan:
    def __init__(self, loan_id, member, resource, issue_date, due_date, return_date=None):
        self.loan_id = clean_text(loan_id, "Loan ID")
        self.member = member
        self.resource = resource
        self.issue_date = issue_date
        self.due_date = due_date
        self.return_date = return_date
        if self.due_date != resource.due_date(issue_date):
            raise ValueError("Loan due date does not match the resource loan period.")
        if return_date and return_date < issue_date:
            raise ValueError("Return date cannot be before issue date.")

    @property
    def is_open(self):
        return self.return_date is None

    def fine_as_of(self, as_of_date):
        charge_through = min(as_of_date, self.return_date) if self.return_date else as_of_date
        return self.resource.calculate_fine(self.due_date, charge_through)

    def __str__(self):
        status = "open" if self.is_open else f"returned {self.return_date.isoformat()}"
        return f"{self.loan_id}: {self.member.member_id} borrowed {self.resource.resource_id}, {status}"

    def to_dict(self):
        return {
            "loan_id": self.loan_id,
            "member_id": self.member.member_id,
            "resource_id": self.resource.resource_id,
            "issue_date": self.issue_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "return_date": self.return_date.isoformat() if self.return_date else None,
        }


class Library:
    def __init__(self, data_path="data/library.json"):
        self.path = Path(data_path)
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._write_data({"schema_version": 1, "members": [], "resources": [], "loans": []})
        self._read_data()

    def _read_data(self):
        try:
            text = self.path.read_text(encoding="utf-8")
            if not text.strip():
                raise ValueError("Data file is empty.")
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError(f"Data file contains malformed JSON: {error}") from error
        except OSError as error:
            raise ValueError(f"Cannot read data file: {error}") from error
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("Data file must be a JSON object with schema_version 1.")
        if any(not isinstance(data.get(key), list) for key in ("members", "resources", "loans")):
            raise ValueError("Data file members, resources and loans must be lists.")

        self.members, self.resources, self.loans = {}, {}, []
        used_ids = set()
        try:
            for row in data["members"]:
                member = Member(row["member_id"], row["name"], row.get("active", True))
                if member.member_id in used_ids:
                    raise ValueError(f"Duplicate ID '{member.member_id}' in data file.")
                used_ids.add(member.member_id)
                self.members[member.member_id] = member

            for row in data["resources"]:
                resource_class = RESOURCE_TYPES.get(row["kind"])
                if resource_class is None:
                    raise ValueError(f"Unknown resource type '{row['kind']}'.")
                resource = resource_class(row["resource_id"], row["title"])
                if resource.resource_id in used_ids:
                    raise ValueError(f"Duplicate ID '{resource.resource_id}' in data file.")
                used_ids.add(resource.resource_id)
                self.resources[resource.resource_id] = resource

            active_resources = set()
            for row in data["loans"]:
                loan_id = clean_text(row["loan_id"], "Loan ID")
                member = self.members[row["member_id"]]
                resource = self.resources[row["resource_id"]]
                issue_date = parse_date(row["issue_date"], "Stored issue date")
                due_date = parse_date(row["due_date"], "Stored due date")
                return_date = parse_date(row["return_date"], "Stored return date") if row.get("return_date") else None
                loan = Loan(loan_id, member, resource, issue_date, due_date, return_date)
                if loan_id in used_ids:
                    raise ValueError(f"Duplicate ID '{loan_id}' in data file.")
                if loan.is_open and resource.resource_id in active_resources:
                    raise ValueError(f"Resource '{resource.resource_id}' has multiple active loans.")
                used_ids.add(loan_id)
                if loan.is_open:
                    active_resources.add(resource.resource_id)
                self.loans.append(loan)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid record in data file: {error}") from error

    def _write_data(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as error:
            raise ValueError(f"Cannot save data file: {error}") from error

    def save(self):
        data = {
            "schema_version": 1,
            "members": [member.to_dict() for member in self.members.values()],
            "resources": [resource.to_dict() for resource in self.resources.values()],
            "loans": [loan.to_dict() for loan in self.loans],
        }
        self._write_data(data)

    def _check_id_available(self, identifier):
        all_ids = set(self.members) | set(self.resources) | {loan.loan_id for loan in self.loans}
        if identifier in all_ids:
            raise ValueError(f"ID '{identifier}' is already in use.")

    def add_member(self, member_id, name):
        member = Member(member_id, name)
        self._check_id_available(member.member_id)
        self.members[member.member_id] = member
        self.save()
        return member

    def add_resource(self, kind, resource_id, title):
        resource_class = RESOURCE_TYPES.get(kind)
        if resource_class is None:
            raise ValueError("Choose physical_book or digital_resource.")
        resource = resource_class(resource_id, title)
        self._check_id_available(resource.resource_id)
        self.resources[resource.resource_id] = resource
        self.save()
        return resource

    def search(self, identifier):
        identifier = clean_text(identifier, "Search ID")
        if identifier in self.members:
            return self.members[identifier]
        if identifier in self.resources:
            return self.resources[identifier]
        for loan in self.loans:
            if loan.loan_id == identifier:
                return loan
        raise ValueError(f"No record found for ID '{identifier}'.")

    def issue(self, resource_id, member_id, issue_date=None):
        resource_id = clean_text(resource_id, "Resource ID")
        member_id = clean_text(member_id, "Member ID")
        issued_on = parse_date(issue_date, "Issue date", default_today=True)
        if member_id not in self.members:
            raise ValueError(f"Unknown member ID '{member_id}'.")
        if resource_id not in self.resources:
            raise ValueError(f"Unknown resource ID '{resource_id}'.")
        member, resource = self.members[member_id], self.resources[resource_id]
        if not member.active:
            raise ValueError(f"Member '{member_id}' is inactive.")
        if any(loan.is_open and loan.resource.resource_id == resource_id for loan in self.loans):
            raise ValueError(f"Resource '{resource_id}' is already issued.")

        number = len(self.loans) + 1
        loan_id = f"L{number:04d}"
        existing_ids = set(self.members) | set(self.resources) | {loan.loan_id for loan in self.loans}
        while loan_id in existing_ids:
            number += 1
            loan_id = f"L{number:04d}"
        loan = Loan(loan_id, member, resource, issued_on, resource.due_date(issued_on))
        self.loans.append(loan)
        self.save()
        return loan

    def return_item(self, loan_id, return_date=None):
        loan_id = clean_text(loan_id, "Loan ID")
        returned_on = parse_date(return_date, "Return date", default_today=True)
        loan = next((item for item in self.loans if item.loan_id == loan_id), None)
        if loan is None:
            raise ValueError(f"Unknown loan ID '{loan_id}'.")
        if not loan.is_open:
            raise ValueError(f"Loan '{loan_id}' has already been returned.")
        if returned_on < loan.issue_date:
            raise ValueError("Return date cannot be before issue date.")
        loan.return_date = returned_on
        self.save()
        return loan

    def reconcile(self, as_of_date=None):
        as_of = parse_date(as_of_date, "Report date", default_today=True)
        issued = [loan for loan in self.loans if loan.issue_date <= as_of and (loan.is_open or loan.return_date > as_of)]
        returned = [loan for loan in self.loans if loan.return_date == as_of]
        overdue = [loan for loan in issued if loan.due_date < as_of]
        total = sum(loan.fine_as_of(as_of) for loan in self.loans if loan.issue_date <= as_of)

        def rows(loans):
            return [{
                "loan_id": loan.loan_id,
                "member_id": loan.member.member_id,
                "member_name": loan.member.name,
                "resource_id": loan.resource.resource_id,
                "resource_title": loan.resource.title,
                "resource_type": loan.resource.kind,
                "issue_date": loan.issue_date.isoformat(),
                "due_date": loan.due_date.isoformat(),
                "return_date": loan.return_date.isoformat() if loan.return_date else None,
                "fine_rupees": loan.fine_as_of(as_of),
            } for loan in loans]

        return {
            "as_of_date": as_of.isoformat(),
            "issued": rows(issued),
            "returned": rows(returned),
            "overdue": rows(overdue),
            "total_outstanding_fine_rupees": total,
        }


def ask_date(label):
    value = input(f"{label} YYYY-MM-DD (blank=today): ").strip()
    return value or None


def run_cli(library):
    while True:
        print("\nLibrary Borrowing and Fine Reconciliation")
        print("1 Add member   2 Add resource   3 Search   4 Issue")
        print("5 Return       6 List records   7 Daily report   0 Exit")
        choice = input("Choose: ").strip()
        try:
            if choice == "0":
                return
            if choice == "1":
                print(library.add_member(input("Member ID: "), input("Member name: ")))
            elif choice == "2":
                print("Types: physical_book, digital_resource")
                kind = input("Type: ").strip()
                resource_id = input("Resource ID: ")
                title = input("Title: ")
                print(library.add_resource(kind, resource_id, title))
            elif choice == "3":
                print(library.search(input("Member, resource or loan ID: ")))
            elif choice == "4":
                resource_id = input("Resource ID: ")
                member_id = input("Member ID: ")
                print(library.issue(resource_id, member_id, ask_date("Issue date")))
            elif choice == "5":
                loan_id = input("Loan ID: ")
                loan = library.return_item(loan_id, ask_date("Return date"))
                fine = loan.fine_as_of(loan.return_date)
                print(f"Returned {loan}; fine INR {fine}")
            elif choice == "6":
                for title, records in (
                    ("Members", library.members.values()),
                    ("Resources", library.resources.values()),
                    ("Loans", library.loans),
                ):
                    print(f"\n{title}:")
                    print("\n".join(f"  {record}" for record in records) or "  (none)")
            elif choice == "7":
                print(json.dumps(library.reconcile(ask_date("Report date")), indent=2, ensure_ascii=False))
            else:
                print("Choose a menu number from 0 to 7.")
        except (ValueError, OSError) as error:
            print(f"Error: {error}")


def demo():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(prefix="library-demo-") as folder:
        library = Library(Path(folder) / "library.json")
        library.add_member("M001", "Asha Nair")
        library.add_resource("physical_book", "B001", "The Pragmatic Programmer")
        loan = library.issue("B001", "M001", date(2026, 11, 1))
        library.return_item(loan.loan_id, date(2026, 11, 20))
        print(json.dumps(library.reconcile(date(2026, 11, 20)), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage library members, loans and overdue fines.")
    parser.add_argument("--data", default="data/library.json", help="JSON data file path")
    parser.add_argument("--demo", action="store_true", help="run a complete sample workflow")
    arguments = parser.parse_args()
    if arguments.demo:
        demo()
    else:
        try:
            run_cli(Library(arguments.data))
        except (ValueError, OSError) as error:
            print(f"Error: {error}")
