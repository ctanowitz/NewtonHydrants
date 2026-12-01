"""
Geocode the unique street addresses in the cleaned Newton ISD permit export
using the US Census Bureau's free batch geocoder, then merge the resulting
latitude/longitude back onto every permit record.

The Census batch endpoint takes a CSV with no header, columns:
  Unique ID, Street Address, City, State, ZIP
and accepts up to 10,000 rows per request.
"""
import csv
import io
import os
import urllib.request
import urllib.error

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
IN_PATH = os.path.join(DATA_DIR, "Newton_ISD_cleaned.csv")
OUT_PATH = os.path.join(DATA_DIR, "Newton_ISD_geocoded_batch.csv")
GEOCODE_UNIQUE_PATH = os.path.join(DATA_DIR, "geocode_results.csv")

CENSUS_BATCH_URL = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"
BENCHMARK = "Public_AR_Current"
BATCH_SIZE = 10000


def load_rows():
    with open(IN_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader), reader.fieldnames


def unique_addresses(rows):
    seen = {}
    for r in rows:
        key = (r["Street Address"], r["Village/City"], r["State"], r["Zip Code"])
        if key not in seen:
            seen[key] = len(seen) + 1  # 1-based unique id
    return seen


def build_batch_csv(id_by_key):
    buf = io.StringIO()
    writer = csv.writer(buf)
    for key, uid in id_by_key.items():
        street, city, state, zip_code = key
        writer.writerow([uid, street, city, state, zip_code])
    return buf.getvalue()


def post_batch(csv_text):
    boundary = "----NewtonGeocodeBoundary"
    fields = {"benchmark": BENCHMARK}

    body = io.BytesIO()
    for name, value in fields.items():
        body.write(f"--{boundary}\r\n".encode())
        body.write(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        body.write(f"{value}\r\n".encode())

    body.write(f"--{boundary}\r\n".encode())
    body.write(
        'Content-Disposition: form-data; name="addressFile"; filename="addresses.csv"\r\n'.encode()
    )
    body.write(b"Content-Type: text/csv\r\n\r\n")
    body.write(csv_text.encode())
    body.write(b"\r\n")
    body.write(f"--{boundary}--\r\n".encode())

    data = body.getvalue()
    req = urllib.request.Request(
        CENSUS_BATCH_URL,
        data=data,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(data)),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return resp.read().decode("utf-8")


def parse_census_response(text):
    """
    Census batch response columns (no header):
    ID, Input Address, Match (Match/No_Match/Tie), Match Type,
    Matched Address, Coordinates (lon,lat), TIGER Line ID, Side
    """
    results = {}
    reader = csv.reader(io.StringIO(text))
    for row in reader:
        if not row:
            continue
        uid = row[0]
        match = row[2] if len(row) > 2 else ""
        lon, lat = "", ""
        if len(row) > 5 and row[5]:
            lon, lat = row[5].split(",")
        results[uid] = {
            "match": match,
            "matched_address": row[4] if len(row) > 4 else "",
            "lon": lon,
            "lat": lat,
        }
    return results


def main():
    rows, fieldnames = load_rows()
    id_by_key = unique_addresses(rows)
    print(f"{len(rows)} rows, {len(id_by_key)} unique addresses to geocode")

    items = list(id_by_key.items())
    all_results = {}
    for start in range(0, len(items), BATCH_SIZE):
        chunk = dict(items[start:start + BATCH_SIZE])
        batch_csv = build_batch_csv(chunk)
        print(f"Submitting batch of {len(chunk)} addresses...")
        try:
            response_text = post_batch(batch_csv)
        except urllib.error.URLError as e:
            print("Batch request failed:", e)
            raise
        all_results.update(parse_census_response(response_text))

    matched = sum(1 for v in all_results.values() if v["match"] == "Match")
    print(f"Geocoded {matched}/{len(all_results)} unique addresses")

    # Save the raw unique-address geocode results for inspection.
    with open(GEOCODE_UNIQUE_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["uid", "street", "city", "state", "zip", "match", "matched_address", "lon", "lat"])
        key_by_id = {str(uid): key for key, uid in id_by_key.items()}
        for uid, res in all_results.items():
            street, city, state, zip_code = key_by_id[uid]
            writer.writerow([uid, street, city, state, zip_code, res["match"], res["matched_address"], res["lon"], res["lat"]])

    # Merge lon/lat back onto every original row.
    out_fieldnames = fieldnames + ["Latitude", "Longitude", "Geocode Match"]
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=out_fieldnames)
        writer.writeheader()
        for r in rows:
            key = (r["Street Address"], r["Village/City"], r["State"], r["Zip Code"])
            uid = str(id_by_key[key])
            res = all_results.get(uid, {"match": "", "lon": "", "lat": ""})
            new_row = dict(r)
            new_row["Latitude"] = res["lat"]
            new_row["Longitude"] = res["lon"]
            new_row["Geocode Match"] = res["match"]
            writer.writerow(new_row)

    print(f"Wrote {len(rows)} rows to {OUT_PATH}")


if __name__ == "__main__":
    main()
