
import pandas as pd

from config import ROLLING_WINDOW


# =========================================================
# PREPROCESSING
# =========================================================

def preprocess_ranks(df):
    df = df.copy()

    df["fighter_1_is_ranked"] = (
        df["fighter_1_rank"].between(0, 15).astype(int)
    )

    df["fighter_2_is_ranked"] = (
        df["fighter_2_rank"].between(0, 15).astype(int)
    )

    df["fighter_1_rank"] = df["fighter_1_rank"].fillna(16)
    df["fighter_2_rank"] = df["fighter_2_rank"].fillna(16)

    return df


def preprocess_weight(df):
    df = df.copy()

    weight_map = {
        "Flyweight": 125,
        "Bantamweight": 135,
        "Featherweight": 145,
        "Lightweight": 155,
        "Welterweight": 170,
        "Middleweight": 185,
        "Light Heavyweight": 205,
    }

    for fighter in [1, 2]:
        column = f"fighter_{fighter}_weight_lbs"

        df[column] = df[column].fillna(
            df["weight_class"].map(weight_map)
        )

    return df


def preprocess_fight_stats(df):
    return df


# =========================================================
# REUSABLE HELPERS
# =========================================================

def _build_fighter_side_history(df, fighter_num):
    """
    Extract one fighter's information from each fight and
    normalize the column names into a common fighter schema.
    """

    opponent_num = 2 if fighter_num == 1 else 1

    shared_columns = [
        "fight_id",
        "event_date",
        "winner",
        "result",
    ]

    fighter_columns = [
        "height_cm",
        "weight_lbs",
        "reach_cm",
        "stance",
        "dob",
        "wins",
        "losses",
        "draws",
        "rank",
        "odds",
        "is_ranked",
        "slpm",
        "str_acc",
        "sapm",
        "str_def",
        "td_avg",
        "td_acc",
        "td_def",
        "sub_avg",
        "knockdowns",
        "sig_strikes_att",
        "sig_strikes_succ",
        "total_strikes_att",
        "total_strikes_succ",
        "takedown_att",
        "takedown_succ",
        "submission_att",
        "reversals",
        "ctrl_time",
    ]

    columns = (
        shared_columns
        + [
            f"fighter_{fighter_num}",
            f"fighter_{opponent_num}",
        ]
        + [
            f"fighter_{fighter_num}_{column}"
            for column in fighter_columns
        ]
    )

    history = df[columns].copy()

    rename_columns = {
        f"fighter_{fighter_num}": "fighter",
        f"fighter_{opponent_num}": "opponent",
    }

    rename_columns.update({
        f"fighter_{fighter_num}_{column}": column
        for column in fighter_columns
    })

    history = history.rename(columns=rename_columns)

    return history


def _merge_fighter_features(df, history, feature_columns):
    """
    Merge fighter-level historical features back into the
    original fight dataframe for both fighters.
    """

    df = df.copy()

    for fighter_num in [1, 2]:

        fighter_features = history[
            ["fight_id", "fighter"] + feature_columns
        ].copy()

        rename_columns = {
            "fighter": f"fighter_{fighter_num}"
        }

        rename_columns.update({
            column: f"fighter_{fighter_num}_{column}"
            for column in feature_columns
        })

        fighter_features = fighter_features.rename(
            columns=rename_columns
        )

        df = df.merge(
            fighter_features,
            on=["fight_id", f"fighter_{fighter_num}"],
            how="left"
        )

    return df


def _add_rolling_features(history, columns, window=ROLLING_WINDOW):
    """
    Calculate prior rolling averages for specified fighter
    statistics.

    shift(1) ensures the current fight is excluded.
    min_periods=1 allows fewer observations than the window.
    """

    history = history.sort_values(
        ["fighter", "event_date", "fight_id"]
    ).copy()

    for column in columns:

        history[f"{column}_roll_{window}"] = (
            history.groupby("fighter")[column]
            .transform(
                lambda s: s.shift(1).rolling(
                    window=window,
                    min_periods=1
                ).mean()
            )
        )

    return history


# =========================================================
# FIGHTER HISTORY
# =========================================================

def build_fighter_history(df):
    """
    Build a normalized historical dataframe containing
    one record per fighter per fight.
    """

    fighter_1_history = _build_fighter_side_history(df, 1)
    fighter_2_history = _build_fighter_side_history(df, 2)

    history = pd.concat(
        [fighter_1_history, fighter_2_history],
        ignore_index=True
    )

    def time_to_seconds(value):

        if pd.isna(value):
            return 0

        parts = str(value).split(":")

        if len(parts) == 2:
            minutes, seconds = parts

            return int(minutes) * 60 + int(seconds)

        if len(parts) == 3:
            hours, minutes, seconds = parts

            return (
                int(hours) * 3600
                + int(minutes) * 60
                + int(seconds)
            )

        return 0

    history["ctrl_time"] = history["ctrl_time"].apply(
        time_to_seconds
    )

    history = history.sort_values(
        ["fighter", "event_date", "fight_id"]
    ).reset_index(drop=True)

    return history


# =========================================================
# CUMULATIVE FEATURES
# =========================================================

def add_fighter_cumulative_features(df, history):
    """
    Calculate prior cumulative wins, losses, and draws.

    Current fight is excluded using cumsum().shift().
    """

    history = history.copy()

    history["win"] = (
        history["fighter"] == history["winner"]
    ).astype(int)

    history["draw"] = (
        history["winner"] == "Draw"
    ).astype(int)

    history["loss"] = (
        (history["win"] == 0)
        & (history["draw"] == 0)
    ).astype(int)

    result_columns = {
        "win": "prior_wins",
        "loss": "prior_losses",
        "draw": "prior_draws",
    }

    for column, feature_name in result_columns.items():

        history[feature_name] = (
            history.groupby("fighter")[column]
            .transform(
                lambda s: s.cumsum().shift(fill_value=0)
            )
        )

    feature_columns = [
        "prior_wins",
        "prior_losses",
        "prior_draws",
    ]

    return _merge_fighter_features(
        df,
        history,
        feature_columns
    )


# =========================================================
# WIN RATE FEATURES
# =========================================================

def add_rolling_win_rate_features(
    df,
    history,
    window=ROLLING_WINDOW
):
    """
    Calculate prior rolling win rates for each fighter.

    Current fight is excluded using shift(1).
    min_periods=1 allows fewer observations than the window.
    """

    history = history.copy()

    history["win"] = (
        history["fighter"] == history["winner"]
    ).astype(int)

    history = history.sort_values(
        ["fighter", "event_date", "fight_id"]
    )

    history[f"win_rate_roll_{window}"] = (
        history.groupby("fighter")["win"]
        .transform(
            lambda s: s.shift(1).rolling(
                window=window,
                min_periods=1
            ).mean()
        )
    )

    feature_columns = [
        f"win_rate_roll_{window}"
    ]

    return _merge_fighter_features(
        df,
        history,
        feature_columns
    )


# =========================================================
# STRIKING FEATURES
# =========================================================

def add_striking_rolling_features(
    df,
    history,
    window=ROLLING_WINDOW
):

    striking_columns = [
        "slpm",
        "sapm",
        "str_acc",
        "str_def",
    ]

    history = _add_rolling_features(
        history,
        striking_columns,
        window
    )

    feature_columns = [
        f"{column}_roll_{window}"
        for column in striking_columns
    ]

    return _merge_fighter_features(
        df,
        history,
        feature_columns
    )


# =========================================================
# GRAPPLING FEATURES
# =========================================================

def add_grappling_rolling_features(
    df,
    history,
    window=ROLLING_WINDOW
):

    grappling_columns = [
        "td_avg",
        "td_acc",
        "td_def",
        "sub_avg",
        "ctrl_time",
    ]

    history = _add_rolling_features(
        history,
        grappling_columns,
        window
    )

    # Prior takedown successes
    td_success = (
        history.groupby("fighter")["takedown_succ"]
        .transform(
            lambda s: s.shift(1).rolling(
                window=window,
                min_periods=1
            ).sum()
        )
    )

    # Prior takedown attempts
    td_attempts = (
        history.groupby("fighter")["takedown_att"]
        .transform(
            lambda s: s.shift(1).rolling(
                window=window,
                min_periods=1
            ).sum()
        )
    )

    # Rolling takedown success rate
    history[f"td_success_rate_roll_{window}"] = (
        td_success / (td_attempts + 1e-6)
    )

    feature_columns = [
        f"{column}_roll_{window}"
        for column in grappling_columns
    ]

    feature_columns.append(
        f"td_success_rate_roll_{window}"
    )

    return _merge_fighter_features(
        df,
        history,
        feature_columns
    )
