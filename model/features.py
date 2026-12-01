
import pandas as pd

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
    """Create prior record differential features."""

    df = df.copy()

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
# RATIO FEATURES
# =========================================================

def create_ratio_features(df):
    """Create ratio-based features for tree models."""

    df = df.copy()

    eps = 1e-6

    # ==========================
    # Experience Ratios
    # ==========================

    df["win_ratio"] = (
        (df["fighter_1_prior_wins"] + 1)
        / (df["fighter_2_prior_wins"] + 1)
    )

    df["loss_ratio"] = (
        (df["fighter_1_prior_losses"] + 1)
        / (df["fighter_2_prior_losses"] + 1)
    )

    df["draw_ratio"] = (
        (df["fighter_1_prior_draws"] + 1)
        / (df["fighter_2_prior_draws"] + 1)
    )

    fighter_1_total_fights = (
        df["fighter_1_prior_wins"]
        + df["fighter_1_prior_losses"]
        + df["fighter_1_prior_draws"]
    )

    fighter_2_total_fights = (
        df["fighter_2_prior_wins"]
        + df["fighter_2_prior_losses"]
        + df["fighter_2_prior_draws"]
    )

    df["experience_ratio"] = (
        (fighter_1_total_fights + 1)
        / (fighter_2_total_fights + 1)
    )

    # Win percentage advantage

    fighter_1_win_pct = (
        df["fighter_1_prior_wins"]
        / (fighter_1_total_fights + 1)
    )

    fighter_2_win_pct = (
        df["fighter_2_prior_wins"]
        / (fighter_2_total_fights + 1)
    )

    df["win_pct_ratio"] = (
        (fighter_1_win_pct + eps)
        / (fighter_2_win_pct + eps)
    )

    # ==========================
    # Physical Ratios
    # ==========================

    df["height_ratio"] = (
        df["fighter_1_height_cm"]
        / (df["fighter_2_height_cm"] + eps)
    )

    df["reach_ratio"] = (
        df["fighter_1_reach_cm"]
        / (df["fighter_2_reach_cm"] + eps)
    )

    df["weight_ratio"] = (
        df["fighter_1_weight_lbs"]
        / (df["fighter_2_weight_lbs"] + eps)
    )

    # ==========================
    # Striking Ratios
    # ==========================

    df["slpm_ratio"] = (
        df[f"fighter_1_slpm_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_slpm_roll_{ROLLING_WINDOW}"] + eps)
    )

    df["sapm_ratio"] = (
        df[f"fighter_1_sapm_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_sapm_roll_{ROLLING_WINDOW}"] + eps)
    )

    df["str_acc_ratio"] = (
        df[f"fighter_1_str_acc_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_str_acc_roll_{ROLLING_WINDOW}"] + eps)
    )

    df["str_def_ratio"] = (
        df[f"fighter_1_str_def_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_str_def_roll_{ROLLING_WINDOW}"] + eps)
    )

    # Combined striking dominance

    df["strike_efficiency_ratio"] = (
        (
            df[f"fighter_1_slpm_roll_{ROLLING_WINDOW}"]
            * df[f"fighter_1_str_acc_roll_{ROLLING_WINDOW}"]
        )
        /
        (
            df[f"fighter_2_slpm_roll_{ROLLING_WINDOW}"]
            * df[f"fighter_2_str_acc_roll_{ROLLING_WINDOW}"]
            + eps
        )
    )

    df["damage_resistance_ratio"] = (
        df[f"fighter_2_sapm_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_1_sapm_roll_{ROLLING_WINDOW}"] + eps)
    )

    # ==========================
    # Grappling Ratios
    # ==========================

    df["td_avg_ratio"] = (
        df[f"fighter_1_td_avg_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_td_avg_roll_{ROLLING_WINDOW}"] + eps)
    )

    df["td_acc_ratio"] = (
        df[f"fighter_1_td_acc_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_td_acc_roll_{ROLLING_WINDOW}"] + eps)
    )

    df["td_def_ratio"] = (
        df[f"fighter_1_td_def_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_td_def_roll_{ROLLING_WINDOW}"] + eps)
    )

    df["sub_avg_ratio"] = (
        df[f"fighter_1_sub_avg_roll_{ROLLING_WINDOW}"]
        / (df[f"fighter_2_sub_avg_roll_{ROLLING_WINDOW}"] + eps)
    )

    df["grappling_control_ratio"] = (
        (
            df[f"fighter_1_td_avg_roll_{ROLLING_WINDOW}"]
            + df[f"fighter_1_sub_avg_roll_{ROLLING_WINDOW}"]
        )
        /
        (
            df[f"fighter_2_td_avg_roll_{ROLLING_WINDOW}"]
            + df[f"fighter_2_sub_avg_roll_{ROLLING_WINDOW}"]
            + eps
        )
    )

    df["td_success_ratio"] = (
        df[f"fighter_1_td_success_rate_roll_{ROLLING_WINDOW}"]
        / (
            df[f"fighter_2_td_success_rate_roll_{ROLLING_WINDOW}"]
            + eps
        )
    )

    # ==========================
    # Ranking + Market Ratios
    # ==========================

    df["rank_ratio"] = (
        (df["fighter_2_rank"] + 1)
        / (df["fighter_1_rank"] + 1)
    )

    df["odds_ratio"] = (
        (df["fighter_1_odds"] + 1)
        / (df["fighter_2_odds"] + 1)
    )

    return df


# =========================================================
# INTERACTION FEATURES
# =========================================================

def create_interaction_features(df):
    """Create MMA-specific interaction features."""

    df = df.copy()

    eps = 1e-6

    # ==========================
    # Striking Interactions
    # ==========================

    # Offensive output adjusted by accuracy

    df["fighter_1_strike_quality"] = (
        df[f"fighter_1_slpm_roll_{ROLLING_WINDOW}"]
        * df[f"fighter_1_str_acc_roll_{ROLLING_WINDOW}"]
    )

    df["fighter_2_strike_quality"] = (
        df[f"fighter_2_slpm_roll_{ROLLING_WINDOW}"]
        * df[f"fighter_2_str_acc_roll_{ROLLING_WINDOW}"]
    )

    df["strike_quality_diff"] = (
        df["fighter_1_strike_quality"]
        - df["fighter_2_strike_quality"]
    )

    # Damage output vs damage absorbed

    df["fighter_1_damage_balance"] = (
        df[f"fighter_1_slpm_roll_{ROLLING_WINDOW}"]
        - df[f"fighter_1_sapm_roll_{ROLLING_WINDOW}"]
    )

    df["fighter_2_damage_balance"] = (
        df[f"fighter_2_slpm_roll_{ROLLING_WINDOW}"]
        - df[f"fighter_2_sapm_roll_{ROLLING_WINDOW}"]
    )

    df["damage_balance_diff"] = (
        df["fighter_1_damage_balance"]
        - df["fighter_2_damage_balance"]
    )

    # ==========================
    # Grappling Interactions
    # ==========================

    # Takedown ability + takedown defense

    df["fighter_1_grappling_control"] = (
        df[f"fighter_1_td_avg_roll_{ROLLING_WINDOW}"]
        * df[f"fighter_1_td_acc_roll_{ROLLING_WINDOW}"]
        * df[f"fighter_1_td_def_roll_{ROLLING_WINDOW}"]
    )

    df["fighter_2_grappling_control"] = (
        df[f"fighter_2_td_avg_roll_{ROLLING_WINDOW}"]
        * df[f"fighter_2_td_acc_roll_{ROLLING_WINDOW}"]
        * df[f"fighter_2_td_def_roll_{ROLLING_WINDOW}"]
    )

    df["grappling_control_diff"] = (
        df["fighter_1_grappling_control"]
        - df["fighter_2_grappling_control"]
    )

    # Submission threat

    df["submission_advantage"] = (
        df[f"fighter_1_sub_avg_roll_{ROLLING_WINDOW}"]
        - df[f"fighter_2_sub_avg_roll_{ROLLING_WINDOW}"]
    )

    # ==========================
    # Physical Interactions
    # ==========================

    # Reach matters more for high-volume strikers

    df["reach_striking_advantage"] = (
        df["fighter_1_reach_cm"]
        * df[f"fighter_1_slpm_roll_{ROLLING_WINDOW}"]
    ) - (
        df["fighter_2_reach_cm"]
        * df[f"fighter_2_slpm_roll_{ROLLING_WINDOW}"]
    )

    # Size + weight interaction

    df["size_advantage"] = (
        df["fighter_1_height_cm"]
        * df["fighter_1_weight_lbs"]
    ) - (
        df["fighter_2_height_cm"]
        * df["fighter_2_weight_lbs"]
    )

    # ==========================
    # Market + Performance
    # ==========================

    df["market_stat_mismatch"] = (
        df["win_pct_ratio"]
        / (df["odds_ratio"] + eps)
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
    df = create_ratio_features(df)
    df = create_interaction_features(df)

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

    # Handcrafted Interactions

    "strike_quality_diff",
    "damage_balance_diff",
    "grappling_control_diff",
    "submission_advantage",
    "reach_striking_advantage",
    "size_advantage",
    "market_stat_mismatch",
]


# =========================================================
# TREE MODEL FEATURES
# XGBoost / Random Forest / CatBoost / LightGBM
# =========================================================

TREE_FEATURES = [

    # Market / Perception Ratios

    "odds_ratio",
    "rank_ratio",

    # Experience Ratios

    "win_ratio",
    "win_pct_ratio",
    "experience_ratio",

    # Physical Ratios

    "height_ratio",
    "reach_ratio",
    "weight_ratio",

    # Striking Ratios

    "slpm_ratio",
    "sapm_ratio",
    "str_acc_ratio",
    "str_def_ratio",
    "strike_efficiency_ratio",
    "damage_resistance_ratio",

    # Grappling Ratios

    "td_avg_ratio",
    "td_acc_ratio",
    "td_def_ratio",
    "sub_avg_ratio",
    "td_success_ratio",
    "grappling_control_ratio",

    # Handcrafted Interactions

    "strike_quality_diff",
    "damage_balance_diff",
    "grappling_control_diff",
    "submission_advantage",
    "reach_striking_advantage",
    "size_advantage",
    "market_stat_mismatch",
]