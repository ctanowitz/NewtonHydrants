"""
Normalize Record Type values in Newton_ISD_geocoded.csv.

Several building permit categories appear twice under slightly different
names - once with a trailing "Application" and once without, e.g.
"Building Permit - Windows/Doors Application" vs
"Building Permit - Windows/Doors". Strip the trailing " Application" from
the "<prefix> - <category> Application" form so both collapse into one
Record Type.

Generic types with no category (e.g. "Building Permit - Application",
"Building Permit Application") are left untouched, since there is nothing
for them to merge with.
"""
import csv
import os
import re

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
IN_PATH = os.path.join(DATA_DIR, "Newton_ISD_geocoded.csv")

CATEGORY_APPLICATION_RE = re.compile(r"^(.+ - .+) Application$")


def clean_record_type(record_type):
    m = CATEGORY_APPLICATION_RE.match(record_type)
    if m:
        return m.group(1)
    return record_type


def main():
    with open(IN_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    changed = {}
    for r in rows:
        before = r["Record Type"]
        after = clean_record_type(before)
        if after != before:
            changed[before] = changed.get(before, 0) + 1
            r["Record Type"] = after

    with open(IN_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Updated {sum(changed.values())} rows across {len(changed)} Record Type values:")
    for before, count in sorted(changed.items()):
        print(f"  {count:5d}  {before!r} -> {clean_record_type(before)!r}")


if __name__ == "__main__":
    main()
