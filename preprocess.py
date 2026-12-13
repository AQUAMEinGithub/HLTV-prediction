"""Build season splits from player, ranking, and award CSVs before joining HLTV ratings."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from config import DATA_DIR, LABEL, TEST_PATH, TOP_K, TRAIN_PATH, VAL_PATH


YEARS = range(2018, 2026)
MATCH_STAT_FIELDS = ["kpr", "kd_ratio", "maps_played", "rounds_played"]
STATS_FIELDS = ["player_id", "player", *MATCH_STAT_FIELDS]
BASE_NUMERIC_FIELDS = [*MATCH_STAT_FIELDS, "mvps"]
COUNT_FIELDS = {"maps_played", "rounds_played", "mvps"}
OUTPUT_COLUMNS = ["year", "player", *BASE_NUMERIC_FIELDS, LABEL]
EVP_OBSERVED = "evps_observed"


def read_year_table(path: Path, year: int, columns: list[str]) -> pd.DataFrame:
    table = pd.read_csv(path, dtype="string", keep_default_na=False, encoding="utf-8-sig")
    # Older player stats built by this pipeline used "rating" for KPR.
    if "kpr" in columns and "kpr" not in table and "rating" in table:
        table = table.rename(columns={"rating": "kpr"})
    required = {"year", *columns}
    if missing := required - set(table.columns):
        raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
    if not table["year"].str.strip().eq(str(year)).all():
        raise ValueError(f"{path}: every row must be for {year}")
    for field in columns:
        table[field] = table[field].str.strip()
        if table[field].eq("").any():
            raise ValueError(f"{path}: blank value in {field}")
    table["year"] = year
    return table


def add_mvp_counts(award_file: Path, stats: pd.DataFrame, year: int) -> None:
    if not award_file.exists():
        if "mvps" not in stats.columns:
            raise ValueError(f"{award_file}: provide this table or include mvps in player stats")
        return

    awards = read_year_table(award_file, year, ["event_id", "player_id", "award_type"])
    awards["award_type"] = awards["award_type"].str.upper()
    if not awards["award_type"].isin(["MVP", "EVP"]).all():
        raise ValueError(f"{award_file}: award_type must be MVP or EVP")

    mvps = awards.loc[awards["award_type"].eq("MVP")].drop_duplicates(["event_id", "player_id"])
    stats["mvps"] = stats["player_id"].map(mvps["player_id"].value_counts()).fillna(0)


def build_year(raw_dir: Path, year: int) -> pd.DataFrame:
    stats_path = raw_dir / f"player_stats_{year}.csv"
    stats = read_year_table(stats_path, year, STATS_FIELDS)
    if stats["player_id"].duplicated().any():
        raise ValueError(f"{stats_path}: player_id must be unique within a year")

    ranking_path = raw_dir / f"top20_{year}.csv"
    rankings = read_year_table(ranking_path, year, ["player_id"])
    if len(rankings) != TOP_K or rankings["player_id"].duplicated().any():
        raise ValueError(f"{ranking_path}: expected {TOP_K} distinct official selections")

    add_mvp_counts(raw_dir / f"awards_{year}.csv", stats, year)
    for feature in BASE_NUMERIC_FIELDS:
        if feature not in stats:
            raise ValueError(f"{stats_path}: missing feature {feature}")
        values = pd.to_numeric(stats[feature], errors="coerce")
        if not np.isfinite(values.to_numpy(dtype=float, na_value=np.nan)).all() or values.lt(0).any():
            raise ValueError(f"{stats_path}: {feature} must contain finite, nonnegative numbers")
        if feature in COUNT_FIELDS and values.mod(1).ne(0).any():
            raise ValueError(f"{stats_path}: {feature} must contain whole numbers")
        stats[feature] = values.astype(int if feature in COUNT_FIELDS else float)

    stats[LABEL] = stats["player_id"].isin(rankings["player_id"]).astype(int)
    if len(stats) < TOP_K or stats[LABEL].nunique() != 2:
        raise ValueError(f"{stats_path}: need at least {TOP_K} candidates and both label classes")

    print(f"{year}: {len(stats)} candidates, {stats[LABEL].sum()}/{TOP_K} official selections covered")
    unmatched = rankings.loc[~rankings["player_id"].isin(stats["player_id"]), "player_id"]
    if not unmatched.empty:
        print(f"  Check excluded or unmatched player IDs: {', '.join(unmatched)}")
    output_columns = OUTPUT_COLUMNS
    if EVP_OBSERVED in stats:
        values = pd.to_numeric(stats[EVP_OBSERVED].str.strip().replace("", pd.NA))
        observed = values.dropna()
        if observed.lt(1).any() or observed.mod(1).ne(0).any():
            raise ValueError(f"{stats_path}: {EVP_OBSERVED} must be blank or a positive whole number")
        stats[EVP_OBSERVED] = values.astype("Int64")
        output_columns = [*OUTPUT_COLUMNS[:-1], EVP_OBSERVED, LABEL]
    return stats[output_columns]


def write_splits(seasons: dict[int, pd.DataFrame], output_dir: Path, *, train_only: bool = False) -> None:
    splits = {
        TRAIN_PATH.name: pd.concat([seasons[year] for year in range(2018, 2024)], ignore_index=True),
    }
    if not train_only:
        splits[VAL_PATH.name] = seasons[2024]
        splits[TEST_PATH.name] = seasons[2025]
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir) as temporary_dir:
        staging_dir = Path(temporary_dir)
        for name, table in splits.items():
            table.to_csv(staging_dir / name, index=False)
        for name in splits:
            (staging_dir / name).replace(output_dir / name)
            print(f"Wrote {output_dir / name}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Use player_stats_YEAR.csv and top20_YEAR.csv for each year. Include mvps "
        "in player stats or supply awards_YEAR.csv with complete MVP records.",
    )
    parser.add_argument("--raw-dir", type=Path, default=DATA_DIR / "raw")
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()

    try:
        seasons = {year: build_year(args.raw_dir, year) for year in YEARS}
        write_splits(seasons, args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
