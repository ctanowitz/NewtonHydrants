"""
Retry Census geocoding for addresses that failed in the first batch pass,
using the one-line geocoder endpoint and simplifying hyphenated house-number
ranges (e.g. "47-61 LANGLEY RD" -> "47 LANGLEY RD") and "0 X ST" placeholders.
"""
import csv
import json
import os
import re
import time
import urllib.parse
import urllib.request

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
ONELINE_URL = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
RESULTS_PATH = os.path.join(DATA_DIR, "geocode_results.csv")
RETRY_OUT_PATH = os.path.join(DATA_DIR, "geocode_retry_results.csv")


def simplify_street(street):
    m = re.match(r"^(\d+)-\d+\s+(.*)$", street)
    if m:
        return f"{m.group(1)} {m.group(2)}"
    if re.match(r"^0\s+", street):
        return None  # placeholder house number, not a real address
    return street  # nothing to simplify, but still worth retrying via one-line


def geocode_oneline(address_line):
    params = {
        "address": address_line,
        "benchmark": "Public_AR_Current",
        "format": "json",
    }
    url = f"{ONELINE_URL}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    matches = data.get("result", {}).get("addressMatches", [])
    if not matches:
        return None
    m = matches[0]
    lon, lat = m["coordinates"]["x"], m["coordinates"]["y"]
    return m["matchedAddress"], lon, lat


def main():
    with open(RESULTS_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    unmatched = [r for r in rows if r["match"] != "Match"]
    print(f"{len(unmatched)} unmatched addresses to retry")

    retried = []
    for r in unmatched:
        simplified = simplify_street(r["street"])
        if simplified is None:
            retried.append({**r, "retry_street": "", "retry_match": "Skipped", "retry_matched_address": "", "retry_lon": "", "retry_lat": ""})
            continue
        address_line = f"{simplified}, {r['city']}, {r['state']} {r['zip']}"
        try:
            result = geocode_oneline(address_line)
        except Exception as e:
            result = None
            print("error geocoding", address_line, e)
        if result:
            matched_address, lon, lat = result
            retried.append({**r, "retry_street": simplified, "retry_match": "Match", "retry_matched_address": matched_address, "retry_lon": lon, "retry_lat": lat})
        else:
            retried.append({**r, "retry_street": simplified, "retry_match": "No_Match", "retry_matched_address": "", "retry_lon": "", "retry_lat": ""})
        time.sleep(0.2)

    fixed = sum(1 for r in retried if r["retry_match"] == "Match")
    print(f"Fixed {fixed}/{len(unmatched)} via retry")

    with open(RETRY_OUT_PATH, "w", newline="", encoding="utf-8") as f:
        fieldnames = list(retried[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(retried)

    print(f"Wrote retry results to {RETRY_OUT_PATH}")


if __name__ == "__main__":
    main()
