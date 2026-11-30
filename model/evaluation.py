
from preprocessing import *

from features import (
    create_features,
    LINEAR_FEATURES,
    TREE_FEATURES
)

from models import (
    run_logistic_regression,
    run_xgboost,
    run_random_forest,
    run_catboost
)

import pandas as pd
from sqlalchemy import create_engine

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)

import os
from dotenv import load_dotenv
from pathlib import Path


# =========================
# EVALUATION PERIODS
# =========================

EVALUATION_PERIODS = [
    ("2021-01-01", "2021-12-31"),
    ("2022-01-01", "2022-12-31"),
    ("2023-01-01", "2023-12-31"),
    ("2024-01-01", "2024-12-31"),
    ("2025-01-01", "2025-12-31"),
    ("2026-01-01", "2026-11-23"),
]


# =========================
# DB CONNECTION
# =========================

load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

DB_URL = os.getenv("DB_URL")

if not DB_URL:
    raise ValueError(
        "DB_URL is missing from environment variables"
    )

engine = create_engine(
    DB_URL,
    pool_pre_ping=True,
    pool_recycle=3600
)


# =========================
# LOAD FULL HISTORICAL DATA
# =========================

df = pd.read_sql(
    """
    SELECT *
    FROM ml.fight_dataset
    ORDER BY event_date ASC
    """,
    engine
)


# =========================
# DATE PROCESSING
# =========================

df["event_date"] = pd.to_datetime(
    df["event_date"]
)

df = df.dropna(
    subset=[
        "event_date",
        "winner",
        "fighter_1",
        "fighter_2"
    ]
).copy()


# =========================
# TARGET
# =========================

df["fighter_1_win"] = (
    df["winner"] == df["fighter_1"]
).astype(int)


# =========================
# PREPROCESSING
# =========================

df = preprocess_ranks(df)

df = preprocess_weight(df)

df = df.reset_index(drop=True)

df["fight_id"] = df.index


# =========================
# BUILD FIGHTER HISTORY
# =========================

history = build_fighter_history(df)

df = add_fighter_cumulative_features(
    df,
    history
)

df = add_striking_rolling_features(
    df,
    history
)

df = add_grappling_rolling_features(
    df,
    history
)


# =========================
# FEATURE ENGINEERING
# =========================

df = create_features(df)


# =========================
# EVALUATION FUNCTION
# =========================

def evaluate_model(
    name,
    y_true,
    y_pred,
    y_prob
):

    print(
        f"\n================ {name.upper()} ================\n"
    )

    print(
        f"Accuracy: "
        f"{accuracy_score(y_true, y_pred):.4f}"
    )

    print(
        f"ROC AUC: "
        f"{roc_auc_score(y_true, y_prob):.4f}"
    )

    print(
        f"F1 Score (Macro): "
        f"{f1_score(y_true, y_pred, average='macro'):.4f}"
    )

    print("\nClassification Report:")

    print(
        classification_report(
            y_true,
            y_pred
        )
    )

    print("Confusion Matrix:")

    print(
        confusion_matrix(
            y_true,
            y_pred
        )
    )


# =========================
# MODELS
# =========================

models = [

    {
        "name": "Logistic Regression",
        "function": run_logistic_regression,
        "features": LINEAR_FEATURES
    },

    {
        "name": "XGBoost",
        "function": run_xgboost,
        "features": TREE_FEATURES
    },

    {
        "name": "Random Forest",
        "function": run_random_forest,
        "features": TREE_FEATURES
    },

    # {
    #     "name": "CatBoost",
    #     "function": run_catboost,
    #     "features": TREE_FEATURES
    # }

]


# =========================
# WALK-FORWARD EVALUATION
# =========================

all_results = []


for eval_start, eval_end in EVALUATION_PERIODS:

    eval_start = pd.Timestamp(eval_start)

    eval_end_exclusive = (
        pd.Timestamp(eval_end)
        + pd.Timedelta(days=1)
    )


    # =========================
    # TRAIN / TEST SPLIT
    # =========================

    train_df = df[
        df["event_date"] < eval_start
    ].copy()

    test_df = df[
        (df["event_date"] >= eval_start) &
        (df["event_date"] < eval_end_exclusive)
    ].copy()


    if train_df.empty or test_df.empty:
        print(
            f"\nSkipping {eval_start.year}: "
            "insufficient data."
        )
        continue


    # =========================
    # SPLIT INFORMATION
    # =========================

    print("\n\n")
    print("=" * 65)

    print(
        f"WALK-FORWARD EVALUATION: {eval_start.year}"
    )

    print("=" * 65)

    print(
        f"\nTraining period: "
        f"{train_df['event_date'].min().date()} "
        f"-> "
        f"{train_df['event_date'].max().date()}"
    )

    print(
        f"Evaluation period: "
        f"{test_df['event_date'].min().date()} "
        f"-> "
        f"{test_df['event_date'].max().date()}"
    )

    print(
        f"Training fights: {len(train_df)}"
    )

    print(
        f"Evaluation fights: {len(test_df)}"
    )


    # =========================
    # RUN MODELS
    # =========================

    results = []

    for model_info in models:

        name = model_info["name"]

        model_function = model_info["function"]

        features = model_info["features"]


        model, acc, preds, probs, y_test = model_function(
            train_df,
            test_df,
            features,
            "fighter_1_win"
        )


        evaluate_model(
            name,
            y_test,
            preds,
            probs
        )


        results.append({

            "year": eval_start.year,

            "model": name,

            "accuracy": accuracy_score(
                y_test,
                preds
            ),

            "roc_auc": roc_auc_score(
                y_test,
                probs
            ),

            "f1(macro)": f1_score(
                y_test,
                preds,
                average="macro"
            )

        })


    # =========================
    # YEARLY MODEL COMPARISON
    # =========================

    results_df = pd.DataFrame(results)

    print("\n")
    print("=" * 65)

    print(
        f"{eval_start.year} MODEL COMPARISON"
    )

    print("=" * 65)

    print(
        results_df.sort_values(
            by="roc_auc",
            ascending=False
        ).to_string(index=False)
    )


    all_results.extend(results)


# =========================
# OVERALL MODEL COMPARISON
# =========================

all_results_df = pd.DataFrame(all_results)

print("\n\n")
print("=" * 80)
print("OVERALL WALK-FORWARD MODEL COMPARISON")
print("=" * 80)


if not all_results_df.empty:

    overall = (
        all_results_df
        .groupby("model")
        .agg(
            avg_accuracy=("accuracy", "mean"),
            avg_roc_auc=("roc_auc", "mean"),
            avg_f1=("f1(macro)", "mean")
        )
        .reset_index()
    )

    print(
        overall.sort_values(
            by="avg_roc_auc",
            ascending=False
        ).to_string(index=False)
    )