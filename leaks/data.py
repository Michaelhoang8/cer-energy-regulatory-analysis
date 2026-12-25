"""Pull the leaks out of the regulator's incident file. Writes leaks/leaks.json.

Starts in 2015. Before that, 731 incident reports name an alarm only twice and a patrol once. From 2015 they are
named every year, so the older reports almost certainly had no proper place to say it. Counting them would make
alarms look far worse than they were.

python -m leaks.data
"""

import csv
import datetime
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST = 2015
FOUND = {
    "Employee / Contractor (Onsite)": "staff",
    "SCADA": "alarm",
    "Other Control System": "alarm",
    "Landowner": "outsider",
    "Public": "outsider",
    "3rd Party / Other Company": "outsider",
    "Scheduled Patrol": "patrol",
    "Inspection Site Visit": "patrol",
    "": "blank",
}
PLACE = {"Pipeline": "pipe", "Station/Facility": "station", "Processing Plant": "plant", "Storage": "storage"}


def when(text):
    """'2017/08/30 12:00:00 PM Eastern' as local time, or None. Both times on a record share a zone."""
    if not text.strip():
        return None
    stamp, zone = text.strip().rsplit(" ", 1)
    return datetime.datetime.strptime(stamp, "%Y/%m/%d %I:%M:%S %p"), zone


def source():
    with (ROOT / "data/source/incidents.csv").open(encoding="cp1252", newline="") as f:
        yield from csv.DictReader(f)


def main():
    rows = []
    for r in source():
        if "Release of Substance" not in r["Incident Types"] or int(r["Reported Date"][-4:]) < FIRST:
            continue
        start, seen = when(r["Occurrence Date and Time"]), when(r["Discovered Date and Time"])
        hours = None
        if start and seen and start[1] == seen[1]:
            hours = round((seen[0] - start[0]).total_seconds() / 3600, 2)
        try:
            volume = float(r["Approximate Volume Released (m3)"])
        except ValueError:
            volume = None
        rows.append(
            {
                "id": r["Incident Number"],
                "date": datetime.datetime.strptime(r["Reported Date"], "%m/%d/%Y").strftime("%Y-%m-%d"),
                "near": r["Nearest Populated Centre"].strip(),
                "prov": r["Province"],
                "by": r["Company"].strip(),
                "what": r["Substance"],
                "kind": {"Gas": "gas", "Liquid": "liquid"}.get(r["Release Type"], "other"),
                "m3": volume,
                "found": FOUND[r["How the incident was discovered"].strip()],
                "how": r["How the incident was discovered"].strip(),
                "at": PLACE.get(r["Equipment or component involved"].split(",")[0], "other"),
                "burst": r["Rupture"] == "Yes",
                "hours": hours,
                "cause": r["What happened category"],
                "why": r["Why it happened category"],
            }
        )
    rows.sort(key=lambda r: (r["date"], r["id"]))
    (ROOT / "leaks/leaks.json").write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
