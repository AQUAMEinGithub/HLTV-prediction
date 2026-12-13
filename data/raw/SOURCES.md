# Data Sources

Sources were documented on December 11, 2026. The following CSVs were compiled from the Liquipedia Counter-Strike Wiki and are available under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Credit goes to Liquipedia and its contributors. The rankings and event tables were converted to CSV, with player handles preserved as listed in the source. [Liquipedia licensing and attribution](https://liquipedia.net/api-terms-of-use)

| File | Fields and coverage | Source |
| --- | --- | --- |
| `liquipedia_top20_2018_2025.csv` | `year,rank,player`. Ranks 1–20 for each year, for a total of 160 positive labels. | [HLTV Top 20 Players of the Year](https://liquipedia.net/counterstrike/HLTV/Top_20_Players) |
| `liquipedia_mvp_2018_2025.csv` | `year,event_end_date,event,player`. The 179 event MVP awards listed in the source. The `year` is based on the event end date. | [HLTV MVP Awards](https://liquipedia.net/counterstrike/HLTV/MVP_Awards) |

## EVP Awards

`evp_awards_observed_2018_2025.csv` contains 677 event-level award records. The `source` column gives the source for each row. The main source is the Liquipedia HLTV EVP list. Additional records come from CS2Sell event pages that identify their Liquipedia data as [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) and from Wikipedia articles available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [Liquipedia HLTV EVPs](https://liquipedia.net/counterstrike/HLTV/EVPs) · [Liquipedia content license](https://liquipedia.net/api-terms-of-use) · [Wikimedia licensing terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content)

We converted the records to CSV, standardized event names and end dates against the project’s MVP event table, and removed duplicate player-event awards. Credit goes to Liquipedia and its contributors for the Liquipedia records and to the contributors of the respective Wikipedia articles for the Wikipedia records. The compiled award table is available under CC BY-SA 4.0.

In all three splits, `evps_observed` gives a lower bound on the player’s annual EVP count. A blank means no award record could be matched to that player-year. Gaps in event and recipient coverage make the field unsuitable for direct comparisons across years as a training feature.

During matching, `nahtE` was mapped to `Ethan` and `saadzin` to `saadzin, BR` as listed in the map-level archive. [Ethan’s alternate handles](https://liquipedia.net/counterstrike/Ethan)

| Year | Events with at least one verified EVP | Events in the MVP table | Verified EVP awards |
| --- | ---: | ---: | ---: |
| 2018 | 23 | 33 | 156 |
| 2019 | 27 | 30 | 179 |
| 2020 | 1 | 25 | 6 |
| 2021 | 13 | 20 | 69 |
| 2022 | 10 | 13 | 63 |
| 2023 | 5 | 18 | 8 |
| 2024 | 16 | 16 | 89 |
| 2025 | 24 | 24 | 107 |

An event counts as covered once at least one award is verified. The annual recipient lists may still be incomplete. ICE Challenge is the only event with verified EVP records in 2020. The 2023 entries come from individual player records. Award coverage is measured from the award sources independently of map coverage.

## Match Statistics Sources

- **CS:GO** uses Ted Tay’s map-level archive, `csgo_pro_games_data.csv`. The author invites analysis and modeling in the README and lists the project under the MIT license. The records originally came from HLTV. The README lists the maintainer’s license and provides no separate authorization from HLTV. [Archive and README](https://github.com/tedtay/CS-GO-Pro-Matches-Comprehensive-Dataset) · [MIT license](https://github.com/tedtay/CS-GO-Pro-Matches-Comprehensive-Dataset/blob/main/LICENSE.txt)
- **CS2** uses map scores, lineups, kills, and deaths from the `CS2 Professional Esports Matches` archive, published by ektarr (Maxim) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). For the 2025 test set, we aggregated map-level records into player-year statistics and matched them to the separately published annual Top 20 rankings. The prediction target is annual Top 20 selection. [Archive and license](https://www.kaggle.com/datasets/ektarr/counter-strike-pro-matches)

Statistics in the output CSVs adapted from ektarr’s archive are available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

### Supplemental Maps for 2023

`cs2_2023_gap_player_maps.csv` contains 50 player-map records across five maps from IEM Sydney 2023. The replays came from skkwowee’s Chimera CS2 dataset, whose dataset card lists the MIT license. We used `demoparser2` to extract the final kill and death counts for all ten players on each map and checked the round totals against published results. Match dates follow the published schedule. [Replays and license](https://huggingface.co/datasets/skkwowee/chimera-cs2/tree/main/demos) · [Schedule](https://www.oneesports.gg/counter-strike-2/iem-sydney-results-scores-cs2/) · [Map scores](https://skunk.club/events/iem_sydney_2023)

| Date | Series | Map | Rounds |
| --- | --- | --- | ---: |
| 2023-10-16 | NAVI vs MOUZ (2367244) | Mirage | 29 |
| 2023-10-16 | NAVI vs MOUZ (2367244) | Inferno | 17 |
| 2023-10-16 | NAVI vs MOUZ (2367244) | Ancient | 19 |
| 2023-10-18 | G2 vs ENCE (2367258) | Ancient | 22 |
| 2023-10-18 | G2 vs ENCE (2367258) | Vertigo | 21 |

Separate Kaggle research archives had missing round or kill records for IEM Sydney and the October 25 Roobet Cup matches. Their parsed statistics were excluded from the training set. [IEM Sydney archive](https://www.kaggle.com/datasets/zhangx1ang/cs2-s-tier-demos-member-a) · [Roobet Cup archive](https://www.kaggle.com/datasets/zhangx1ang/cs2-s-tier-demos-member-e)

SHA-256 checksums for the archives downloaded on December 11, 2026

| Input | SHA-256 |
| --- | --- |
| `csgo_pro_games_data.csv` | `963154fa2069c5b0a63de48f0d908373a155363d56d03ad4d62bcdd3c22f7057` |
| `counter-strike-pro-matches.zip` | `4a3a59424904b0d699f6675c0f8368a0f54d267bcf045f72e87e5182dc42ebea` |

## Annual HLTV Rating

The `rating` feature comes from the official HLTV player statistics table for each calendar year. The dates span January 1 through December 31, with all maps and event types included. The 2020 and 2023 snapshots use a 10-map minimum to obtain Rating 2.0. The other years use a zero-map minimum. The 2020 snapshot uses the CS:GO filter, and the 2024 and 2025 snapshots use the CS2 filter. [HLTV player statistics](https://www.hltv.org/stats/players)

We joined the ratings to the existing candidates using the year and normalized player handles. A blank marks a player-year without a verified match. The separately published annual Top 20 list supplies `top20`.

| Year | Rating version | Ratings matched | HLTV source |
| --- | --- | ---: | --- |
| 2018 | 2.0 | 1,496 / 1,589 | [2018 player statistics](https://www.hltv.org/stats/players?startDate=2018-01-01&endDate=2018-12-31&minMapCount=0) |
| 2019 | 2.0 | 1,346 / 1,427 | [2019 player statistics](https://www.hltv.org/stats/players?startDate=2019-01-01&endDate=2019-12-31&minMapCount=0) |
| 2020 | 2.0 | 1,166 / 1,193 | [2020 player statistics](https://www.hltv.org/stats/players?startDate=2020-01-01&endDate=2020-12-31&minMapCount=10&csVersion=CSGO) |
| 2021 | 2.0 | 1,417 / 1,463 | [2021 player statistics](https://www.hltv.org/stats/players?startDate=2021-01-01&endDate=2021-12-31&minMapCount=0) |
| 2022 | 2.0 | 1,398 / 1,450 | [2022 player statistics](https://www.hltv.org/stats/players?startDate=2022-01-01&endDate=2022-12-31&minMapCount=0) |
| 2023 | 2.0 | 1,047 / 1,071 | [2023 player statistics](https://www.hltv.org/stats/players?startDate=2023-01-01&endDate=2023-12-31&minMapCount=10) |
| 2024 | 3.0 | 369 / 396 | [2024 player statistics](https://www.hltv.org/stats/players?startDate=2024-01-01&endDate=2024-12-31&minMapCount=0&csVersion=CS2) |
| 2025 | 3.0 | 320 / 353 | [2025 player statistics](https://www.hltv.org/stats/players?startDate=2025-01-01&endDate=2025-12-31&minMapCount=0&csVersion=CS2) |

Four ambiguous handles were resolved manually by checking the full player name and HLTV player ID. The coverage counts above include these corrections.

| Year | Player | HLTV player ID | Rating | HLTV source |
| --- | --- | ---: | ---: | --- |
| 2018 | NiKo (Nikola Kovač) | 3741 | 1.22 | [2018 overview](https://www.hltv.org/stats/players/3741/niko?startDate=2018-01-01&endDate=2018-12-31) |
| 2018 | rain (Håvard Nygaard) | 8183 | 1.09 | [2018 overview](https://www.hltv.org/stats/players/8183/rain?startDate=2018-01-01&endDate=2018-12-31) |
| 2019 | KRIMZ (Freddy Johansson) | 7528 | 1.10 | [2019 overview](https://www.hltv.org/stats/players/7528/krimz?startDate=2019-01-01&endDate=2019-12-31) |
| 2025 | NiKo (Nikola Kovač) | 3741 | 1.15 | [2025 CS2 overview](https://www.hltv.org/stats/players/3741/niko?startDate=2025-01-01&endDate=2025-12-31&csVersion=CS2) |

## Fields and Candidate Eligibility

- A candidate must have played at least 20 valid maps during the year. A valid map has a score and kill and death counts for all 10 players. We deduplicated the map results and excluded series-level totals and incomplete records. The two teams’ map scores add up to the total rounds played, including overtime.
- `kpr` is total kills divided by total rounds, and `kd_ratio` is total kills divided by total deaths. Match dates determine the calendar year. `maps_played` and `rounds_played` count the maps and rounds retained from the archives.
- `mvps` counts the player’s event MVP awards by the calendar year in which each event ended. `BLAST Premier: Global Final 2020` ended in January 2021 and counts toward 2021. The cross-checked end date for `ICE Challenge 2020` is February 6, 2020. [Event schedule](https://escharts.com/tournaments/csgo/ice-london-2020/schedule)
- Player matching accounts for capitalization and handles such as `device` and `dev1ce`. `NiKo` and the Danish player `niko (Denmark)` are treated as separate players. The annual rankings determine each player’s `top20` label. All 20 ranked players are present for each year in the output CSVs.

## Coverage

| Year | Complete maps | Candidate players |
| --- | ---: | ---: |
| 2018 | 17,929 | 1,589 |
| 2019 | 15,204 | 1,427 |
| 2020 | 13,905 | 1,193 |
| 2021 | 16,231 | 1,463 |
| 2022 | 14,267 | 1,450 |
| 2023 | 9,549 | 1,071 |
| 2024 | 3,186 | 396 |
| 2025 | 3,233 | 353 |

The 2023 data combines CS:GO records through July 13, five supplemental maps played on October 16 and 18, and CS2 archive records from October 26 onward. The supplemental maps changed the annual statistics for 19 candidates. Complete, verifiable map statistics remain unavailable for other matches in the gap. The CS2 archive had 1,297 incomplete or conflicting map records excluded in 2024 and 469 excluded in 2025. Event coverage and round formats differ across the archives and the two versions of Counter-Strike. Account for those differences when comparing `maps_played` and `rounds_played` across years.
