
import numpy as np
import pandas as pd

from config import ROLLING_WINDOW


EPSILON = 1e-8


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

    fighter_1_age = (
        pd.to_datetime(df["event_date"])
        - pd.to_datetime(df["fighter_1_dob"])
    ).dt.days / 365.25

    fighter_2_age = (
        pd.to_datetime(df["event_date"])
        - pd.to_datetime(df["fighter_2_dob"])
    ).dt.days / 365.25

    df["fighter_1_age"] = fighter_1_age
    df["fighter_2_age"] = fighter_2_age

    df["age_diff"] = fighter_1_age - fighter_2_age

    return df


# =========================================================
# RECORD FEATURES
# =========================================================

def create_record_features(df):
    """Create prior record and experience features."""

    df = df.copy()

    for fighter in [1, 2]:

        wins = df[f"fighter_{fighter}_prior_wins"]
        losses = df[f"fighter_{fighter}_prior_losses"]
        draws = df[f"fighter_{fighter}_prior_draws"]

        total = wins + losses + draws

        df[f"fighter_{fighter}_total_fights"] = total

        df[f"fighter_{fighter}_win_rate"] = (
            wins / total.replace(0, np.nan)
        )

        df[f"fighter_{fighter}_loss_rate"] = (
            losses / total.replace(0, np.nan)
        )

        df[f"fighter_{fighter}_finish_experience"] = (
            wins / (total + EPSILON)
        )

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

    df["win_rate_diff"] = (
        df["fighter_1_win_rate"]
        - df["fighter_2_win_rate"]
    )

    df["experience_diff"] = (
        df["fighter_1_total_fights"]
        - df["fighter_2_total_fights"]
    )

    return df


# =========================================================
# STRIKING FEATURES
# =========================================================

def create_striking_features(df):
    """Create striking differentials and fighter-level features."""

    df = df.copy()

    window = ROLLING_WINDOW

    stats = [
        "slpm",
        "sapm",
        "str_acc",
        "str_def",
    ]

    for stat in stats:

        f1 = df[f"fighter_1_{stat}_roll_{window}"]
        f2 = df[f"fighter_2_{stat}_roll_{window}"]

        df[f"{stat}_roll_{window}_diff"] = f1 - f2

        df[f"fighter_1_{stat}"] = f1
        df[f"fighter_2_{stat}"] = f2

        df[f"{stat}_relative"] = (
            (f1 - f2) /
            (f1.abs() + f2.abs() + EPSILON)
        )

    # Striking efficiency
    for fighter in [1, 2]:

        slpm = df[f"fighter_{fighter}_slpm"]
        accuracy = df[f"fighter_{fighter}_str_acc"]

        df[f"fighter_{fighter}_striking_efficiency"] = (
            slpm * accuracy
        )

    df["striking_efficiency_diff"] = (
        df["fighter_1_striking_efficiency"]
        - df["fighter_2_striking_efficiency"]
    )

    # Offensive output versus opponent defense
    df["fighter_1_striking_matchup"] = (
        df["fighter_1_slpm"]
        * (1 - df["fighter_2_str_def"])
    )

    df["fighter_2_striking_matchup"] = (
        df["fighter_2_slpm"]
        * (1 - df["fighter_1_str_def"])
    )

    df["striking_matchup_diff"] = (
        df["fighter_1_striking_matchup"]
        - df["fighter_2_striking_matchup"]
    )

    return df


# =========================================================
# GRAPPLING FEATURES
# =========================================================

def create_grappling_features(df):
    """Create grappling differentials and matchup features."""

    df = df.copy()

    window = ROLLING_WINDOW

    stats = [
        "td_avg",
        "td_acc",
        "td_def",
        "sub_avg",
        "ctrl_time",
        "td_success_rate",
    ]

    for stat in stats:

        f1 = df[f"fighter_1_{stat}_roll_{window}"]
        f2 = df[f"fighter_2_{stat}_roll_{window}"]

        df[f"{stat}_roll_{window}_diff"] = f1 - f2

        df[f"fighter_1_{stat}"] = f1
        df[f"fighter_2_{stat}"] = f2

        df[f"{stat}_relative"] = (
            (f1 - f2) /
            (f1.abs() + f2.abs() + EPSILON)
        )

    # Takedown efficiency
    for fighter in [1, 2]:

        td_avg = df[f"fighter_{fighter}_td_avg"]
        td_acc = df[f"fighter_{fighter}_td_acc"]

        df[f"fighter_{fighter}_takedown_efficiency"] = (
            td_avg * td_acc
        )

    df["takedown_efficiency_diff"] = (
        df["fighter_1_takedown_efficiency"]
        - df["fighter_2_takedown_efficiency"]
    )

    # Offensive takedowns versus opponent defense
    df["fighter_1_takedown_matchup"] = (
        df["fighter_1_td_avg"]
        * (1 - df["fighter_2_td_def"])
    )

    df["fighter_2_takedown_matchup"] = (
        df["fighter_2_td_avg"]
        * (1 - df["fighter_1_td_def"])
    )

    df["takedown_matchup_diff"] = (
        df["fighter_1_takedown_matchup"]
        - df["fighter_2_takedown_matchup"]
    )

    # Submission threat
    df["submission_threat_diff"] = (
        df["fighter_1_sub_avg"]
        - df["fighter_2_sub_avg"]
    )

    return df


# =========================================================
# PERCEPTION FEATURES
# =========================================================

def create_perception_features(df):
    """Create market and ranking features."""

    df = df.copy()

    df["rank_diff"] = (
        df["fighter_2_rank"] - df["fighter_1_rank"]
    )

    df["odds_diff"] = (
        df["fighter_1_odds"] - df["fighter_2_odds"]
    )

    return df


# =========================================================
# ADDITIONAL PHYSICAL FEATURES
# =========================================================

def create_physical_matchup_features(df):
    """Create nonlinear physical matchup features."""

    df = df.copy()

    df["age_diff_abs"] = df["age_diff"].abs()
    df["reach_diff_abs"] = df["reach_diff"].abs()
    df["height_diff_abs"] = df["height_diff"].abs()

    df["age_diff_squared"] = df["age_diff"] ** 2

    return df


# =========================================================
# FEATURE PIPELINE
# =========================================================

def create_features(df):
    """Generate all features for linear and tree models."""

    df = create_physical_features(df)
    df = create_record_features(df)
    df = create_striking_features(df)
    df = create_grappling_features(df)
    df = create_perception_features(df)

    df = create_physical_matchup_features(df)

    return df


# =========================================================
# LOGISTIC REGRESSION FEATURES
# EXISTING BASELINE - UNCHANGED
# =========================================================

LINEAR_FEATURES = [

    # Physical
    "height_diff",
    "reach_diff",
    "weight_diff",
    "age_diff",

    # Experience
    "win_diff",
    "loss_diff",
    "draw_diff",
    "win_rate_diff",

    # Striking
    f"slpm_roll_{ROLLING_WINDOW}_diff",
    f"sapm_roll_{ROLLING_WINDOW}_diff",
    f"str_acc_roll_{ROLLING_WINDOW}_diff",
    f"str_def_roll_{ROLLING_WINDOW}_diff",

    # Grappling
    f"td_avg_roll_{ROLLING_WINDOW}_diff",
    f"td_acc_roll_{ROLLING_WINDOW}_diff",
    f"td_def_roll_{ROLLING_WINDOW}_diff",
    f"sub_avg_roll_{ROLLING_WINDOW}_diff",
    f"ctrl_time_roll_{ROLLING_WINDOW}_diff",
    f"td_success_rate_roll_{ROLLING_WINDOW}_diff",

    # Market
    "rank_diff",
    "odds_diff",
]


# =========================================================
# EXPERIMENTAL FEATURES
# =========================================================

EXPERIMENTAL_FEATURES = [

    "experience_diff",

    "striking_efficiency_diff",
    "striking_matchup_diff",

    "takedown_efficiency_diff",
    "takedown_matchup_diff",

    "submission_threat_diff",

    "age_diff_abs",
    "reach_diff_abs",
    "height_diff_abs",
    "age_diff_squared",
]


# =========================================================
# TREE MODEL FEATURES
# RANDOM FOREST / XGBOOST / CATBOOST / LIGHTGBM
# =========================================================

TREE_FEATURES = [

    # -----------------------------------------------------
    # PHYSICAL
    # -----------------------------------------------------

    "fighter_1_age",
    "fighter_2_age",

    "height_diff",
    "reach_diff",
    "weight_diff",

    "age_diff_abs",
    "reach_diff_abs",
    "height_diff_abs",
    "age_diff_squared",

    # -----------------------------------------------------
    # EXPERIENCE
    # -----------------------------------------------------

    "fighter_1_prior_wins",
    "fighter_2_prior_wins",

    "fighter_1_prior_losses",
    "fighter_2_prior_losses",

    "fighter_1_prior_draws",
    "fighter_2_prior_draws",

    "fighter_1_total_fights",
    "fighter_2_total_fights",

    "fighter_1_win_rate",
    "fighter_2_win_rate",

    "fighter_1_loss_rate",
    "fighter_2_loss_rate",

    "win_diff",
    "loss_diff",
    "win_rate_diff",
    "experience_diff",

    # -----------------------------------------------------
    # STRIKING
    # -----------------------------------------------------

    "fighter_1_slpm",
    "fighter_2_slpm",

    "fighter_1_sapm",
    "fighter_2_sapm",

    "fighter_1_str_acc",
    "fighter_2_str_acc",

    "fighter_1_str_def",
    "fighter_2_str_def",

    "slpm_relative",
    "sapm_relative",
    "str_acc_relative",
    "str_def_relative",

    "striking_efficiency_diff",
    "striking_matchup_diff",

    # -----------------------------------------------------
    # GRAPPLING
    # -----------------------------------------------------

    "fighter_1_td_avg",
    "fighter_2_td_avg",

    "fighter_1_td_acc",
    "fighter_2_td_acc",

    "fighter_1_td_def",
    "fighter_2_td_def",

    "fighter_1_sub_avg",
    "fighter_2_sub_avg",

    "fighter_1_ctrl_time",
    "fighter_2_ctrl_time",

    "fighter_1_td_success_rate",
    "fighter_2_td_success_rate",

    "td_avg_relative",
    "td_acc_relative",
    "td_def_relative",

    "takedown_efficiency_diff",
    "takedown_matchup_diff",
    "submission_threat_diff",

    # -----------------------------------------------------
    # MARKET
    # -----------------------------------------------------

    "fighter_1_rank",
    "fighter_2_rank",
    "rank_diff",

    "fighter_1_odds",
    "fighter_2_odds",
    "odds_diff",
]
