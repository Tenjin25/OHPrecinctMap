"""Import Ohio's 2026 official precinct canvass without rebuilding historical slices.

Usage: python scripts/import_2026_official_precincts.py path/to/statewide-races-by-precinct.xlsx
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook

from build_district_aggregates import LINES_SPECS, finalize_result as finalize_district_result, load_crosswalk
from build_precinct_contests import finalize_result


ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
YEAR = 2026
SOURCE = "Ohio Secretary of State, November 3, 2026 General Official Canvass"
STATEWIDE_SHEETS = ("Statewide Offices", "Supreme Court", "U.S. Congress")
SHEETS = STATEWIDE_SHEETS + ("General Assembly",)
DIRECT = {"us_house": ("congressional", 2026), "state_house": ("state_house", 2024), "state_senate": ("state_senate", 2024)}


def save(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def update_manifest(directory: Path, scope: str, contest: str, rows: int, *, lines: int | None = None) -> None:
    path = directory / "manifest.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["files"] = [row for row in payload["files"] if not (row.get("scope", scope) == scope and row["contest_type"] == contest and row["year"] == YEAR)]
    entry = {"contest_type": contest, "year": YEAR, "file": f"{scope}_{contest}_{YEAR}.json" if lines else f"{contest}_{YEAR}.json", "rows": rows, "status": "official"}
    if lines:
        entry.update(scope=scope, lines_year=lines)
    payload["files"].append(entry)
    payload["files"].sort(key=lambda row: (row.get("scope", ""), row["contest_type"], row["year"]))
    save(path, payload)


def contest_for(title: str) -> tuple[str, str]:
    title = " ".join(title.split())
    district = re.search(r"District (\d+)", title)
    if title.startswith("Governor"):
        return "governor", ""
    if title == "Attorney General":
        return "attorney_general", ""
    if title == "Auditor of State":
        return "auditor", ""
    if title == "Secretary of State":
        return "secretary_of_state", ""
    if title == "Treasurer of State":
        return "treasurer", ""
    if title.startswith("Justice of the Supreme Court"):
        date = re.search(r"(\d{2}/\d{2}/\d{4})", title).group(1).replace("/", "_")
        return f"justice_of_the_supreme_court_term_commencing_{date}", ""
    if title.startswith("U.S. Senator"):
        return "us_senate", ""
    if title.startswith("Representative to Congress"):
        return "us_house", str(int(district.group(1)))
    if title.startswith("State Representative"):
        return "state_house", str(int(district.group(1)))
    if title.startswith("State Senator"):
        return "state_senate", str(int(district.group(1)))
    raise ValueError(f"Unknown contest: {title}")


def candidate_for(header: str, contest: str) -> tuple[str, str]:
    header = " ".join(header.split())
    party_match = re.search(r"\(([DRL])\)$", header)
    party = {"D": "DEM", "R": "REP", "L": "OTHER"}.get(party_match.group(1), "OTHER") if party_match else "OTHER"
    name = re.sub(r"\s*\((?:[DRL]|WI)\)\*?$", "", header).strip()
    if contest == "governor":
        name = name.split(" and ")[0]
    return " ".join(name.split()), party


def add(bucket: dict, votes: int, candidate: str, party: str) -> None:
    if party == "DEM":
        bucket["dem_votes"] += votes
        bucket["dem_candidate"] = bucket["dem_candidate"] or candidate
    elif party == "REP":
        bucket["rep_votes"] += votes
        bucket["rep_candidate"] = bucket["rep_candidate"] or candidate
    else:
        bucket["other_votes"] += votes
    bucket["total_votes"] += votes


def blank() -> dict:
    return {"dem_votes": 0, "rep_votes": 0, "other_votes": 0, "total_votes": 0, "dem_candidate": "", "rep_candidate": ""}


def read_source(path: Path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    precincts = defaultdict(lambda: defaultdict(blank))
    counties = defaultdict(lambda: defaultdict(blank))
    direct = defaultdict(lambda: defaultdict(blank))
    direct_by_precinct = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    source_totals = defaultdict(lambda: defaultdict(int))
    source_keys = set()
    source_rows = []
    for sheet_name in SHEETS:
        rows = workbook[sheet_name].iter_rows(values_only=True)
        groups = next(rows)
        headers = next(rows)
        totals = next(rows)
        next(rows)  # Percentages
        columns = []
        group = ""
        for index in range(8, len(headers)):
            if groups[index]:
                group = str(groups[index])
            if not headers[index] or not group:
                continue
            contest, district = contest_for(group)
            candidate, party = candidate_for(str(headers[index]), contest)
            columns.append((index, contest, district, candidate, party))
            if isinstance(totals[index], (int, float)):
                source_totals[contest][party] += int(totals[index])
        for values in rows:
            if not values[0] or not values[2]:
                continue
            county = str(values[0]).strip()
            key = f"{county.upper()} - {str(values[2]).strip().upper()}"
            source_keys.add(key)
            for index, contest, district, candidate, party in columns:
                value = values[index]
                if not isinstance(value, (int, float)) or value <= 0:
                    continue
                votes = int(value)
                if votes != value:
                    raise ValueError(f"Noninteger votes: {sheet_name} {key} {candidate}: {value}")
                office = {
                    "governor": "Governor/Lieutenant Governor",
                    "attorney_general": "Attorney General",
                    "auditor": "Auditor of State",
                    "secretary_of_state": "Secretary of State",
                    "treasurer": "Treasurer of State",
                    "us_senate": "U.S. Senate",
                    "us_house": "U.S. House",
                    "state_house": "State House",
                    "state_senate": "State Senate",
                }.get(contest, "Justice of the Supreme Court (Term Commencing " + contest.removeprefix("justice_of_the_supreme_court_term_commencing_").replace("_", "/") + ")")
                source_rows.append((county, str(values[1] or ""), str(values[2]), office, district, {"DEM": "D", "REP": "R"}.get(party, ""), candidate, votes))
                if district:
                    add(direct[contest][district], votes, candidate, party)
                    direct_by_precinct[contest][key][district] += votes
                else:
                    add(precincts[contest][key], votes, candidate, party)
                    add(counties[contest][county], votes, candidate, party)
    workbook.close()
    return precincts, counties, direct, direct_by_precinct, source_totals, source_keys, source_rows


def load_targets(path: Path):
    targets = load_crosswalk(path)
    return {key: [(district, weight) for district, weight in values] for key, values in targets.items()}


def inferred_targets(scope: str, key: str, direct_by_precinct, house_to_senate):
    own = {"congressional": "us_house", "state_house": "state_house", "state_senate": "state_senate"}[scope]
    votes = direct_by_precinct[own].get(key, {})
    if not votes and scope == "state_senate":
        house = direct_by_precinct["state_house"].get(key, {})
        if len(house) == 1:
            senate = house_to_senate.get(next(iter(house)))
            if senate:
                return [(senate, 1.0)]
    total = sum(votes.values())
    return [(district, count / total) for district, count in votes.items()] if total else []


def bridge_targets(old_targets, reference_targets):
    """Estimate an older district from county and current district overlap."""
    counts = defaultdict(lambda: defaultdict(float))
    for key, older in old_targets.items():
        newer = reference_targets.get(key, [])
        if not newer:
            continue
        county = key.split(" - ", 1)[0]
        for current, current_weight in newer:
            for previous, previous_weight in older:
                counts[(county, current)][previous] += current_weight * previous_weight
    return {
        pair: [(district, weight / sum(values.values())) for district, weight in values.items()]
        for pair, values in counts.items()
    }


def main(path: Path) -> None:
    precincts, counties, direct, by_precinct, source_totals, keys, source_rows = read_source(path)
    print(f"Read {len(keys)} 2026 precincts from {path.name}")
    for contest, results in precincts.items():
        sums = {party: sum(row[f"{party.lower()}_votes"] for row in results.values()) for party in ("DEM", "REP", "OTHER")}
        if any(sums[party] != source_totals[contest][party] for party in sums):
            raise ValueError(f"{contest}: precinct sums {sums} differ from workbook totals {dict(source_totals[contest])}")
    for contest, results in direct.items():
        sums = {party: sum(row[f"{party.lower()}_votes"] for row in results.values()) for party in ("DEM", "REP", "OTHER")}
        if any(sums[party] != source_totals[contest][party] for party in sums):
            raise ValueError(f"{contest}: district sums {sums} differ from workbook totals {dict(source_totals[contest])}")

    # A normalized source makes the import reproducible without committing the 23 MB workbook.
    normalized = DATA / "2026" / "20261103__oh__general__precinct.csv"
    normalized.parent.mkdir(parents=True, exist_ok=True)
    with normalized.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["county", "precinct", "precinct code", "office", "district", "party", "candidate", "votes"])
        writer.writerows(source_rows)
    county_source = DATA / "2026" / "20261103__oh__general__county.csv"
    county_candidate_votes = defaultdict(int)
    for county, _, _, office, district, party, candidate, votes in source_rows:
        if not district:
            county_candidate_votes[(county, office, district, party, candidate)] += votes
    with county_source.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["county", "office", "district", "party", "candidate", "votes"])
        for key, votes in sorted(county_candidate_votes.items()):
            writer.writerow([*key, votes])

    for contest, results in precincts.items():
        rows = [{"precinct": key, **finalize_result(row)} for key, row in sorted(results.items())]
        directory = DATA / "precinct_contests"
        save(directory / f"{contest}_{YEAR}.json", {"scope": "precinct", "contest_type": contest, "year": YEAR, "status": "official", "source": SOURCE, "rows": rows})
        update_manifest(directory, "precinct", contest, len(rows))

    for contest, results in counties.items():
        rows = [{"county": key, **finalize_result(row)} for key, row in sorted(results.items())]
        directory = DATA / "contests"
        save(directory / f"{contest}_{YEAR}.json", {"scope": "county", "contest_type": contest, "year": YEAR, "status": "official", "source": SOURCE, "rows": rows})
        update_manifest(directory, "county", contest, len(rows))

    for contest, results in direct.items():
        scope, lines = DIRECT[contest]
        directory = DATA / f"district_contests_{lines}_lines"
        rows = {key: finalize_result(row) for key, row in sorted(results.items(), key=lambda pair: int(pair[0]))}
        save(directory / f"{scope}_{contest}_{YEAR}.json", {"scope": scope, "contest_type": contest, "year": YEAR, "status": "official", "source": SOURCE, "general": {"results": rows}})
        update_manifest(directory, scope, contest, len(rows), lines=lines)

    reports = {}
    for lines in (2022, 2024, 2026):
        spec = LINES_SPECS[lines]
        for scope in spec["crosswalks"]:
            targets = load_targets(Path(spec["crosswalks"][scope]["default"]))
            if lines == 2022 and scope == "congressional":
                # The 2024 congressional crosswalk uses the same pre-2026 plan
                # and has newer precinct codes absent from the 2022 file.
                later = load_targets(Path(LINES_SPECS[2024]["crosswalks"][scope]["default"]))
                for key, values in later.items():
                    targets.setdefault(key, values)
            reference_lines = 2026 if scope == "congressional" else 2024
            reference_spec = LINES_SPECS[reference_lines]["crosswalks"][scope]
            reference_targets = load_targets(Path(reference_spec["default"]))
            bridge = bridge_targets(targets, reference_targets) if lines != reference_lines else {}
            house_to_senate = {}
            if scope == "state_senate":
                house_targets = load_targets(Path(LINES_SPECS[2024]["crosswalks"]["state_house"]["default"]))
                reference_senate = reference_targets
                counts = defaultdict(lambda: defaultdict(int))
                for key, values in house_targets.items():
                    if key in reference_senate and len(values) == len(reference_senate[key]) == 1:
                        counts[values[0][0]][reference_senate[key][0][0]] += 1
                house_to_senate = {house: max(senates, key=senates.get) for house, senates in counts.items()}
            unmatched = set()
            inferred = set()
            allocation = {}
            for key in keys:
                choices = targets.get(key)
                if not choices:
                    current = reference_targets.get(key) or inferred_targets(scope, key, by_precinct, house_to_senate)
                    if lines == reference_lines:
                        choices = current
                    else:
                        county = key.split(" - ", 1)[0]
                        older = defaultdict(float)
                        for district, weight in current:
                            for target, bridge_weight in bridge.get((county, district), []):
                                older[target] += weight * bridge_weight
                        choices = list(older.items())
                    if choices:
                        inferred.add(key)
                if choices:
                    total = sum(weight for _, weight in choices)
                    allocation[key] = [(district, weight / total) for district, weight in choices]
                else:
                    unmatched.add(key)
            for contest, precinct_results in precincts.items():
                buckets = defaultdict(blank)
                for key, row in precinct_results.items():
                    for district, weight in allocation.get(key, []):
                        bucket = buckets[district]
                        for party in ("dem", "rep", "other"):
                            bucket[f"{party}_votes"] += row[f"{party}_votes"] * weight
                        bucket["total_votes"] += row["total_votes"] * weight
                        bucket["dem_candidate"] = row["dem_candidate"]
                        bucket["rep_candidate"] = row["rep_candidate"]
                rows = {}
                for district, row in sorted(buckets.items(), key=lambda pair: int(pair[0])):
                    result = finalize_district_result(row)
                    result["dem_candidate"] = row["dem_candidate"]
                    result["rep_candidate"] = row["rep_candidate"]
                    rows[district] = result
                directory = spec["dir"]
                save(directory / f"{scope}_{contest}_{YEAR}.json", {"scope": scope, "contest_type": contest, "year": YEAR, "status": "official", "source": SOURCE, "aggregation": "precinct crosswalk; inferred assignments where precinct codes changed", "unmatched_precincts": len(unmatched), "general": {"results": rows}})
                update_manifest(directory, scope, contest, len(rows), lines=lines)
            reports[f"{scope}_{lines}_lines"] = {"source_precincts": len(keys), "inferred_assignments": len(inferred), "unmatched_precincts": len(unmatched), "unmatched_examples": sorted(unmatched)[:20]}
    geometry = json.loads((DATA / "precincts" / "oh_precincts.geojson").read_text(encoding="utf-8"))
    geometry_keys = {feature["properties"]["precinct_norm"] for feature in geometry["features"]}
    unshown = keys - geometry_keys
    save(DATA / "2026" / "official_import_report.json", {
        "source": SOURCE,
        "source_workbook": path.name,
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "precincts": len(keys),
        "precinct_geometry_match": len(keys & geometry_keys),
        "precincts_without_geometry": len(unshown),
        "governor_votes_without_geometry": sum(precincts["governor"][key]["total_votes"] for key in unshown),
        "district_crosswalks": reports,
        "workbook_precinct_totals": source_totals,
    })
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
