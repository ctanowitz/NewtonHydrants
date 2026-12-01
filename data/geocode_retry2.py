"""
Second retry pass for addresses still unmatched after geocode_retry.py.
Tries substituting the generic city name "NEWTON" for the village name,
since the zip code should disambiguate and Census TIGER may not recognize
every village name.
"""
import csv
import json
import os
import time
import urllib.parse
import urllib.request

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
ONELINE_URL = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
RETRY1_PATH = os.path.join(DATA_DIR, "geocode_retry_results.csv")
RETRY2_OUT_PATH = os.path.join(DATA_DIR, "geocode_retry2_results.csv")


def geocode_oneline(address_line):
    params = {"address": address_line, "benchmark": "Public_AR_Current", "format": "json"}
    url = f"{ONELINE_URL}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    matches = data.get("result", {}).get("addressMatches", [])
    if not matches:
        return None
    m = matches[0]
    return m["matchedAddress"], m["coordinates"]["x"], m["coordinates"]["y"]


def main():
    with open(RETRY1_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    still_unmatched = [r for r in rows if r["retry_match"] != "Match"]
    print(f"{len(still_unmatched)} addresses to retry with generic city")

    results = []
    for r in still_unmatched:
        street = r["street"]
        if street.startswith("0 "):
            results.append({**r, "retry2_match": "Skipped_placeholder", "retry2_matched_address": "", "retry2_lon": "", "retry2_lat": ""})
            continue
        address_line = f"{street}, NEWTON, {r['state']} {r['zip']}"
        try:
            result = geocode_oneline(address_line)
        except Exception as e:
            result = None
            print("error", address_line, e)
        if result:
            matched_address, lon, lat = result
            results.append({**r, "retry2_match": "Match", "retry2_matched_address": matched_address, "retry2_lon": lon, "retry2_lat": lat})
        else:
            results.append({**r, "retry2_match": "No_Match", "retry2_matched_address": "", "retry2_lon": "", "retry2_lat": ""})
        time.sleep(0.2)

    fixed = sum(1 for r in results if r["retry2_match"] == "Match")
    print(f"Fixed {fixed}/{len(still_unmatched)} via generic-city retry")

    with open(RETRY2_OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    print(f"Wrote {RETRY2_OUT_PATH}")


if __name__ == "__main__":
    main()
