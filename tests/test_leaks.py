"""The leak page: its records match the regulator's file, and its sums match a separate count in SQL."""
import csv
import json
import shutil
import sqlite3
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from leaks import build, data  # noqa: E402

GROUPS = """CASE how WHEN 'Employee / Contractor (Onsite)' THEN 'staff' WHEN 'SCADA' THEN 'alarm' WHEN 'Other Control System' THEN 'alarm'
WHEN 'Scheduled Patrol' THEN 'patrol' WHEN 'Inspection Site Visit' THEN 'patrol' WHEN '' THEN 'blank' ELSE 'outsider' END"""
WHERE = {
    "all": "1",
    "pipe": "part LIKE 'Pipeline%' AND kind IN ('Gas', 'Liquid')",
    "big": "kind = 'Gas' AND CAST(m3 AS REAL) >= 10000",
    "burst": "burst = 'Yes' AND kind IN ('Gas', 'Liquid')",
    "site": "(part LIKE 'Station%' OR part LIKE 'Processing%' OR part LIKE 'Storage%')",
    "since": "CAST(substr(day, 7) AS INTEGER) >= 2020",
}


class Leaks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((ROOT / "leaks/leaks.json").read_text(encoding="utf-8"))
        cls.db = sqlite3.connect(":memory:")
        cls.db.execute("CREATE TABLE leak (id, day, how, part, kind, m3, burst)")
        with (ROOT / "data/source/incidents.csv").open(encoding="cp1252", newline="") as f:
            for r in csv.DictReader(f):
                if "Release of Substance" in r["Incident Types"] and r["Reported Date"][-4:] >= "2015":
                    cls.db.execute("INSERT INTO leak VALUES (?,?,?,?,?,?,?)", [r[k] for k in ("Incident Number", "Reported Date", "How the incident was discovered", "Equipment or component involved", "Release Type", "Approximate Volume Released (m3)", "Rupture")])

    def test_no_leak_is_missing(self):
        self.assertEqual({r["id"] for r in self.rows}, {x for (x,) in self.db.execute("SELECT id FROM leak")})
        self.assertEqual(len(self.rows), 388)

    def test_why_it_starts_in_2015(self):
        old, new = Counter(), Counter()
        for r in data.source():
            year = int(r["Reported Date"][-4:])
            (old if year < 2015 else new)[data.FOUND[r["How the incident was discovered"].strip()] if year < 2015 else (year, data.FOUND[r["How the incident was discovered"].strip()])] += 1
        self.assertEqual((sum(old.values()), old["alarm"], old["patrol"]), (731, 2, 1))
        self.assertTrue(all(new[y, "alarm"] for y in range(2015, 2027)))

    def test_times(self):
        self.assertIsNone(data.when(""))
        noon, zone = data.when("2017/08/30 12:00:00 PM Eastern")
        self.assertEqual((noon.hour, zone), (12, "Eastern"))
        self.assertEqual(data.when("2012/02/27 12:00:00 AM Mountain")[0].hour, 0)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_page_counts_match_sql(self):
        script = """import {readFileSync} from 'node:fs'; import {VIEWS, count, delays} from './leaks.js';
        const d = JSON.parse(readFileSync('leaks.json', 'utf8'));
        console.log(JSON.stringify({views: Object.fromEntries(Object.entries(VIEWS).map(([k, v]) => [k, count(d.filter(v.keep)).n])), delays: delays(d)}))"""
        out = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT / "leaks", capture_output=True, text=True, check=True).stdout)
        for name, where in WHERE.items():
            sql = dict(self.db.execute(f"SELECT {GROUPS} who, COUNT(*) FROM leak WHERE {where} GROUP BY who"))
            self.assertEqual({k: v for k, v in out["views"][name].items() if v}, sql, name)
        self.assertEqual(out["views"]["all"]["alarm"], 59)
        self.assertEqual(out["delays"], {"known": 294, "missing": 94, "before": 8, "same": 220, "hour": 25, "day": 32, "longer": 9})

    def test_page_is_current(self):
        self.assertEqual(build.page(), (ROOT / "leaks/index.html").read_text(encoding="utf-8"), "run python -m leaks.build")


class PowerBiEvidence(unittest.TestCase):
    def test_screenshots_belong_to_this_project(self):
        import hashlib

        native = json.loads((ROOT / "docs/screenshots/native_manifest.json").read_text(encoding="utf-8"))
        files = {f"docs/screenshots/{x['file']}": x["sha256"] for x in native["screenshots"]} | native["project_sha256"]
        for name, sha in files.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), sha, name)


if __name__ == "__main__":
    unittest.main()
