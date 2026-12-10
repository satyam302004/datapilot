"""
Model Pipeline — leak-safe preprocessing wrapped together with the estimator.

Imputation, categorical encoding, and scaling are fit only on the training
fold (inside sklearn's Pipeline, so cross_val_score and RandomizedSearchCV
refit them per-fold too), never on the full dataset. The persisted "model"
is the whole Pipeline, so prediction call sites just hand it raw feature
columns and don't need to carry scalers/encoders separately.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import LabelEncoder, StandardScaler


class TabularPreprocessor(BaseEstimator, TransformerMixin):
    """Imputes, label-encodes categoricals, and scales numerics.

    Keeps the original column order and count so callers can zip feature
    names to outputs (coefficients, importances, SHAP values) positionally,
    exactly as they did before preprocessing moved into the pipeline.
    """

    def fit(self, X, y=None):
        X = pd.DataFrame(X)
        self.columns_ = list(X.columns)
        self.numeric_cols_ = list(X.select_dtypes(include=[np.number]).columns)
        self.categorical_cols_ = [c for c in self.columns_ if c not in self.numeric_cols_]

        self.medians_ = X[self.numeric_cols_].median() if self.numeric_cols_ else pd.Series(dtype=float)
        self.modes_ = {}
        self.encoders_ = {}
        for col in self.categorical_cols_:
            mode = X[col].mode()
            fill_value = mode.iloc[0] if len(mode) > 0 else "Unknown"
            self.modes_[col] = fill_value
            filled = X[col].fillna(fill_value).astype(str)
            le = LabelEncoder()
            le.fit(filled)
            self.encoders_[col] = le

        if self.numeric_cols_:
            self.scaler_ = StandardScaler()
            self.scaler_.fit(X[self.numeric_cols_].fillna(self.medians_))
        else:
            self.scaler_ = None
        return self

    def transform(self, X):
        X = pd.DataFrame(X, columns=self.columns_).copy()
        for col in self.categorical_cols_:
            filled = X[col].fillna(self.modes_[col]).astype(str)
            le = self.encoders_[col]
            known = set(le.classes_)
            X[col] = filled.apply(lambda v: int(le.transform([v])[0]) if v in known else -1)
        if self.numeric_cols_:
            X[self.numeric_cols_] = X[self.numeric_cols_].fillna(self.medians_)
            X[self.numeric_cols_] = self.scaler_.transform(X[self.numeric_cols_])
        return X[self.columns_].values


def unwrap_pipeline(model):
    """(estimator, preprocessor) — preprocessor is None for a bare model."""
    named_steps = getattr(model, "named_steps", None)
    if named_steps and "model" in named_steps:
        return named_steps["model"], named_steps.get("preprocess")
    return model, None


def transform_features(model, X: pd.DataFrame) -> pd.DataFrame:
    """X re-expressed in the space the model actually trained on, for
    SHAP/explainability — a no-op when `model` isn't a Pipeline."""
    _, preprocess = unwrap_pipeline(model)
    if preprocess is None:
        return X
    transformed = preprocess.transform(X)
    return pd.DataFrame(transformed, columns=list(X.columns), index=X.index)
