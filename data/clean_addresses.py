"""
Clean the Newton ISD permit export: split the combined "Full Address" field
into Street Address, Unit, Village/City, State, and Zip Code columns.

"Full Address" comes in one of two shapes:
  "<street>, <village>, <state> <zip>"
  "<street>, Unit <unit>, <village>, <state> <zip>"
"""
import csv

INPUT_PATH = "/root/.claude/uploads/d2770661-794e-547a-b4f7-5718f4e3a51c/0ac4112d-Newton_ISD-Monthly_Report_for_Website_detail_export.csv"
OUTPUT_PATH = "/tmp/claude-0/-home-user-NewtonHydrants/d2770661-794e-547a-b4f7-5718f4e3a51c/scratchpad/Newton_ISD_cleaned.csv"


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
    with open(INPUT_PATH, newline="", encoding="utf-8-sig") as f_in:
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

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f_out:
        writer = csv.DictWriter(f_out, fieldnames=new_fieldnames)
        writer.writeheader()
        writer.writerows(rows_out)

    print(f"Wrote {len(rows_out)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
