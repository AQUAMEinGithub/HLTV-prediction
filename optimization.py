"""Compare training windows, hyperparameters, and feature choices."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import ParameterGrid
from sklearn.pipeline import make_pipeline

from config import FEATURES, LABEL, RANDOM_STATE, TOP_K, TRAIN_PATH, VAL_PATH


OUTPUT_DIR = Path("results") / "optimization"
PARAM_GRID = {"n_estimators": [100, 200], "max_depth": [10, None],
              "min_samples_leaf": [2, 5], "max_features": ["sqrt", None]}
FINAL_PARAMS = {"n_estimators": 200, "max_depth": 10,
                "min_samples_leaf": 5, "max_features": "sqrt"}
FINAL_START_YEAR = 2020

# Events with verified EVP records / events in the MVP table.
# This is an event-coverage proxy, not a verified award-completeness rate.
EVP_COVERAGE = {
    2018: 23 / 33, 2019: 27 / 30, 2020: 1 / 25, 2021: 13 / 20,
    2022: 10 / 13, 2023: 5 / 18, 2024: 16 / 16, 2025: 24 / 24,
}


def features_for(df, columns, mode, evp_mode="none"):
    x = df[columns].copy()
    if "rating" in x:
        if mode == "percentile":
            x["rating"] = pd.to_numeric(x["rating"], errors="coerce").groupby(df["year"]).rank(pct=True)
        elif mode != "raw":
            raise ValueError(f"Unknown rating mode: {mode}")

    if evp_mode != "none":
        counts = pd.to_numeric(df["evps_observed"], errors="coerce").fillna(0)
        if evp_mode == "count":
            x["evps_observed"] = counts
        elif evp_mode == "count_coverage":
            x["evps_observed"] = counts
            x["evp_coverage"] = df["year"].map(EVP_COVERAGE)
            if x["evp_coverage"].isna().any():
                raise ValueError("Missing EVP event coverage for one or more years")
        elif evp_mode == "binary":
            x["evps_observed"] = (counts > 0).astype(int)
        else:
            raise ValueError(f"Unknown EVP mode: {evp_mode}")
    return x


def evaluate(train, val, cols, mode, params, evp_mode="none"):
    model = make_pipeline(SimpleImputer(strategy="median"),
                          RandomForestClassifier(random_state=RANDOM_STATE, **params))
    model.fit(features_for(train, cols, mode, evp_mode), train[LABEL])
    prob = model.predict_proba(features_for(val, cols, mode, evp_mode))[:, 1]
    ranking = val[["year", "player", LABEL, "mvps"]].copy()
    ranking["probability"] = prob
    ranking = ranking.sort_values("probability", ascending=False, kind="stable").reset_index(drop=True)
    ranking.insert(2, "predicted_rank", np.arange(1, len(ranking) + 1))
    hits = int(ranking.head(TOP_K)[LABEL].sum())
    return hits / TOP_K, hits, ranking, model


def save_table(records, filename):
    table = pd.DataFrame(records)
    table.to_csv(OUTPUT_DIR / filename, index=False)
    return table


def windows(train, val):
    records = []
    default_params = {"n_estimators": 200, "min_samples_leaf": 3}
    for mode in ("raw", "percentile"):
        for start in range(2018, 2024):
            subset = train.loc[train.year >= start]
            score, hits, _, _ = evaluate(subset, val, FEATURES, mode, default_params)
            records.append({"rating_mode": mode, "training_years": f"{start}-2023",
                            "training_samples": len(subset), "precision_at_20": score, "correct_at_20": hits})
    table = save_table(records, "training_windows.csv")
    print("\nTraining windows:")
    print(table.to_string(index=False))


def tuning(train, val):
    records = []
    combinations = list(ParameterGrid(PARAM_GRID))
    for mode in ("raw", "percentile"):
        for start in range(2018, 2024):
            subset = train.loc[train.year >= start]
            print(f"Tuning {mode}: {start}-2023", flush=True)
            for params in combinations:
                score, hits, _, _ = evaluate(subset, val, FEATURES, mode, params)
                records.append({"rating_mode": mode, "start_year": start,
                                "training_years": f"{start}-2023", "training_samples": len(subset),
                                **params, "precision_at_20": score, "correct_at_20": hits})
    table = save_table(records, "hyperparameter_results.csv")
    ranked = table.assign(depth_order=table["max_depth"].fillna(999)).sort_values(
        ["rating_mode", "precision_at_20", "start_year", "depth_order", "min_samples_leaf", "n_estimators"],
        ascending=[True, False, True, True, False, True], kind="stable")
    best = ranked.drop_duplicates("rating_mode").drop(columns="depth_order")
    best.to_csv(OUTPUT_DIR / "best_by_rating_mode.csv", index=False)
    print("\nBest parameters:")
    print(best[["rating_mode", "training_years", "n_estimators", "max_depth",
                "min_samples_leaf", "max_features", "precision_at_20"]].to_string(index=False))


def ablations(train, val):
    subset = train.loc[train.year >= FINAL_START_YEAR]
    groups = [("all_6_features", FEATURES),
              ("without_mvp", [f for f in FEATURES if f != "mvps"]),
              ("without_rating", [f for f in FEATURES if f != "rating"])]
    records = []
    for name, cols in groups:
        score, hits, ranking, _ = evaluate(subset, val, cols, "percentile", FINAL_PARAMS)
        official = ranking[ranking[LABEL].eq(1)]
        zero = official["mvps"].eq(0)
        recalled = int((zero & official.predicted_rank.le(TOP_K)).sum())
        records.append({"experiment": name, "rating_mode": "percentile",
                        "training_years": "2020-2023", "precision_at_20": score,
                        "correct_at_20": hits, "mvp_zero_recalled": recalled,
                        "mvp_zero_total": int(zero.sum())})
        ranking.to_csv(OUTPUT_DIR / f"{name}_val_predictions.csv", index=False)
    table = save_table(records, "feature_ablations.csv")
    print("\nFeature ablations:")
    print(table.to_string(index=False))


def evp_diagnostics(train, val):
    subset = train.loc[train.year >= FINAL_START_YEAR]
    for label, df in [("training", subset), ("validation", val)]:
        print(f"\n{label} EVP coverage:")
        for year, group in df.groupby("year"):
            known = group["evps_observed"].notna()
            positive = group[LABEL].eq(1)
            print(f"  {year}: {known.sum()}/{len(group)} candidates; "
                  f"{(known & positive).sum()}/{positive.sum()} official Top 20")

    experiments = [("evp_with_coverage", "count_coverage")]
    records = []
    for name, evp_mode in experiments:
        score, hits, ranking, _ = evaluate(subset, val, FEATURES, "percentile", FINAL_PARAMS, evp_mode=evp_mode)
        records.append({"experiment": name, "precision_at_20": score, "correct_at_20": hits})
        ranking.to_csv(OUTPUT_DIR / f"{name}_val_predictions.csv", index=False)
    table = save_table(records, "evp_experiments.csv")
    print("\nEVP comparison:")
    print(table.to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["all", "windows", "tuning", "features", "evp"], default="all")
    args = parser.parse_args()
    train, val = pd.read_csv(TRAIN_PATH), pd.read_csv(VAL_PATH)
    required = {"year", "player", LABEL, *FEATURES, "evps_observed"}
    for name, df in [("train", train), ("val", val)]:
        missing = required - set(df.columns)
        if missing:
            raise ValueError(f"{name}: missing {sorted(missing)}")
    if train.year.max() >= val.year.min() or val.year.nunique() != 1:
        raise ValueError("Expected historical train data and a single future validation year")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.stage in ("all", "windows"):
        windows(train, val)
    if args.stage in ("all", "tuning"):
        tuning(train, val)
    if args.stage in ("all", "features"):
        ablations(train, val)
    if args.stage in ("all", "evp"):
        evp_diagnostics(train, val)
    print(f"\nSaved to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()