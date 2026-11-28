# Viva Guide

Use this guide to understand the project. Explain the ideas in your own words rather than memorizing every sentence.

## Short explanation

“This is a small library program. It stores members, resources and loans in a JSON file. A member can borrow a physical book or a digital resource. Each type has its own loan period and fine rate. The program can issue and return items and print a report of current, returned and overdue loans.”

## Follow the program

1. The program creates a Library object and reads data/library.json.
2. The menu calls a Library method when the user adds, searches, issues or returns an item.
3. A Loan object connects a Member with a Resource.
4. After a change, Library saves the records to JSON.
5. The report checks the dates and adds up the fines.

## The classes

- Member represents the person borrowing an item.
- Resource is the shared parent class for the resource types.
- PhysicalBook and DigitalResource inherit from Resource and provide their own loan and fine rules.
- Loan contains a Member and a Resource. That connection is called composition.
- Library manages the objects and the main operations.

## Fine example

The project uses example rules: a physical book is borrowed for 14 days and costs INR 2 per overdue day; a digital resource is borrowed for 7 days and costs INR 1 per overdue day.

There is no fine on the due date. If a physical book is due January 15 and returned January 18, it is 3 days late:

    3 overdue days x INR 2 = INR 6

These rates are project choices, not official library policy.

## Practice questions

**What problem does your program solve?**
It replaces a paper list with a small program that tracks members, resources, loans and overdue fines.

**Where is inheritance?**
PhysicalBook and DigitalResource inherit common data and behavior from Resource.

**Where is composition?**
Loan contains the Member and Resource involved in one borrowing.

**Where is polymorphism?**
Both resource types answer the same questions, such as their loan period and fine rate. The answer changes based on the actual resource type.

**Why use a Resource parent class?**
The shared due-date and fine calculations are written once. Each child class only provides its own rules.

**How is the fine calculated?**
Count calendar days after the due date and multiply by the resource's daily fine. The due date itself is free.

**Why use JSON?**
JSON is a simple text format included with Python. It lets the program save records and load them again when it restarts.

**What happens if an ID is unknown or the JSON is malformed?**
The program raises a ValueError with a message. The menu shows the message instead of silently accepting the problem.

**What do abc.ABC and @abstractmethod do?**
They let Resource require its child classes to provide certain methods. Python will not let us create a Resource object while those methods are missing.

**Does typing.Protocol enforce interfaces at runtime by default?**
No. Protocol is mainly used by static type checkers. A runtime check needs @runtime_checkable and only checks that named attributes exist. This project does not use Protocol.

**Why is the fine calculation not recursive?**
The fine is a multiplication, so recursion would add work without helping. The case brief's claim that a law requires recursion was unsupported.

**What would you add for a real library?**
Fine payments, backups, an audit log and a database designed for multiple users.

## Demonstrate it

Run:

    python3 main.py --demo

The demo adds a member, adds a physical book, issues it, returns it late and prints the report. Point to the related methods in main.py as each step appears.
