# HLTV Top 20 Prediction

CS 441 Final Project

**Team Members:** Shaojie Lan, Xingsi Chen

## Project Overview

This project uses machine learning to predict the annual HLTV Top 20 Counter-Strike players based on their performance statistics.

We compare three models:
- **Logistic Regression:** Baseline model using annual HLTV Rating.
- **Random Forest:** Model using multiple player statistics.
- **Random Forest + EVP:** Model that also uses tournament EVP awards and annual EVP data coverage.

## Project Structure

```text
HLTV-prediction/
├── config.py                 # Define shared data fields
├── collect_data.py           # Aggregate public CS:GO and CS2 match archives
├── preprocess.py             # Prepare splits from match statistics and awards
├── collect_hltv_ratings.py   # Join annual HLTV ratings to the splits
├── baseline.py               # Logistic Regression
├── random_forest.py          # Random Forest
├── rating_features.py        # Prepare rating features
├── evaluate.py               # Precision@20 evaluation
├── run.py                    # Model training and evaluation
├── optimization.py           # Training window, parameter, and feature experiments
├── data/                     # Datasets
├── results/                  # Predictions and evaluation results
├── environment.yml
├── requirements.txt
└── README.md
```

## Setup

Create and activate the Conda environment:

```bash
conda env create -f environment.yml
conda activate hltv-prediction
```

Alternatively, install the required dependencies with pip:

```bash
pip install -r requirements.txt
```

## Dataset

Each row represents one player in one calendar year. Candidates played at least 20 complete recorded maps that year. Match data coverage differs across seasons, especially in 2023. See [data sources and coverage](data/raw/SOURCES.md).

**Expected columns:**

```text
year,player,kpr,rating,kd_ratio,maps_played,rounds_played,mvps,evps_observed,top20
```

`kpr` is kills per round, calculated as total kills divided by total rounds. Earlier exports used the name `rating` for this feature. `kd_ratio` is total kills divided by total deaths. Annual MVP counts come from the public awards ledger.

`rating` is the player's calendar-year HLTV Rating. The 2018–2023 splits use Rating 2.0 and the 2024–2025 splits use Rating 3.0. A blank marks an unverified rating. We use year-wise percentile ranks for this feature in the Random Forest models. See [HLTV Rating sources and coverage](data/raw/SOURCES.md#annual-hltv-rating).

The `evps_observed` column records verified annual EVP awards. A blank means no EVP was verified in the available sources, not necessarily that the player received none. The EVP model fills these blanks with zero and adds an annual coverage feature to represent differences in available award records. See [EVP sources and coverage](data/raw/SOURCES.md#evp-awards).

The `top20` column is the binary label:
- `1`: Selected for the official HLTV Top 20.
- `0`: Not selected.

**Dataset split:**

| Dataset | Years |
|---|---|
| Training | 2018–2023 |
| Validation | 2024 |
| Testing | 2025 |

The dataset starts in 2018. After comparing training windows, our selected models use 2020–2023 to evaluate on 2024 and 2020–2024 to evaluate on 2025.

## Models

**Baseline:** Logistic Regression using only `rating`.

**Random Forest:** Random Forest Classifier using `rating`, `kpr`, `kd_ratio`, `maps_played`, `rounds_played`, and `mvps`.

**Random Forest + EVP:** Uses the same six features, plus `evps_observed` and annual EVP coverage.

Missing ratings are filled using the median from the training data. Both Random Forest models use year-wise percentile ranks for `rating` to reduce differences between Rating 2.0 and Rating 3.0.

All three models predict the probability of each player being selected for the annual Top 20.

## Evaluation

We use **Precision@20** as the main evaluation metric.

The 20 players with the highest predicted probabilities are compared with the official HLTV Top 20 list. For example, if 15 predicted players appear on the official list, Precision@20 is 75%. This metric does not measure their exact ranking positions.

| Model | Validation (2024) | Test (2025) |
|---|---:|---:|
| Logistic Regression | 35% (7/20) | 40% (8/20) |
| Random Forest | 75% (15/20) | 55% (11/20) |
| Random Forest + EVP | 90% (18/20) | 75% (15/20) |

The model with EVP information performs best in both years, suggesting that award records provide useful information beyond match statistics.

## Usage

To run the models with the prepared datasets in `data/`:

```bash
python run.py --split val
python run.py --split test
```

Each command prints Precision@20 for the three models and saves predictions and evaluation metrics in `results/`. For example, validation produces `baseline_val_predictions.csv`, `random_forest_val_predictions.csv`, `random_forest_evp_val_predictions.csv`, and `val_metrics.csv`. Testing saves the same types of files with `test` in their names.

To repeat the training-window, hyperparameter, feature, and EVP experiments:

```bash
python optimization.py
```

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

## Limitations

- Match data coverage differs across years, especially in 2023. Some match statistics are missing, so the calculated player statistics may not fully represent their performance throughout the year.
- Historical EVP records are incomplete. We include an EVP coverage feature to help the model account for differences in data availability.
- HLTV Rating versions differ across years. We use year-wise percentile normalization to reduce differences in rating scales.
