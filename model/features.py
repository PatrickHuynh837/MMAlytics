
import pandas as pd
import numpy as np

from config import ROLLING_WINDOW


# =========================================================
# PHYSICAL FEATURES
# =========================================================

def create_physical_features(df):
    """Create physical differential features."""

    df = df.copy()

    df["height_diff"] = (
        df["fighter_1_height_cm"] - df["fighter_2_height_cm"]
    )

    df["reach_diff"] = (
        df["fighter_1_reach_cm"] - df["fighter_2_reach_cm"]
    )

    df["weight_diff"] = (
        df["fighter_1_weight_lbs"] - df["fighter_2_weight_lbs"]
    )

    df["age_diff"] = (
        (
            pd.to_datetime(df["event_date"])
            - pd.to_datetime(df["fighter_1_dob"])
        ).dt.days
        - (
            pd.to_datetime(df["event_date"])
            - pd.to_datetime(df["fighter_2_dob"])
        ).dt.days
    ) / 365.25

    return df


# =========================================================
# RECORD FEATURES
# =========================================================

def create_record_features(df):
    """Create prior record and win rate differential features."""

    df = df.copy()

    # Career record differentials
    df["win_diff"] = (
        df["fighter_1_prior_wins"]
        - df["fighter_2_prior_wins"]
    )

    df["loss_diff"] = (
        df["fighter_1_prior_losses"]
        - df["fighter_2_prior_losses"]
    )

    df["draw_diff"] = (
        df["fighter_1_prior_draws"]
        - df["fighter_2_prior_draws"]
    )

    # Calculate prior total fights
    fighter_1_total = (
        df["fighter_1_prior_wins"]
        + df["fighter_1_prior_losses"]
        + df["fighter_1_prior_draws"]
    )

    fighter_2_total = (
        df["fighter_2_prior_wins"]
        + df["fighter_2_prior_losses"]
        + df["fighter_2_prior_draws"]
    )

    # Career win rates
    df["fighter_1_win_rate"] = (
        df["fighter_1_prior_wins"] / fighter_1_total.replace(0, np.nan)
    )

    df["fighter_2_win_rate"] = (
        df["fighter_2_prior_wins"] / fighter_2_total.replace(0, np.nan)
    )

    # Win rate differential
    df["win_rate_diff"] = (
        df["fighter_1_win_rate"] - df["fighter_2_win_rate"]
    )

    # Rolling win rate differential
    df["rolling_win_rate_diff"] = (
        df[f"fighter_1_win_rate_roll_{ROLLING_WINDOW}"]
        - df[f"fighter_2_win_rate_roll_{ROLLING_WINDOW}"]
    )

    return df


# =========================================================
# STRIKING FEATURES
# =========================================================

def create_striking_features(df):
    """Create striking differential features."""

    df = df.copy()

    stats = [
        "slpm",
        "sapm",
        "str_acc",
        "str_def",
    ]

    for stat in stats:

        df[f"{stat}_roll_{ROLLING_WINDOW}_diff"] = (
            df[f"fighter_1_{stat}_roll_{ROLLING_WINDOW}"]
            - df[f"fighter_2_{stat}_roll_{ROLLING_WINDOW}"]
        )

    return df


# =========================================================
# GRAPPLING FEATURES
# =========================================================

def create_grappling_features(df):
    """Create grappling differential features."""

    df = df.copy()

    stats = [
        "td_avg",
        "td_acc",
        "td_def",
        "sub_avg",
        "ctrl_time",
        "td_success_rate",
    ]

    for stat in stats:

        df[f"{stat}_roll_{ROLLING_WINDOW}_diff"] = (
            df[f"fighter_1_{stat}_roll_{ROLLING_WINDOW}"]
            - df[f"fighter_2_{stat}_roll_{ROLLING_WINDOW}"]
        )

    return df


# =========================================================
# PERCEPTION FEATURES
# =========================================================

def create_perception_features(df):
    """Create perception-based features."""

    df = df.copy()

    df["rank_diff"] = (
        df["fighter_2_rank"] - df["fighter_1_rank"]
    )

    df["odds_diff"] = (
        df["fighter_1_odds"] - df["fighter_2_odds"]
    )

    return df



# =========================================================
# FEATURE PIPELINE
# =========================================================

def create_features(df):
    """Run all feature engineering."""

    df = create_physical_features(df)
    df = create_record_features(df)
    df = create_striking_features(df)
    df = create_grappling_features(df)
    df = create_perception_features(df)

    return df


# =========================================================
# LINEAR MODEL FEATURES
# Logistic Regression
# =========================================================

LINEAR_FEATURES = [

    # Physical Differences

    "height_diff",
    "reach_diff",
    "weight_diff",
    "age_diff",

    # Experience Differences

    "win_diff",
    "loss_diff",
    "draw_diff",
    "win_rate_diff",

    # Striking Differences

    f"slpm_roll_{ROLLING_WINDOW}_diff",
    f"sapm_roll_{ROLLING_WINDOW}_diff",
    f"str_acc_roll_{ROLLING_WINDOW}_diff",
    f"str_def_roll_{ROLLING_WINDOW}_diff",

    # Grappling Differences

    f"td_avg_roll_{ROLLING_WINDOW}_diff",
    f"td_acc_roll_{ROLLING_WINDOW}_diff",
    f"td_def_roll_{ROLLING_WINDOW}_diff",
    f"sub_avg_roll_{ROLLING_WINDOW}_diff",
    f"ctrl_time_roll_{ROLLING_WINDOW}_diff",
    f"td_success_rate_roll_{ROLLING_WINDOW}_diff",

    # Market Differences

    "rank_diff",
    "odds_diff",

   
]


# =========================================================
# TREE MODEL FEATURES
# XGBoost / Random Forest / CatBoost / LightGBM
# =========================================================

TREE_FEATURES = [

    
]