"""Evaluate annual HLTV Top 20 predictions."""

import numpy as np

from config import LABEL, TOP_K


def make_predictions(df, probabilities):
    predictions = df.copy()
    predictions["probability"] = probabilities
    predictions = predictions.sort_values("probability", ascending=False, kind="stable")
    predictions.insert(2, "predicted_rank", np.arange(1, len(predictions) + 1))
    return predictions.reset_index(drop=True)


def precision_at_k(predictions, k=TOP_K):
    return predictions.head(k)[LABEL].sum() / k
