"""Logistic regression baseline using annual HLTV Rating."""

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from config import BASELINE_FEATURES, LABEL, RANDOM_STATE, TOP_K, TRAIN_PATH, VAL_PATH


def create_model():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=1000, random_state=RANDOM_STATE))


def get_features(df):
    return df[BASELINE_FEATURES]


def train_model(train_df):
    model = create_model()
    model.fit(get_features(train_df), train_df[LABEL])
    return model


def predict_probabilities(model, df):
    return model.predict_proba(get_features(df))[:, 1]


def main():
    train_df = pd.read_csv(TRAIN_PATH)
    val_df = pd.read_csv(VAL_PATH)

    model = train_model(train_df)
    probabilities = predict_probabilities(model, val_df)
    top_indices = np.argsort(-probabilities, kind="stable")[:TOP_K]
    predictions = val_df.iloc[top_indices][["year", "player", LABEL]].copy()
    predictions.insert(2, "probability", probabilities[top_indices])

    print(f"Validation Precision@{TOP_K}: {predictions[LABEL].sum() / TOP_K:.2%}")
    print(predictions.to_string(index=False))


if __name__ == "__main__":
    main()
