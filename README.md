# HLTV Top 20 Prediction

CS 441 Final Project

**Team Members:** Shaojie Lan, Xingsi Chen

## Project Overview

This project uses machine learning to predict the annual HLTV Top 20 Counter-Strike players based on their performance statistics.

We compare two models:
- **Logistic Regression:** Baseline model using player rating.
- **Random Forest:** Proposed model using multiple player statistics.

## Project Structure

```text
HLTV_prediction/
├── config.py           # Define shared data fields
├── collect_data.py     # Collect HLTV player statistics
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

The dataset contains annual player statistics collected from HLTV.

Each row represents one player in one year.

**Expected columns:**

```text
year,player,rating,kd_ratio,maps_played,rounds_played,mvps,evps,top20
```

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

**Baseline:** Logistic Regression using `rating`.

**Proposed Model:** Random Forest Classifier using multiple numerical player statistics.

Both models predict the probability of each player being selected for the annual Top 20.

## Evaluation

We use **Precision@20** as the main evaluation metric.

The 20 players with the highest predicted probabilities are compared with the official HLTV Top 20 list.

We also compare the Random Forest model against the Logistic Regression baseline.

## Usage

The training and evaluation pipeline will be run through `run.py`.

```bash
python run.py
```

*The exact command-line options will be documented after implementation.*
