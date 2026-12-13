"""Join official calendar-year HLTV ratings to copies of the project splits.

Install the parser with `python -m pip install lxml` if needed.

Offline mode reads authorized YYYY.html snapshots of the HLTV player table
with calendar-year dates, no minimum maps, all maps, and all event types.
Use Both game versions through 2023 and CS2 for 2024-2025.
Live mode requires HLTV's prior written permission for automated collection
and the intended use of the ratings. It uses ordinary HTTPS requests.
"""

import argparse
import csv
import re
import time
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

import lxml.html

from collect_data import EVP_PLAYER_KEYS, player_key
from config import DATA_DIR, TEST_PATH, TRAIN_PATH, VAL_PATH


SPLITS = {
    TRAIN_PATH.name: range(2018, 2024),
    VAL_PATH.name: range(2024, 2025),
    TEST_PATH.name: range(2025, 2026),
}
RATING_HEADER = re.compile(r"\bRating\s+([123]\.\d+)\b", re.IGNORECASE)
PLAYER_PATH = re.compile(r"^/stats/players/(\d+)(?:/|$)")
RATING_VALUE = re.compile(r"[0-9]+(?:\.[0-9]+)?")


def name_key(name: str) -> str:
    key = player_key(name)
    return EVP_PLAYER_KEYS.get(key, key)


def annual_url(year: int) -> str:
    params = {
        "startDate": f"{year}-01-01",
        "endDate": f"{year}-12-31",
        "minMapCount": "0",
    }
    if year >= 2024:
        params["csVersion"] = "CS2"
    return "https://www.hltv.org/stats/players?" + urlencode(params)


def request_year(year: int) -> bytes:
    url = annual_url(year)
    request = Request(url, headers={"User-Agent": "CS441-Annual-Ratings/1.0"})
    with urlopen(request, timeout=30) as response:
        expected, received = urlsplit(url), urlsplit(response.geturl())
        if (
            (received.scheme, received.netloc, received.path)
            != (expected.scheme, expected.netloc, expected.path)
            or parse_qs(received.query) != parse_qs(expected.query)
        ):
            raise ValueError(f"{year}: HLTV redirected away from the requested filters")
        return response.read()


def extract_year(content: bytes, year: int) -> tuple[str, dict[str, str], set[str]]:
    document = lxml.html.fromstring(content)
    tables = document.xpath(
        '//table[contains(concat(" ", normalize-space(@class), " "), " player-ratings-table ")]'
    )
    if len(tables) != 1:
        raise ValueError(f"{year}: expected one HLTV player ratings table")
    table = tables[0]
    headers = " ".join(text.strip() for text in table.xpath(".//th//text()"))
    versions = set(RATING_HEADER.findall(headers))
    if len(versions) != 1:
        raise ValueError(f"{year}: could not identify the rating version")
    version = versions.pop()
    expected_version = "2.0" if year <= 2023 else "3.0"
    if version != expected_version:
        raise ValueError(f"{year}: expected Rating {expected_version}, found Rating {version}")

    matches = defaultdict(set)
    for row in table.xpath(".//tbody/tr"):
        player_links = row.xpath(
            './td[contains(concat(" ", normalize-space(@class), " "), " playerCol ")]//a[@href]'
        )
        rating_cells = row.xpath(
            './td[contains(concat(" ", normalize-space(@class), " "), " ratingCol ")]'
        )
        if len(player_links) != 1 or len(rating_cells) != 1:
            continue
        link = player_links[0]
        player_id = PLAYER_PATH.match(urlsplit(link.get("href")).path)
        name = link.text_content().strip()
        rating = rating_cells[0].text_content().strip()
        if player_id and name and RATING_VALUE.fullmatch(rating):
            matches[name_key(name)].add((player_id.group(1), rating))
    if not matches:
        raise ValueError(f"{year}: no player ratings found in the table")
    ratings = {key: next(iter(values))[1] for key, values in matches.items() if len(values) == 1}
    ambiguous = {key for key, values in matches.items() if len(values) > 1}
    return version, ratings, ambiguous


def read_split(path: Path, years: range) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if not {"year", "player", "kpr"}.issubset(fields) or "rating" in fields:
            raise ValueError(f"{path}: expected year, player, and kpr, with no existing rating column")
        rows = list(reader)
    if {int(row["year"]) for row in rows} != set(years):
        raise ValueError(f"{path}: unexpected split years")
    keys = [(row["year"], name_key(row["player"])) for row in rows]
    if len(set(keys)) != len(rows):
        raise ValueError(f"{path}: duplicate player-year after name matching")
    fields.insert(fields.index("kpr") + 1, "rating")
    return fields, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--html-dir", type=Path, help="Directory of authorized YYYY.html snapshots")
    mode.add_argument(
        "--authorized-live",
        action="store_true",
        help="Enable direct requests only if HLTV has authorized them in writing",
    )
    parser.add_argument("--input-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=Path("data_with_rating"))
    args = parser.parse_args()

    try:
        destination = args.output_dir.resolve()
        if destination.exists():
            raise ValueError(f"{destination}: choose a new output directory")
        splits = {name: read_split(args.input_dir / name, years) for name, years in SPLITS.items()}
        scores = {}
        for year in range(2018, 2026):
            if args.authorized_live:
                if year > 2018:
                    time.sleep(2)
                content = request_year(year)
            else:
                content = (args.html_dir / f"{year}.html").read_bytes()
            scores[year] = extract_year(content, year)

        for name, (_, rows) in splits.items():
            for year in SPLITS[name]:
                version, ratings, ambiguous = scores[year]
                season = [row for row in rows if int(row["year"]) == year]
                for row in season:
                    row["rating"] = ratings.get(name_key(row["player"]), "")
                matched = sum(bool(row["rating"]) for row in season)
                uncertain = sum(name_key(row["player"]) in ambiguous for row in season)
                print(f"{year}: Rating {version}, {matched}/{len(season)} matched ({uncertain} ambiguous)")

        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=destination.parent) as temporary:
            stage = Path(temporary) / "splits"
            stage.mkdir()
            for name, (fields, rows) in splits.items():
                with (stage / name).open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
            stage.rename(destination)
        print(f"Wrote all three splits to {destination}")
    except (OSError, ValueError, lxml.etree.LxmlError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
