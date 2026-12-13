"""Compare baseline and Random Forest models with annual EVP coverage."""

import argparse
import os

import pandas as pd

import baseline
import random_forest
from config import LABEL, RESULTS_DIR, TEST_PATH, TOP_K, TRAIN_PATH, VAL_PATH
from evaluate import make_predictions, precision_at_k
from optimization import EVP_COVERAGE


START_YEAR = 2020
RF_PARAMS = {"n_estimators": 200, "max_depth": 10, "min_samples_leaf": 5, "max_features": "sqrt"}


def evp_features(df):
    x = random_forest.get_features(df).copy()
    x["evps_observed"] = pd.to_numeric(df["evps_observed"], errors="coerce").fillna(0)
    x["evp_coverage"] = df["year"].map(EVP_COVERAGE)
    if x["evp_coverage"].isna().any():
        raise ValueError("Missing EVP coverage for one or more years")
    return x


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["val", "test"], default="val")
    args = parser.parse_args()
    os.environ["RATING_MODE"] = "percentile"

    train = pd.read_csv(TRAIN_PATH)
    train = train.loc[train["year"] >= START_YEAR].copy()
    if args.split == "val":
        evaluation = pd.read_csv(VAL_PATH)
    else:
        train = pd.concat([train, pd.read_csv(VAL_PATH)], ignore_index=True)
        evaluation = pd.read_csv(TEST_PATH)
    if train["year"].max() >= evaluation["year"].min():
        raise ValueError("Training years must precede the evaluation year")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rf_model = random_forest.train_model(train, **RF_PARAMS)
    evp_model = random_forest.create_model(**RF_PARAMS)
    evp_model.fit(evp_features(train), train[LABEL])
    base_model = baseline.train_model(train)

    models = {
        "baseline": baseline.predict_probabilities(base_model, evaluation),
        "random_forest": random_forest.predict_probabilities(rf_model, evaluation),
        "random_forest_evp": evp_model.predict_proba(evp_features(evaluation))[:, 1],
    }
    metrics = []
    for name, probabilities in models.items():
        predictions = make_predictions(evaluation, probabilities)
        score = precision_at_k(predictions)
        hits = int(predictions.head(TOP_K)[LABEL].sum())
        path = RESULTS_DIR / f"{name}_{args.split}_predictions.csv"
        predictions.to_csv(path, index=False)
        metrics.append({"split": args.split, "year": int(evaluation["year"].iloc[0]), "model": name,
                        "precision_at_20": score, "correct_at_20": hits})
        print(f"{name}: Precision@{TOP_K} = {score:.2%} ({hits}/{TOP_K})")

    output = RESULTS_DIR / f"{args.split}_metrics.csv"
    pd.DataFrame(metrics).to_csv(output, index=False)
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()