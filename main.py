#!/usr/bin/env python3
"""
Campus Cleanliness Reporter - terminal version.
Uses the same logic as the Streamlit app (see core.py).
"""
from __future__ import annotations

from pathlib import Path

import core
from core import CATEGORIES, PRIORITIES, STATUSES


def input_nonempty(prompt, max_len):
    while True:
        value = input(prompt).strip()
        if value and len(value) <= max_len:
            return value
        print(f"Please enter text between 1 and {max_len} characters.")


def choose(prompt, options):
    print("\n".join(f"  {i}. {item}" for i, item in enumerate(options, 1)))
    while True:
        raw = input(prompt).strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print(f"Enter a number from 1 to {len(options)}.")


def new_report(records):
    print("\n--- Add a Cleanliness Report ---")
    location = input_nonempty("Location (e.g., Block A, Canteen): ", core.MAX_LOCATION)
    category = choose("Choose issue category number: ", CATEGORIES)
    description = input_nonempty("Describe the issue: ", core.MAX_DESCRIPTION)
    priority = choose("Priority: ", PRIORITIES)
    report, err = core.add_report(records, location, category, description, priority)
    if err:
        print(err)
        return
    core.save_records(records)
    print(f"Report #{report['id']} saved successfully. Status: {report['status']}")


def print_table(records):
    if not records:
        print("No reports found.")
        return
    headers = ["ID", "Date", "Location", "Category", "Priority", "Status"]
    widths = [5, 12, 22, 20, 10, 14]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(line)
    print("|" + "|".join(f" {h:<{w}} " for h, w in zip(headers, widths)) + "|")
    print(line)
    for r in records:
        values = [str(r.get(k, "")) for k in ("id", "date", "location", "category", "priority", "status")]
        values = [v[:w] for v, w in zip(values, widths)]
        print("|" + "|".join(f" {v:<{w}} " for v, w in zip(values, widths)) + "|")
    print(line)
    print(f"{len(records)} record(s).")


def search_records(records):
    print("\n--- Search / Filter ---")
    keyword = input("Keyword (location, description, or leave blank): ").strip()
    print("Category filter:")
    category = choose("Choose a number (1 = All): ", ["All"] + CATEGORIES)
    print("Status filter:")
    status = choose("Choose a number (1 = All): ", ["All"] + STATUSES)
    print_table(core.filter_records(records, keyword, category, status))


def update_status(records):
    print_table(records)
    if not records:
        return
    raw = input("Report ID to update (blank to cancel): ").strip()
    if not raw:
        return
    if not raw.isdigit():
        print("ID must be a number.")
        return
    if not any(str(r.get("id")) == raw for r in records):
        print("Report ID not found.")
        return
    new_status = choose("New status: ", STATUSES)
    core.update_status(records, raw, new_status)
    core.save_records(records)
    print("Status updated.")


def analytics(records):
    print("\n--- Executive Summary ---")
    s = core.compute_stats(records)
    if s is None:
        print("No data available yet. Add reports or load demo data.")
        return
    print(f"Total reports: {s['total']}")
    print(f"Resolved: {s['resolved']}")
    print(f"Pending: {s['pending']}")
    print(f"In Progress: {s['in_progress']}")
    print(f"Resolution rate: {s['resolution_rate']:.1f}%")
    if s["avg_per_day"] is not None:
        print(f"Average reports per recorded day: {s['avg_per_day']:.2f}")
    else:
        print("Average reports per recorded day: N/A")
    crit = s["critical_pending"]
    if crit:
        print(f"\nWARNING: {len(crit)} high-priority issue(s) remain unresolved.")
        for r in crit[:5]:
            print(f"  #{r.get('id')} - {r.get('location')} ({r.get('status')})")
    print("\nReports by category:")
    for name, count in s["categories"]:
        print(f"  {name:<22} {count}")
    print("\nMost reported locations:")
    for name, count in s["locations"]:
        print(f"  {name:<22} {count}")
    print("\nPriority breakdown:")
    for name, count in s["priorities"]:
        print(f"  {name:<22} {count}")
    print("\nTrend by date:")
    for day, count in s["trend"]:
        print(f"  {day:<22} {count}")


def make_charts(records):
    if not records:
        print("No records to chart.")
        return
    try:
        core.make_charts(records)
    except RuntimeError as exc:
        print(exc)
        return
    print(f"Charts exported to: {core.CHART_DIR}")


def export_summary(records):
    if not records:
        print("No reports to export.")
        return
    core.export_summary(records)
    print(f"Exported: {core.REPORT_MD.name} and {core.REPORT_TXT.name}")


def import_csv(records):
    path = input("CSV filename/path (relative to project folder or full path): ").strip()
    if not path:
        return
    file_path = Path(path)
    if not file_path.is_absolute():
        file_path = core.ROOT / file_path
    if not file_path.exists():
        print("File not found.")
        return
    try:
        added, errors = core.import_csv_file(records, file_path)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Import failed: {exc}")
        return
    core.save_records(records)
    print(f"Imported {added} valid row(s).")
    if errors:
        print("Rejected rows:")
        for row, msg in errors:
            print(f" - Row {row}: {msg}")


def seed_demo(records):
    if records:
        answer = input("Existing records found. Add demo records anyway? (y/N): ").strip().lower()
        if answer != "y":
            return
    added = core.generate_demo(records, 40)
    core.save_records(records)
    print(f"Added {added} demo records.")


def main():
    print("=" * 60)
    print("       CAMPUS CLEANLINESS REPORTER")
    print("       StudentLife Hack | Environment & Sustainability")
    print("=" * 60)
    records, warnings = core.read_records()
    for w in warnings:
        print("Warning:", w)
    actions = {"1": new_report, "2": print_table, "3": search_records, "4": update_status,
               "5": analytics, "6": make_charts, "7": export_summary, "8": import_csv, "9": seed_demo}
    while True:
        print("\nMAIN MENU")
        print("1. Add a cleanliness report")
        print("2. View all reports")
        print("3. Search / filter reports")
        print("4. Update report status")
        print("5. Executive summary")
        print("6. Generate charts")
        print("7. Export summary / audit log")
        print("8. Import reports from CSV")
        print("9. Load 40 demo records")
        print("0. Exit")
        choice = input("Choose an option (0-9): ").strip()
        if choice in actions:
            actions[choice](records)
        elif choice == "0":
            core.save_records(records)
            print("Saved. Thanks for using Campus Cleanliness Reporter!")
            break
        else:
            print("Invalid option. Please choose 0-9.")


if __name__ == "__main__":
    main()
