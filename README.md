# Library Borrowing and Fine Reconciliation

A small command-line project for adding members and resources, issuing and returning loans, and viewing overdue fines. It uses Python's standard library only.

## Demo screenshot

![Library demo output](library-demo.png)

## Run it

Use Python 3.10 or newer, open a terminal in this folder, then run:

    python3 main.py

The menu lets you add members and physical or digital resources, search records, issue and return items, list records, and print a daily report. The app saves data in data/library.json.

Run the complete sample workflow without changing your saved data:

    python3 main.py --demo

Run the automated tests:

    python3 -m unittest discover -s tests -v
## Screenshots

### Demo
![Demo](docs/screenshots/Demo.png)

### Add Members
![Add Members](docs/screenshots/Add-Member.png)

### Add Resource
![Add Resource](docs/screenshots/Add-Resource.png)


## Search Operation
![Search Operation](docs/screenshots/Search.png)

## Issue Operation
![Issue Operation](docs/screenshots/Issue.png)

## List Operation
![List Operation](docs/screenshots/List.png)

## Daily Report Operation
![Daily Report Operation](docs/screenshots/DailyReport.png)

## How it works

- Member stores a member ID, name and active status.
- Resource is an abstract base class. PhysicalBook and DigitalResource inherit from it and provide their own loan period and fine rate.
- Loan holds a member and resource, showing composition.
- Library validates operations, saves JSON and creates the reconciliation report.

The resource type supplies the loan period and fine rate, so the same issue, return and report functions work for both types.

## Example fine policy

These are example rules for the assignment, not an official library policy:

| Resource | Loan period | Fine per overdue day |
|---|---:|---:|
| Physical book | 14 days | INR 2 |
| Digital resource | 7 days | INR 1 |

The due date has no fine; charges begin the following day. The returned loan's fine stops on its return date. This version does not record fine payments, so calculated fines remain outstanding.

A reconciliation report lists loans open on the selected date, loans returned that day, overdue open loans, and the total outstanding fine. Example data and its generated report are in data/sample_library.json and reports/sample_reconciliation.json.

## Data and limits

If data/library.json does not exist, the app creates an empty valid file. Empty or malformed files produce an error and are left available for inspection. This prototype is for one writer at a time, has no payment feature or audit log, and JSON can be edited by anyone with file access. Updates write directly to the data file, so keep a backup.

See AI_VERIFICATION_LOG.md for the case brief's technical claims and sources.
