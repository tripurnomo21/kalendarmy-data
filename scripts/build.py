#!/usr/bin/env python3
"""Bina folder public/ daripada source/.

- source/holidays_YYYY.csv  -> public/holidays/YYYY.json
- source/school_YYYY.csv    -> public/school/YYYY.json
- source/payday_YYYY.csv    -> public/payday/YYYY.json
- source/states.json, zones.json, observances.json -> disalin
- public/manifest.json: versi setiap fail naik automatik bila kandungan berubah.

Cuti gantian TIDAK dikira di sini; aplikasi mengiranya sendiri ikut
Seksyen 3 Akta Hari Kelepasan 1951 dan hari rehat setiap negeri (states.json).

Guna: python3 scripts/build.py
"""
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
OUT = ROOT / "public"
SCHEMA = 1


def write_json(path: pathlib.Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def split_codes(value: str):
    value = (value or "").strip()
    return [v.strip() for v in value.split(";") if v.strip()] if value else []


def build_holidays(csv_path: pathlib.Path):
    year = int(re.search(r"(\d{4})", csv_path.stem).group(1))
    items = []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            item = {
                "date": row["date"].strip(),
                "name_ms": row["name_ms"].strip(),
                "name_en": row["name_en"].strip(),
                "type": row["type"].strip(),
            }
            states = split_codes(row.get("states", ""))
            if states:
                item["states"] = states
            excl = split_codes(row.get("except", ""))
            if excl:
                item["except"] = excl
            if (row.get("tentative") or "").strip() in ("1", "true", "yes"):
                item["tentative"] = True
            added = (row.get("added") or "").strip()
            if added:
                item["added"] = added
            items.append(item)
    items.sort(key=lambda h: (h["date"], h["name_ms"]))
    return year, {
        "year": year,
        "source": "Jadual Hari Kelepasan Am Persekutuan dan Negeri, Bahagian Kabinet JPM (https://www.kabinet.gov.my/hari-kelepasan-am/)",
        "holidays": items,
    }


def build_school(csv_path: pathlib.Path):
    year = int(re.search(r"(\d{4})", csv_path.stem).group(1))
    session = {}
    breaks = []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            entry = {
                "group": row["group"].strip(),
                "kind": row["kind"].strip(),
                "name_ms": row["name_ms"].strip(),
                "name_en": row["name_en"].strip(),
                "start": row["start"].strip(),
                "end": row["end"].strip(),
            }
            if entry["kind"] == "session":
                session[entry["group"]] = {"start": entry["start"], "end": entry["end"]}
            else:
                breaks.append(entry)
    breaks.sort(key=lambda b: (b["group"], b["start"]))
    return year, {
        "year": year,
        "source": "Kalendar Akademik, Kementerian Pendidikan Malaysia (https://www.moe.gov.my/kalendar-akademik)",
        "session": session,
        "breaks": breaks,
    }


def build_payday(csv_path: pathlib.Path):
    year = int(re.search(r"(\d{4})", csv_path.stem).group(1))
    civil, pension = [], []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            entry = {"month": int(row["month"]), "date": row["date"].strip()}
            (pension if row["kind"].strip() == "pension" else civil).append(entry)
    return year, {
        "year": year,
        "source": "Surat Pekeliling Akauntan Negara Malaysia, JANM (https://www.anm.gov.my)",
        "civil": sorted(civil, key=lambda e: e["month"]),
        "pension": sorted(pension, key=lambda e: e["month"]),
    }


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    old_manifest = {}
    manifest_path = OUT / "manifest.json"
    if manifest_path.exists():
        old_manifest = json.loads(manifest_path.read_text(encoding="utf-8")).get("files", {})

    OUT.mkdir(exist_ok=True)
    for name in ("states.json", "zones.json", "observances.json"):
        shutil.copyfile(SRC / name, OUT / name)

    for p in sorted(SRC.glob("holidays_*.csv")):
        year, data = build_holidays(p)
        write_json(OUT / "holidays" / f"{year}.json", data)
    for p in sorted(SRC.glob("school_*.csv")):
        year, data = build_school(p)
        write_json(OUT / "school" / f"{year}.json", data)
    for p in sorted(SRC.glob("payday_*.csv")):
        year, data = build_payday(p)
        write_json(OUT / "payday" / f"{year}.json", data)

    files = {}
    for path in sorted(OUT.rglob("*.json")):
        rel = path.relative_to(OUT).as_posix()
        if rel == "manifest.json" or rel.startswith("solat/"):
            continue
        digest = sha(path)
        prev = old_manifest.get(rel, {})
        version = prev.get("v", 0)
        if prev.get("sha256") != digest:
            version += 1
        files[rel] = {"v": version, "sha256": digest}

    # Waktu solat: satu versi per tahun (naik bila mana-mana zon berubah).
    for year_dir in sorted((OUT / "solat").glob("*")) if (OUT / "solat").exists() else []:
        if not year_dir.is_dir():
            continue
        h = hashlib.sha256()
        for z in sorted(year_dir.glob("*.json")):
            h.update(z.read_bytes())
        rel = f"solat/{year_dir.name}"
        prev = old_manifest.get(rel, {})
        version = prev.get("v", 0) + (0 if prev.get("sha256") == h.hexdigest() else 1)
        files[rel] = {"v": version, "sha256": h.hexdigest(), "zones": len(list(year_dir.glob("*.json")))}

    write_json(manifest_path, {
        "schema": SCHEMA,
        "updated": dt.date.today().isoformat(),
        "files": files,
    })
    print(f"OK: {len(files)} entri dalam manifest.json")


if __name__ == "__main__":
    main()
