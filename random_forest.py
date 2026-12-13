"""Random forest classifier using multiple annual player statistics."""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline

from config import FEATURES, LABEL, RANDOM_STATE, TOP_K, TRAIN_PATH, VAL_PATH
from rating_features import prepare_features


def create_model(**params):
    defaults = {
        "n_estimators": 200,
        "min_samples_leaf": 3,
        "random_state": RANDOM_STATE,
    }
    defaults.update(params)
    return make_pipeline(SimpleImputer(strategy="median"), RandomForestClassifier(**defaults))


def get_features(df):
    return prepare_features(df, FEATURES)


def train_model(train_df, **params):
    model = create_model(**params)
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
