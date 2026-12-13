# HLTV Top 20 Prediction

CS 441 Final Project

**Team Members:** Shaojie Lan, Xingsi Chen

## Project Overview

This project uses machine learning to predict the annual HLTV Top 20 Counter-Strike players based on their performance statistics.

We compare two models:
- **Logistic Regression:** Baseline model using annual HLTV Rating.
- **Random Forest:** Proposed model using multiple player statistics.

## Project Structure

```text
HLTV_prediction/
├── config.py           # Define shared data fields
├── collect_data.py     # Aggregate public CS:GO and CS2 match archives
├── preprocess.py       # Prepare splits from match statistics and awards
├── collect_hltv_ratings.py # Join annual HLTV ratings to the splits
├── baseline.py         # Logistic Regression
├── random_forest.py    # Random Forest
├── evaluate.py         # Precision@20 evaluation
├── run.py              # Model training and evaluation
├── data/               # Datasets
├── results/            # Predictions and evaluation results
├── requirements.txt
└── README.md
```

## Setup

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Dataset

Each row represents one player in one calendar year. Candidates played at least 20 complete recorded maps that year. The match archives cover different sets of tournaments and have a coverage gap in 2023. See [data sources and coverage](data/raw/SOURCES.md).

**Expected columns:**

```text
year,player,kpr,rating,kd_ratio,maps_played,rounds_played,mvps,evps_observed,top20
```

`kpr` is kills per round, calculated as total kills divided by total rounds. Earlier exports used the name `rating` for this feature. `kd_ratio` is total kills divided by total deaths. Annual MVP counts come from the public awards ledger.

`rating` is the player’s calendar-year HLTV Rating. The 2018–2023 splits use Rating 2.0 and the 2024–2025 splits use Rating 3.0. A blank marks an unverified rating. See [HLTV Rating sources and coverage](data/raw/SOURCES.md#annual-hltv-rating).

The `evps_observed` column gives a lower bound on the player's annual EVP count. A blank means the available sources did not verify an EVP for that player-year. Event and recipient coverage vary by season, so the models exclude this field. See [EVP sources and coverage](data/raw/SOURCES.md#evp-awards).

The `top20` column is the binary label:
- `1`: Selected for the official HLTV Top 20.
- `0`: Not selected.

**Dataset split:**

| Dataset | Years |
|---|---|
| Training | 2018–2023 |
| Validation | 2024 |
| Testing | 2025 |

## Models

**Baseline:** Logistic regression using only `rating`.

**Proposed Model:** Random Forest Classifier using `rating`, `kpr`, `kd_ratio`, `maps_played`, `rounds_played`, and `mvps`.

For both models, the planned training pipeline fits a median imputer for `rating` on the training split and applies that same imputer to validation and test. The CSVs store blank ratings.

Both models predict the probability of each player being selected for the annual Top 20.

## Evaluation

We use **Precision@20** as the main evaluation metric.

The 20 players with the highest predicted probabilities are compared with the official HLTV Top 20 list.

We also compare the Random Forest model against the Logistic Regression baseline.

## Usage

To rebuild the match-based splits, download the two archives linked in [data sources](data/raw/SOURCES.md) and write the intermediate CSVs to a separate directory. The default collector and preprocessor output directory is `data/`, where this would replace the splits that include annual ratings.

```bash
python collect_data.py --csgo csgo_pro_games_data.csv --cs2 counter-strike-pro-matches.zip --output-dir data_base
```

The collector includes the verified 2023 replay stats from `data/raw/cs2_2023_gap_player_maps.csv`. Use all three base CSVs for the rating join.

Use authorized HLTV player-table snapshots named `2018.html` through `2025.html`, with the [documented filters](data/raw/SOURCES.md#annual-hltv-rating). Choose a new output directory.

```bash
python -m pip install lxml
python collect_hltv_ratings.py --html-dir path/to/hltv-html --input-dir data_base --output-dir data_rated_rebuilt
```

Apply the four [verified player-ID corrections](data/raw/SOURCES.md#annual-hltv-rating) to the rebuilt `rating` column. Verify the candidate rows, labels, and rating coverage before placing the rebuilt CSVs in `data/`.

The training and evaluation pipeline will be run through `run.py`.

```bash
python run.py
```

*The exact command-line options will be documented after implementation.*
