"""Rebuild the season datasets from the two published match archives."""

import argparse
import csv
import io
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

import pandas as pd

from config import DATA_DIR
from preprocess import EVP_OBSERVED, STATS_FIELDS, YEARS, build_year, write_splits


MIN_MAPS = 20
CS2_FIRST_MAP = "2023-09-27"
CS2_SUPPLEMENT = "cs2_2023_gap_player_maps.csv"
EVP_AWARDS = "evp_awards_observed_2018_2025.csv"
EVP_PLAYER_KEYS = {"nahte": "ethan", "saadzin": "saadzin, br"}
SLOTS = tuple((team, slot) for team in (1, 2) for slot in range(1, 6))


def player_key(name: str) -> str:
    """Match casing and the aliases known to appear in these archives."""
    name = name.strip()
    if name == "niko":
        return "niko (denmark)"
    key = name.casefold()
    return "dev1ce" if key == "device" else key


def whole_number(value: str) -> int:
    # The CS2 CSV serializes some integer counts as, for example, "13.0".
    whole, separator, fraction = value.strip().partition(".")
    if not whole.isdecimal() or (separator and fraction.strip("0")):
        raise ValueError(f"invalid count {value!r}")
    return int(whole)


@contextmanager
def archive_csv(archive: ZipFile, filename: str):
    with archive.open(filename) as source:
        yield csv.DictReader(io.TextIOWrapper(source, encoding="utf-8-sig", newline=""))


def csgo_maps(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            date = row["datetime"][:10]
            year = int(date[:4])
            if year not in YEARS or date >= CS2_FIRST_MAP:
                continue
            teams = tuple(sorted((row["team1"], row["team2"])))
            map_id = (row["datetime"], row["event_name"], row["map_name_short"], teams)
            scores = (row["team1_rounds"], row["team2_rounds"])
            slots = [f"team{team}_p{slot}" for team, slot in SLOTS]
            players = [(row[f"{slot}_name"], row[f"{slot}_kills"], row[f"{slot}_deaths"]) for slot in slots]
            yield date, map_id, scores, players


def cs2_maps(path: Path):
    with ZipFile(path) as archive:
        with archive_csv(archive, "players.csv") as rows:
            names = {
                row["player_id"]: row["player_name"].split(" (", 1)[0].strip()
                for row in rows
            }
        # Preserve separate identities for players sharing the same handle.
        shared_names = Counter(player_key(name) for name in names.values() if name)
        with archive_csv(archive, "cs2_all_tiers_games.csv") as rows:
            for row in rows:
                date = row["datetime"][:10]
                year = int(date[:4])
                if year not in YEARS or date < CS2_FIRST_MAP or row["is_total"] != "False":
                    continue
                map_id = (row["match_id"], row["game_id"])
                scores = (row["score1_game"], row["score2_game"])
                players = []
                for team, position in SLOTS:
                    slot = f"team{team}_player{position}"
                    player_id = row[f"{slot}_id"]
                    name = names.get(player_id) or row[slot].split(" (", 1)[0].strip()
                    if not player_id or player_id == "0":
                        name = ""
                    elif name and shared_names[player_key(name)] > 1:
                        name = f"{name} [CS2 ID {player_id}]"
                    players.append((name, row[f"{slot}_kills"], row[f"{slot}_deaths"]))
                yield date, map_id, scores, players


def supplemental_maps(path: Path):
    groups = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            date = row["date"]
            if not "2023-07-14" <= date <= "2023-10-25":
                raise ValueError(f"{path}: date {date} is outside the 2023 coverage gap")
            map_id = (row["event"], row["match_id"], row["map"])
            scores = (row["score1"], row["score2"])
            groups[date, map_id, scores].append((row["player"], row["kills"], row["deaths"]))
    for (date, map_id, scores), players in groups.items():
        yield date, map_id, scores, players


def summarize_maps(records, regulation_target: int):
    """Aggregate complete maps, dropping duplicate or conflicting map entries."""
    maps = {}
    conflicts = set()
    rejected = Counter()
    for date, map_id, scores, players in records:
        year = int(date[:4])
        try:
            score = tuple(whole_number(value) for value in scores)
            valid_end = max(score) >= regulation_target or score == (regulation_target - 1,) * 2
            entries = {
                player_key(name): (name.strip(), whole_number(kills), whole_number(deaths))
                for name, kills, deaths in players
            }
            if not valid_end or "" in entries or len(entries) != 10:
                raise ValueError("incomplete map")
        except ValueError:
            rejected[year] += 1
            continue
        result = (date, sum(score), entries)
        if map_id in maps:
            if result != maps[map_id]:
                conflicts.add(map_id)
            continue
        maps[map_id] = result

    rows = []
    valid = Counter()
    first = {}
    last = {}
    for map_id, (date, rounds, entries) in maps.items():
        year = int(date[:4])
        if map_id in conflicts:
            rejected[year] += 1
            continue
        valid[year] += 1
        first[year] = min(first.get(year, date), date)
        last[year] = max(last.get(year, date), date)
        for player_id, (name, kills, deaths) in entries.items():
            if player_id == "niko (denmark)":
                name = "niko (Denmark)"
            rows.append((year, player_id, name, date, kills, deaths, rounds))

    print(f"Map source with regulation target {regulation_target}")
    for year in sorted(valid):
        print(f"  {year}: {valid[year]} complete maps from {first[year]} to {last[year]}, "
              f"{rejected[year]} incomplete or conflicting map rows skipped")
    return pd.DataFrame(rows, columns=["year", "player_id", "player", "date", "kills", "deaths", "rounds_played"])


def build_stats(csgo_path: Path, cs2_path: Path, supplement_path: Path | None = None) -> pd.DataFrame:
    sources = [
        summarize_maps(csgo_maps(csgo_path), regulation_target=16),
        summarize_maps(cs2_maps(cs2_path), regulation_target=13),
    ]
    if supplement_path is not None:
        extra_maps = summarize_maps(supplemental_maps(supplement_path), regulation_target=13)
        # The supplemental file was curated from dates with no valid base maps.
        dates = set(extra_maps["date"])
        if any(dates.intersection(source["date"]) for source in sources):
            raise ValueError("The match archives now overlap the supplemental dates; check for duplicate maps")
        sources.append(extra_maps)
    maps = pd.concat(sources, ignore_index=True)
    if set(maps["year"]) != set(YEARS):
        raise ValueError(f"Match archives are missing years: {sorted(set(YEARS) - set(maps['year']))}")
    stats = (
        maps.sort_values("date", kind="stable")
        .groupby(["year", "player_id"], as_index=False)
        .agg(
            player=("player", "last"),
            kills=("kills", "sum"),
            deaths=("deaths", "sum"),
            rounds_played=("rounds_played", "sum"),
            maps_played=("player", "size"),
        )
    )
    candidates = stats.loc[stats["maps_played"].ge(MIN_MAPS)].copy()
    if candidates["deaths"].eq(0).any():
        raise ValueError("A candidate is missing a valid death total")
    candidates["rating"] = candidates["kills"] / candidates["rounds_played"]
    candidates["kd_ratio"] = candidates["kills"] / candidates["deaths"]
    return candidates


def write_inputs(stats: pd.DataFrame, reference_dir: Path, staging_dir: Path) -> None:
    rankings = pd.read_csv(reference_dir / "liquipedia_top20_2018_2025.csv", keep_default_na=False)
    rankings["player_id"] = rankings["player"].map(player_key)
    mvp_events = pd.read_csv(reference_dir / "liquipedia_mvp_2018_2025.csv", keep_default_na=False)
    mvp_events["player_id"] = mvp_events["player"].map(player_key)
    mvp_counts = mvp_events.groupby(["year", "player_id"]).size().rename("mvps")
    stats = stats.join(mvp_counts, on=["year", "player_id"])
    stats["mvps"] = stats["mvps"].fillna(0).astype(int)

    stats_fields = ["year", *STATS_FIELDS, "mvps"]
    evp_path = reference_dir / EVP_AWARDS
    if evp_path.exists():
        evp_awards = pd.read_csv(evp_path, keep_default_na=False)
        evp_awards["player_id"] = evp_awards["player"].map(player_key).replace(EVP_PLAYER_KEYS)
        evp_awards = evp_awards.drop_duplicates(["year", "event_end_date", "event", "player_id"])
        evp_counts = evp_awards.groupby(["year", "player_id"]).size().astype("Int64").rename(EVP_OBSERVED)
        stats = stats.join(evp_counts, on=["year", "player_id"])
        stats_fields.append(EVP_OBSERVED)

    for year in YEARS:
        annual_stats = stats.loc[stats["year"].eq(year), stats_fields]
        annual_stats.to_csv(staging_dir / f"player_stats_{year}.csv", index=False)
        annual_rankings = rankings.loc[rankings["year"].eq(year), ["year", "player_id"]]
        annual_rankings.to_csv(staging_dir / f"top20_{year}.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csgo", required=True, type=Path, help="tedtay's csgo_pro_games_data.csv")
    parser.add_argument("--cs2", required=True, type=Path, help="ektarr's original Kaggle ZIP archive")
    parser.add_argument("--reference-dir", type=Path, default=DATA_DIR / "raw")
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--train-only", action="store_true", help="Write only train.csv")
    args = parser.parse_args()

    try:
        supplement = args.reference_dir / CS2_SUPPLEMENT
        stats = build_stats(args.csgo, args.cs2, supplement if supplement.exists() else None)
        with TemporaryDirectory() as temporary_dir:
            staging_dir = Path(temporary_dir)
            write_inputs(stats, args.reference_dir, staging_dir)
            seasons = {year: build_year(staging_dir, year) for year in YEARS}
            write_splits(seasons, args.output_dir, train_only=args.train_only)
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
