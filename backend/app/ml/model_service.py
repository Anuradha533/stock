from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBClassifier

from app.core.config import settings


FEATURE_COLUMNS = [
    "return_1d",
    "return_7d",
    "volatility_14d",
    "ma_20",
    "ma_50",
    "rsi",
    "volume_spike_pct",
    "news_sentiment_avg",
    "cpi_delta",
    "interest_rate_delta",
]


@dataclass
class ModelArtifact:
    model_type: str
    trained_at: str
    auc: float
    feature_columns: list[str]
    feature_importance: dict[str, float]


class ModelService:
    def __init__(self) -> None:
        self.model_path = Path(settings.model_path)
        self.model_path.parent.mkdir(parents=True, exist_ok=True)

    def train(self, feature_df: pd.DataFrame) -> ModelArtifact:
        df = feature_df.dropna(subset=FEATURE_COLUMNS + ["target_up_7d"]).copy()
        if len(df) < 80:
            raise ValueError("Not enough training rows. Need at least 80 clean samples.")

        df = df.sort_values(["date", "ticker_id"])
        X = df[FEATURE_COLUMNS].astype(float)
        y = df["target_up_7d"].astype(int)

        models = {
            "logistic_regression": LogisticRegression(max_iter=1000),
            "xgboost": XGBClassifier(
                n_estimators=250,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.9,
                colsample_bytree=0.9,
                eval_metric="logloss",
                random_state=42,
            ),
        }

        best_name = ""
        best_auc = -1.0
        best_model = None

        splitter = TimeSeriesSplit(n_splits=5)
        for name, model in models.items():
            aucs = []
            for train_idx, test_idx in splitter.split(X):
                X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
                y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
                if y_test.nunique() < 2 or y_train.nunique() < 2:
                    continue
                model.fit(X_train, y_train)
                preds = model.predict_proba(X_test)[:, 1]
                aucs.append(roc_auc_score(y_test, preds))

            auc = float(np.mean(aucs)) if aucs else -1.0
            if auc > best_auc:
                best_auc = auc
                best_model = model
                best_name = name

        if best_model is None:
            raise ValueError("Unable to fit model with current data.")

        best_model.fit(X, y)
        if hasattr(best_model, "feature_importances_"):
            raw_imp = best_model.feature_importances_
        else:
            raw_imp = np.abs(best_model.coef_[0])

        imp = {
            col: float(score)
            for col, score in sorted(zip(FEATURE_COLUMNS, raw_imp, strict=True), key=lambda x: x[1], reverse=True)
        }

        artifact = ModelArtifact(
            model_type=best_name,
            trained_at=datetime.utcnow().isoformat(),
            auc=best_auc,
            feature_columns=FEATURE_COLUMNS,
            feature_importance=imp,
        )

        payload = {"model": best_model, "artifact": artifact}
        joblib.dump(payload, self.model_path)
        return artifact

    def load(self):
        if not self.model_path.exists():
            return None
        return joblib.load(self.model_path)

    def predict(self, row: pd.Series) -> tuple[float, float, str, dict[str, float]]:
        payload = self.load()
        if not payload:
            raise FileNotFoundError("No model artifact found. Run training first.")

        model = payload["model"]
        artifact: ModelArtifact = payload["artifact"]

        X = pd.DataFrame([row[artifact.feature_columns].astype(float).to_dict()])
        prob = float(model.predict_proba(X)[0, 1])
        confidence = float(max(prob, 1 - prob))
        model_version = f"{artifact.model_type}:{artifact.trained_at}"
        return prob, confidence, model_version, artifact.feature_importance
