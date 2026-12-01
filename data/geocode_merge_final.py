"""
Combine the batch geocode results and the two retry passes into one
lookup keyed by (street, city, state, zip), then merge lat/lon onto every
row of the cleaned permit export.
"""
import csv
import os

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
CLEANED_PATH = os.path.join(DATA_DIR, "Newton_ISD_cleaned.csv")
BATCH_PATH = os.path.join(DATA_DIR, "geocode_results.csv")
RETRY1_PATH = os.path.join(DATA_DIR, "geocode_retry_results.csv")
RETRY2_PATH = os.path.join(DATA_DIR, "geocode_retry2_results.csv")
OUT_PATH = os.path.join(DATA_DIR, "Newton_ISD_geocoded.csv")


def key_of(street, city, state, zip_code):
    return (street, city, state, zip_code)


def main():
    lookup = {}

    with open(BATCH_PATH, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            k = key_of(r["street"], r["city"], r["state"], r["zip"])
            lookup[k] = {
                "lat": r["lat"],
                "lon": r["lon"],
                "match": r["match"],
                "source": "batch",
            }

    with open(RETRY1_PATH, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["retry_match"] == "Match":
                k = key_of(r["street"], r["city"], r["state"], r["zip"])
                lookup[k] = {
                    "lat": r["retry_lat"],
                    "lon": r["retry_lon"],
                    "match": "Match",
                    "source": "retry_simplified",
                }

    with open(RETRY2_PATH, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["retry2_match"] == "Match":
                k = key_of(r["street"], r["city"], r["state"], r["zip"])
                lookup[k] = {
                    "lat": r["retry2_lat"],
                    "lon": r["retry2_lon"],
                    "match": "Match",
                    "source": "retry_generic_city",
                }

    with open(CLEANED_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    out_fieldnames = fieldnames + ["Latitude", "Longitude", "Geocode Match", "Geocode Source"]
    matched = 0
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=out_fieldnames)
        writer.writeheader()
        for r in rows:
            k = key_of(r["Street Address"], r["Village/City"], r["State"], r["Zip Code"])
            info = lookup.get(k)
            new_row = dict(r)
            if info and info["match"] == "Match":
                new_row["Latitude"] = info["lat"]
                new_row["Longitude"] = info["lon"]
                new_row["Geocode Match"] = "Match"
                new_row["Geocode Source"] = info["source"]
                matched += 1
            else:
                new_row["Latitude"] = ""
                new_row["Longitude"] = ""
                new_row["Geocode Match"] = "No_Match"
                new_row["Geocode Source"] = ""
            writer.writerow(new_row)

    print(f"Wrote {len(rows)} rows to {OUT_PATH}")
    print(f"{matched}/{len(rows)} rows have coordinates ({matched/len(rows):.1%})")


if __name__ == "__main__":
    main()
