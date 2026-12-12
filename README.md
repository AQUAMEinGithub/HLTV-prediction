# HLTV Top 20 Prediction

CS 441 Final Project

**Team Members:** Shaojie Lan, Xingsi Chen

## Project Overview

This project uses machine learning to predict the annual HLTV Top 20 Counter-Strike players based on their performance statistics.

We compare two models:
- **Logistic Regression:** Baseline model using kills per round.
- **Random Forest:** Proposed model using multiple player statistics.

## Project Structure

```text
HLTV_prediction/
├── config.py           # Define shared data fields
├── collect_data.py     # Aggregate public CS:GO and CS2 match archives
├── preprocess.py       # Clean and prepare datasets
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
year,player,rating,kd_ratio,maps_played,rounds_played,mvps,evps_observed,top20
```

The `rating` column contains total kills divided by total rounds. The `kd_ratio` column contains total kills divided by total deaths. Annual MVP counts come from the public awards ledger.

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

**Baseline:** Logistic Regression using kills per round from `rating`.

**Proposed Model:** Random Forest Classifier using multiple numerical player statistics.

Both models predict the probability of each player being selected for the annual Top 20.

## Evaluation

We use **Precision@20** as the main evaluation metric.

The 20 players with the highest predicted probabilities are compared with the official HLTV Top 20 list.

We also compare the Random Forest model against the Logistic Regression baseline.

## Usage

To reproduce the datasets, download the two archives linked in [data sources](data/raw/SOURCES.md) and run the following command.

```bash
python collect_data.py --csgo csgo_pro_games_data.csv --cs2 counter-strike-pro-matches.zip
```

The collector includes the verified 2023 replay stats in `data/raw/cs2_2023_gap_player_maps.csv`. Add `--train-only` to rebuild `train.csv` independently of the validation and test files.

The training and evaluation pipeline will be run through `run.py`.

```bash
python run.py
```

*The exact command-line options will be documented after implementation.*
