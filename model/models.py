
import numpy as np

from catboost import CatBoostClassifier
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

from features import (
    LINEAR_FEATURES,
    TREE_FEATURES
)


# =========================
# GENERIC PIPELINE BUILDER
# =========================

def build_pipeline(model, use_scaler=True):

    steps = [
        (
            "imputer",
            SimpleImputer(strategy="median")
        )
    ]

    if use_scaler:
        steps.append(
            (
                "scaler",
                StandardScaler()
            )
        )

    steps.append(
        (
            "model",
            clone(model)
        )
    )

    return Pipeline(steps)


# =========================
# GENERIC MODEL RUNNER
# =========================

def run_model(
    train_df,
    test_df,
    features,
    target,
    model,
    use_scaler=True
):

    # TRAIN DATA

    X_train = train_df[features]
    y_train = train_df[target]

    # TEST DATA

    X_test = test_df[features]
    y_test = test_df[target]

    # PIPELINE

    pipeline = build_pipeline(
        model,
        use_scaler
    )

    # TRAIN

    pipeline.fit(
        X_train,
        y_train
    )

    # PREDICTIONS

    preds = pipeline.predict(
        X_test
    )

    probs = pipeline.predict_proba(
        X_test
    )[:, 1]

    # ACCURACY

    acc = accuracy_score(
        y_test,
        preds
    )

    return (
        pipeline,
        acc,
        preds,
        probs,
        y_test
    )


# =========================
# MODEL DEFINITIONS
# =========================

def get_base_models(scale_pos_weight=1):

    return {

        "logistic": (
            LogisticRegression(
                C=0.001,
                class_weight="balanced",
                max_iter=1000,
                random_state=42
            ),
            LINEAR_FEATURES,
            True
        ),

        "random_forest": (
            RandomForestClassifier(
                n_estimators=500,
                max_depth=4,
                min_samples_leaf=10,
                min_samples_split=20,
                max_features="sqrt",
                class_weight="balanced",
                random_state=42,
                n_jobs=-1
            ),
            TREE_FEATURES,
            False
        ),

        "xgboost": (
            XGBClassifier(
                n_estimators=500,
                learning_rate=0.05,
                max_depth=4,
                subsample=0.8,
                colsample_bytree=0.8,
                reg_alpha=0.1,
                reg_lambda=1.0,
                min_child_weight=5,
                gamma=0.1,
                random_state=42,
                eval_metric="logloss",
                scale_pos_weight=scale_pos_weight
            ),
            TREE_FEATURES,
            False
        ),

        "catboost": (
            CatBoostClassifier(
                iterations=500,
                learning_rate=0.05,
                depth=6,
                random_state=42,
                verbose=False
            ),
            TREE_FEATURES,
            False
        ),

        "lightgbm": (
            LGBMClassifier(
                n_estimators=500,
                learning_rate=0.05,
                num_leaves=31,
                max_depth=-1,
                min_child_samples=20,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                n_jobs=-1,
                objective="binary"
            ),
            TREE_FEATURES,
            False
        )
    }


# =========================
# INDIVIDUAL MODELS
# =========================

def run_logistic_regression(
    train_df,
    test_df,
    features,
    target
):

    return run_model(
        train_df,
        test_df,
        features,
        target,

        LogisticRegression(
            C=0.001,
            class_weight="balanced",
            max_iter=1000,
            random_state=42,
            penalty = "l2"
            
        ),

        use_scaler=True
    )


def run_xgboost(
    train_df,
    test_df,
    features,
    target,
    scale_pos_weight=1
):

    return run_model(
        train_df,
        test_df,
        features,
        target,

        XGBClassifier(
            n_estimators=500,
            learning_rate=0.05,
            max_depth=4,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            min_child_weight=5,
            gamma=0.1,
            random_state=42,
            eval_metric="logloss",
            scale_pos_weight=scale_pos_weight
        ),

        use_scaler=False
    )


def run_random_forest(
    train_df,
    test_df,
    features,
    target
):

    return run_model(
        train_df,
        test_df,
        features,
        target,

        RandomForestClassifier(
            n_estimators=500,
            max_depth=4,
            min_samples_leaf=0.005,
            min_samples_split=0.01,
            max_features="sqrt",
            class_weight="balanced",
            random_state=42,
            n_jobs=-1
        ),

        use_scaler=False
    )


def run_catboost(
    train_df,
    test_df,
    features,
    target
):

    return run_model(
        train_df,
        test_df,
        features,
        target,

        CatBoostClassifier(
            iterations=500,
            learning_rate=0.05,
            depth=6,
            random_state=42,
            verbose=False
        ),

        use_scaler=False
    )

def run_lightgbm(
    train_df,
    test_df,
    features,
    target,
    scale_pos_weight=1
):

    return run_model(
        train_df,
        test_df,
        features,
        target,

        LGBMClassifier(
            n_estimators=500,
            learning_rate=0.05,
            max_depth=4,
            num_leaves=15,
            min_child_samples=20,
            subsample=0.8,
            subsample_freq=1,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=42,
            scale_pos_weight=scale_pos_weight,
            verbosity=-1,
            n_jobs=-1
        ),

        use_scaler=False
    )


# =========================
# ENSEMBLE: SOFT VOTING
# =========================

def run_voting(
    train_df,
    test_df,
    target,
    scale_pos_weight=1
):

    base_models = get_base_models(
        scale_pos_weight
    )

    test_predictions = []
    fitted_models = {}

    # TRAIN BASE MODELS

    for name, (model, features, use_scaler) in base_models.items():

        pipeline = build_pipeline(
            model,
            use_scaler
        )

        pipeline.fit(
            train_df[features],
            train_df[target]
        )

        fitted_models[name] = pipeline

        # PREDICT PROBABILITIES

        probabilities = pipeline.predict_proba(
            test_df[features]
        )[:, 1]

        test_predictions.append(
            probabilities
        )

    # AVERAGE PROBABILITIES

    ensemble_probs = np.mean(
        test_predictions,
        axis=0
    )

    # CLASSIFICATION

    ensemble_preds = (
        ensemble_probs >= 0.5
    ).astype(int)

    # EVALUATION

    y_test = test_df[target]

    acc = accuracy_score(
        y_test,
        ensemble_preds
    )

    return (
        fitted_models,
        acc,
        ensemble_preds,
        ensemble_probs,
        y_test
    )


# =========================
# ENSEMBLE: STACKING
# =========================

def run_stacking(
    train_df,
    test_df,
    target,
    n_splits=5,
    scale_pos_weight=1
):

    # =========================
    # BASE MODELS
    # =========================

    base_models = get_base_models(
        scale_pos_weight
    )

    model_names = list(
        base_models.keys()
    )

    # =========================
    # CHRONOLOGICAL OOF
    # PREDICTIONS
    # =========================

    oof_predictions = np.full(
        (len(train_df), len(model_names)),
        np.nan
    )

    tscv = TimeSeriesSplit(
        n_splits=n_splits
    )

    for train_idx, valid_idx in tscv.split(train_df):

        fold_train = train_df.iloc[train_idx]
        fold_valid = train_df.iloc[valid_idx]

        for model_idx, name in enumerate(model_names):

            model, features, use_scaler = base_models[name]

            pipeline = build_pipeline(
                model,
                use_scaler
            )

            pipeline.fit(
                fold_train[features],
                fold_train[target]
            )

            probabilities = pipeline.predict_proba(
                fold_valid[features]
            )[:, 1]

            oof_predictions[
                valid_idx,
                model_idx
            ] = probabilities

    # =========================
    # META TRAINING DATA
    # =========================

    valid_mask = ~np.isnan(
        oof_predictions
    ).any(axis=1)

    meta_X_train = oof_predictions[
        valid_mask
    ]

    meta_y_train = train_df[target].iloc[
        np.flatnonzero(valid_mask)
    ]

    # =========================
    # META MODEL
    # =========================

    meta_model = LogisticRegression(
        max_iter=1000,
        random_state=42
    )

    meta_model.fit(
        meta_X_train,
        meta_y_train
    )

    # =========================
    # RETRAIN BASE MODELS
    # =========================

    fitted_models = {}
    test_predictions = []

    for name, (model, features, use_scaler) in base_models.items():

        pipeline = build_pipeline(
            model,
            use_scaler
        )

        pipeline.fit(
            train_df[features],
            train_df[target]
        )

        fitted_models[name] = pipeline

        probabilities = pipeline.predict_proba(
            test_df[features]
        )[:, 1]

        test_predictions.append(
            probabilities
        )

    # =========================
    # META TEST DATA
    # =========================

    meta_X_test = np.column_stack(
        test_predictions
    )

    # =========================
    # FINAL PREDICTIONS
    # =========================

    preds = meta_model.predict(
        meta_X_test
    )

    probs = meta_model.predict_proba(
        meta_X_test
    )[:, 1]

    # =========================
    # EVALUATION
    # =========================

    y_test = test_df[target]

    acc = accuracy_score(
        y_test,
        preds
    )

    return (
        {
            "base_models": fitted_models,
            "meta_model": meta_model
        },
        acc,
        preds,
        probs,
        y_test
    )
