#!/usr/bin/env python3
"""Semak data dalam source/ sebelum di-merge. Gagal = exit code 1."""
import csv
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
errors = []

states = {s["code"] for s in json.loads((SRC / "states.json").read_text(encoding="utf-8"))["states"]}
zones = json.loads((SRC / "zones.json").read_text(encoding="utf-8"))["zones"]
zone_codes = {z["code"] for z in zones}
for z in zones:
    if z["state"] not in states:
        errors.append(f"zones.json: {z['code']} negeri tidak sah {z['state']}")


def parse_date(value, where):
    try:
        return dt.date.fromisoformat(value.strip())
    except Exception:
        errors.append(f"{where}: tarikh tidak sah '{value}'")
        return None


for p in sorted(SRC.glob("holidays_*.csv")):
    year = int(p.stem.split("_")[1])
    seen = set()
    with p.open(encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            where = f"{p.name}:{i}"
            d = parse_date(row["date"], where)
            if d and d.year != year:
                errors.append(f"{where}: tarikh {d} bukan tahun {year}")
            if row["type"] not in ("federal", "state", "special"):
                errors.append(f"{where}: jenis '{row['type']}' mesti federal/state/special")
            codes = [c for c in (row.get("states") or "").split(";") if c]
            if row["type"] in ("state", "special") and not codes:
                errors.append(f"{where}: cuti negeri mesti ada senarai negeri")
            for c in codes + [c for c in (row.get("except") or "").split(";") if c]:
                if c not in states:
                    errors.append(f"{where}: kod negeri tidak sah '{c}'")
            if not row["name_ms"].strip() or not row["name_en"].strip():
                errors.append(f"{where}: nama BM/EN kosong")
            key = (row["date"], row["name_ms"])
            if key in seen:
                errors.append(f"{where}: pendua {key}")
            seen.add(key)
            if row.get("added"):
                parse_date(row["added"], where + " (added)")

for p in sorted(SRC.glob("school_*.csv")):
    with p.open(encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            where = f"{p.name}:{i}"
            a, b = parse_date(row["start"], where), parse_date(row["end"], where)
            if a and b and b < a:
                errors.append(f"{where}: tarikh tamat sebelum mula")
            if row["group"] not in ("A", "B"):
                errors.append(f"{where}: kumpulan mesti A atau B")

for p in sorted(SRC.glob("payday_*.csv")):
    with p.open(encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            where = f"{p.name}:{i}"
            d = parse_date(row["date"], where)
            if d and d.month != int(row["month"]):
                errors.append(f"{where}: bulan {row['month']} tidak sepadan dengan {d}")

json.loads((SRC / "observances.json").read_text(encoding="utf-8"))

if errors:
    print("\n".join(errors))
    print(f"\nGAGAL: {len(errors)} ralat")
    sys.exit(1)
print("OK: semua data sah")
