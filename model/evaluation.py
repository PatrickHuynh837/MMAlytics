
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
    run_catboost,
    run_voting,
    run_stacking,
    run_lightgbm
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
# CONFIGURATION
# =========================

EVALUATION_PERIODS = [
    ("2021-01-01", "2021-12-31"),
    ("2022-01-01", "2022-12-31"),
    ("2023-01-01", "2023-12-31"),
    ("2024-01-01", "2024-12-31"),
    ("2025-01-01", "2025-12-31"),
    ("2026-01-01", "2026-11-23"),
]

TARGET = "fighter_1_win"

STACKING_SPLITS = 5


# =========================
# MODEL SELECTION
# =========================

AVAILABLE_MODELS = {

    "1": {
        "name": "Logistic Regression",
        "function": run_logistic_regression,
        "features": LINEAR_FEATURES
    },

    "2": {
        "name": "XGBoost",
        "function": run_xgboost,
        "features": TREE_FEATURES
    },

    "3": {
        "name": "Random Forest",
        "function": run_random_forest,
        "features": LINEAR_FEATURES
    },

    "4": {
        "name": "CatBoost",
        "function": run_catboost,
        "features": TREE_FEATURES
    },

    "5": {
        "name": "LightGBM",
        "function": run_lightgbm,
        "features": TREE_FEATURES
    },

    "6": {
        "name": "Soft Voting",
        "function": run_voting,
        "features": None
    },

    "7": {
        "name": "Stacking",
        "function": run_stacking,
        "features": None
    }

}


def select_models():

    print("\n")
    print("=" * 45)
    print("       MMAlytics Model Selection")
    print("=" * 45)

    print("\nAvailable models:\n")

    for number, model in AVAILABLE_MODELS.items():

        print(
            f"{number}. {model['name']}"
        )

    print("\nEnter model numbers separated by commas.")

    print("Example: 2,3,4")

    print("Enter 'all' to run every model.")

    while True:

        selection = input("\nYour selection: ").strip().lower()

        if selection == "all":

            selected = list(
                AVAILABLE_MODELS.values()
            )

            break

        selected_numbers = [
            number.strip()
            for number in selection.split(",")
        ]

        invalid = [
            number
            for number in selected_numbers
            if number not in AVAILABLE_MODELS
        ]

        if invalid:

            print(
                f"\nInvalid selection: {invalid}"
            )

            print("Please try again.")

            continue

        if not selected_numbers:

            print("\nPlease select at least one model.")

            continue

        # Remove duplicate selections while preserving order.

        selected_numbers = list(
            dict.fromkeys(selected_numbers)
        )

        selected = [
            AVAILABLE_MODELS[number]
            for number in selected_numbers
        ]

        break

    print("\nSelected models:\n")

    for model in selected:

        print(f"- {model['name']}")

    return selected


SELECTED_MODELS = select_models()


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

df[TARGET] = (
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

df = add_rolling_win_rate_features(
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
# RUN SELECTED MODEL
# =========================

def run_selected_model(
    model_info,
    train_df,
    test_df,
    scale_pos_weight
):

    name = model_info["name"]

    model_function = model_info["function"]

    features = model_info["features"]


    # Individual models.

    if features is not None:

        model, acc, preds, probs, y_test = model_function(
            train_df,
            test_df,
            features,
            TARGET
        )


    # Soft voting.

    elif name == "Soft Voting":

        model, acc, preds, probs, y_test = model_function(
            train_df,
            test_df,
            TARGET,
            scale_pos_weight=scale_pos_weight
        )


    # Stacking.

    elif name == "Stacking":

        model, acc, preds, probs, y_test = model_function(
            train_df,
            test_df,
            TARGET,
            n_splits=STACKING_SPLITS,
            scale_pos_weight=scale_pos_weight
        )


    evaluate_model(
        name,
        y_test,
        preds,
        probs
    )


    return {

        "year": None,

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

    }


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


    # Chronological ordering for stacking.

    train_df = train_df.sort_values(
        "event_date",
        kind="stable"
    ).reset_index(drop=True)

    test_df = test_df.sort_values(
        "event_date",
        kind="stable"
    ).reset_index(drop=True)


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
    # CLASS BALANCE
    # =========================

    class_counts = train_df[TARGET].value_counts()

    negative_count = class_counts.get(0, 0)
    positive_count = class_counts.get(1, 0)

    scale_pos_weight = (
        negative_count / positive_count
        if positive_count > 0
        else 1
    )

    print("\nTraining class balance:")

    print(class_counts.sort_index())

    print(
        f"Scale pos weight: {scale_pos_weight:.4f}"
    )


    # =========================
    # RUN SELECTED MODELS
    # =========================

    results = []

    for model_info in SELECTED_MODELS:

        result = run_selected_model(
            model_info,
            train_df,
            test_df,
            scale_pos_weight
        )

        result["year"] = eval_start.year

        results.append(result)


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
