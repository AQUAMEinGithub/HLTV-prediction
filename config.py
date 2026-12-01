from pathlib import Path

DATA_DIR = Path("data")
RESULTS_DIR = Path("results")

TRAIN_PATH = DATA_DIR / "train.csv"
VAL_PATH = DATA_DIR / "val.csv"
TEST_PATH = DATA_DIR / "test.csv"

FEATURES = [
    "rating",
    "kd_ratio",
    "maps_played",
    "rounds_played",
    "mvps",
    "evps",
]

BASELINE_FEATURES = ["rating"]

LABEL = "top20"
TOP_K = 20

RANDOM_STATE = 42