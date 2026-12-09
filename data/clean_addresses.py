"""
Clean the Newton ISD permit export: split the combined "Full Address" field
into Street Address, Unit, Village/City, State, and Zip Code columns.

"Full Address" comes in one of two shapes:
  "<street>, <village>, <state> <zip>"
  "<street>, Unit <unit>, <village>, <state> <zip>"
Usage:
    python3 clean_addresses.py <raw_export.csv> [output.csv]

If output.csv is omitted, writes Newton_ISD_cleaned.csv next to this script.
"""
import csv
import os
import sys

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUTPUT_PATH = os.path.join(DATA_DIR, "Newton_ISD_cleaned.csv")


def split_address(full_address):
    parts = [p.strip() for p in full_address.split(",")]

    state, _, zip_code = parts[-1].partition(" ")
    zip_code = zip_code.strip().zfill(5)
    city = parts[-2]

    if len(parts) == 4:
        street = parts[0]
        unit = parts[1][len("Unit "):].strip() if parts[1].lower().startswith("unit") else parts[1]
    else:
        street = parts[0]
        unit = ""

    return street, unit, city, state, zip_code


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 clean_addresses.py <raw_export.csv> [output.csv]")
        sys.exit(1)
    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUTPUT_PATH

    with open(input_path, newline="", encoding="utf-8-sig") as f_in:
        reader = csv.DictReader(f_in)
        fieldnames = reader.fieldnames
        addr_idx = fieldnames.index("Full Address")
        new_fieldnames = (
            fieldnames[:addr_idx]
            + ["Street Address", "Unit", "Village/City", "State", "Zip Code"]
            + fieldnames[addr_idx + 1:]
        )

        rows_out = []
        for row in reader:
            street, unit, city, state, zip_code = split_address(row["Full Address"])
            new_row = {k: v for k, v in row.items() if k != "Full Address"}
            new_row["Street Address"] = street
            new_row["Unit"] = unit
            new_row["Village/City"] = city
            new_row["State"] = state
            new_row["Zip Code"] = zip_code
            rows_out.append(new_row)

    with open(output_path, "w", newline="", encoding="utf-8") as f_out:
        writer = csv.DictWriter(f_out, fieldnames=new_fieldnames)
        writer.writeheader()
        writer.writerows(rows_out)

    print(f"Wrote {len(rows_out)} rows to {output_path}")


if __name__ == "__main__":
    main()
