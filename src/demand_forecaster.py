"""
demand_forecaster.py
====================
A self-contained DemandForecaster class for retail demand prediction.

Data schema expected
--------------------
Date, Store ID, Product ID, Category, Region,
Inventory Level, Units Sold, Units Ordered,
Price, Discount, Weather Condition, Promotion,
Competitor Pricing, Seasonality, Epidemic, Demand
"""

import warnings
import logging
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    mean_absolute_percentage_error,
    r2_score,
)
from sklearn.pipeline import Pipeline

warnings.filterwarnings("ignore")


# ---------------------------------------------------------------------------
# Helper: simple voting ensemble
# ---------------------------------------------------------------------------
class _EnsembleModel(BaseEstimator, RegressorMixin):
    """Weighted average of multiple fitted regressors."""

    def __init__(self, models: list = None, weights: list = None):
        self.models = models
        self.weights = weights or ([1 / len(models)] * len(models) if models else None)

    def get_params(self, deep=True):
        """Get parameters for this estimator."""
        return {"models": self.models, "weights": self.weights}

    def set_params(self, **params):
        """Set the parameters of this estimator."""
        for key, value in params.items():
            setattr(self, key, value)
        return self

    def fit(self, X, y):
        if self.models is None:
            raise ValueError("models must be set before fitting")
        for m in self.models:
            m.fit(X, y)
        return self

    def predict(self, X):
        if self.models is None:
            raise ValueError("models must be set before predicting")
        preds = np.column_stack([m.predict(X) for m in self.models])
        return preds @ self.weights


# ---------------------------------------------------------------------------
# Main class
# ---------------------------------------------------------------------------
class DemandForecaster:
    """
    End-to-end demand forecasting pipeline.

    Parameters
    ----------
    model_type : str
        One of  'random_forest' | 'gradient_boosting' | 'ridge' | 'ensemble'
    target_col : str
        Column name to predict (default 'Demand').
    date_col : str
        Column name that holds date values (default 'Date').
    test_size : float
        Fraction of the chronologically ordered data held out for testing.
    n_splits : int
        Number of folds for TimeSeriesSplit cross-validation.
    random_state : int
        Seed for reproducibility.

    Quick-start
    -----------
    >>> fc = DemandForecaster(model_type='ensemble')
    >>> fc.load_data('sales_data.csv')
    >>> fc.train()
    >>> metrics = fc.evaluate()
    >>> fc.plot_results()
    >>> future = fc.predict_future(periods=30)
    """

    # ------------------------------------------------------------------
    # Categorical columns that will be label-encoded
    # ------------------------------------------------------------------
    _CAT_COLS = [
        "Store ID", "Product ID", "Category",
        "Region", "Weather Condition", "Seasonality",
    ]

    def __init__(
        self,
        model_type: str = "ensemble",
        target_col: str = "Demand",
        date_col: str = "Date",
        test_size: float = 0.20,
        n_splits: int = 5,
        random_state: int = 42,
    ):
        # Setup logging
        self.logger = logging.getLogger(self.__class__.__name__)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '[%(name)s - %(levelname)s] %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
        
        self.model_type = model_type
        self.target_col = target_col
        self.date_col = date_col
        self.test_size = test_size
        self.n_splits = n_splits
        self.random_state = random_state

        self.df: pd.DataFrame = None          # raw data (after load)
        self.df_feat: pd.DataFrame = None     # data with engineered features
        self.feature_names: list = []
        self.encoders: dict = {}              # LabelEncoder per cat col
        self.scaler = StandardScaler()
        self.model = None
        self.X_train = self.X_test = None
        self.y_train = self.y_test = None
        self.metrics: dict = {}
        
        self.logger.info(f"Initializing DemandForecaster with model_type='{model_type}'")

    # ------------------------------------------------------------------
    # 1. DATA LOADING
    # ------------------------------------------------------------------
    def load_data(self, path: str) -> "DemandForecaster":
        """Load and basic-validate the CSV."""
        self.logger.info(f"Loading data from: {path}")
        df = pd.read_csv(path, parse_dates=[self.date_col])
        self.logger.info(f"Raw data shape: {df.shape}")
        
        df.sort_values(self.date_col, inplace=True)
        self.logger.info("Sorted data by date")
        df.reset_index(drop=True, inplace=True)

        missing = df.isnull().sum()
        if missing.any():
            self.logger.warning(f"Missing values detected: {missing[missing > 0].to_dict()}")
            self.logger.info("Forward-filling missing values")
            df.ffill(inplace=True)
        else:
            self.logger.info("No missing values found")

        self.df = df
        date_range = f"{df[self.date_col].min().date()} → {df[self.date_col].max().date()}"
        self.logger.info(f"Data loaded: {len(df):,} rows | Date range: {date_range}")
        return self

    # ------------------------------------------------------------------
    # 2. FEATURE ENGINEERING
    # ------------------------------------------------------------------
    def _engineer_features(self) -> pd.DataFrame:
        """Return a copy of self.df with engineered features added."""
        self.logger.info("Starting feature engineering...")
        df = self.df.copy()

        # --- Date features ---
        self.logger.debug("Engineering date-based features")
        df["year"]          = df[self.date_col].dt.year
        df["month"]         = df[self.date_col].dt.month
        df["day_of_week"]   = df[self.date_col].dt.dayofweek
        df["day_of_year"]   = df[self.date_col].dt.dayofyear
        df["week_of_year"]  = df[self.date_col].dt.isocalendar().week.astype(int)
        df["quarter"]       = df[self.date_col].dt.quarter
        df["is_weekend"]    = (df["day_of_week"] >= 5).astype(int)
        df["is_month_end"]  = df[self.date_col].dt.is_month_end.astype(int)
        df["is_month_start"]= df[self.date_col].dt.is_month_start.astype(int)
        self.logger.debug("Date features created")

        # --- Sine / cosine encoding for month (cyclical) ---
        self.logger.debug("Engineering cyclical features (sine/cosine encoding)")
        df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
        df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)
        df["dow_sin"]   = np.sin(2 * np.pi * df["day_of_week"] / 7)
        df["dow_cos"]   = np.cos(2 * np.pi * df["day_of_week"] / 7)

        # --- Price features ---
        self.logger.debug("Engineering price-based features")
        df["price_discount_ratio"] = df["Discount"] / (df["Price"] + 1e-9)
        df["price_vs_competitor"]  = df["Price"] / (df["Competitor Pricing"] + 1e-9)
        df["effective_price"]      = df["Price"] * (1 - df["Discount"] / 100)

        # --- Inventory / supply features ---
        self.logger.debug("Engineering inventory-based features")
        df["inventory_to_sold"]    = df["Inventory Level"] / (df["Units Sold"] + 1)
        df["order_fulfillment"]    = df["Units Ordered"] / (df["Inventory Level"] + 1)

        # --- Lag features (per Store+Product group, time-sorted) ---
        self.logger.debug("Engineering lag features (1, 7, 14, 30 days)")
        group_key = ["Store ID", "Product ID"]
        for lag in [1, 7, 14, 30]:
            df[f"demand_lag_{lag}"] = (
                df.groupby(group_key)[self.target_col]
                  .shift(lag)
            )

        # --- Rolling statistics ---
        self.logger.debug("Engineering rolling statistics (7, 14, 30 day windows)")
        for window in [7, 14, 30]:
            rolled = (
                df.groupby(group_key)[self.target_col]
                  .transform(lambda x: x.shift(1).rolling(window, min_periods=1).mean())
            )
            df[f"demand_roll_mean_{window}"] = rolled
            rolled_std = (
                df.groupby(group_key)[self.target_col]
                  .transform(lambda x: x.shift(1).rolling(window, min_periods=1).std())
            )
            df[f"demand_roll_std_{window}"] = rolled_std.fillna(0)

        # --- Label-encode categorical columns ---
        self.logger.debug(f"Label-encoding categorical features: {self._CAT_COLS}")
        for col in self._CAT_COLS:
            if col in df.columns:
                le = LabelEncoder()
                df[col] = le.fit_transform(df[col].astype(str))
                self.encoders[col] = le

        # --- Drop NaN rows introduced by lags ---
        rows_before = len(df)
        df.dropna(inplace=True)
        df.reset_index(drop=True, inplace=True)
        rows_dropped = rows_before - len(df)
        self.logger.info(f"Feature engineering complete. Dropped {rows_dropped} NaN rows. Final shape: {df.shape}")

        return df

    # ------------------------------------------------------------------
    # 3. BUILD MODEL
    # ------------------------------------------------------------------
    def _build_model(self):
        rs = self.random_state
        if self.model_type == "random_forest":
            return RandomForestRegressor(
                n_estimators=200, max_depth=15, min_samples_leaf=5,
                n_jobs=-1, random_state=rs,
            )
        elif self.model_type == "gradient_boosting":
            return GradientBoostingRegressor(
                n_estimators=200, learning_rate=0.05,
                max_depth=5, subsample=0.8, random_state=rs,
            )
        elif self.model_type == "ridge":
            return Pipeline([
                ("scaler", StandardScaler()),
                ("ridge", Ridge(alpha=1.0)),
            ])
        elif self.model_type == "ensemble":
            rf  = RandomForestRegressor(
                n_estimators=150, max_depth=12, min_samples_leaf=5,
                n_jobs=-1, random_state=rs,
            )
            gb  = GradientBoostingRegressor(
                n_estimators=150, learning_rate=0.05,
                max_depth=5, subsample=0.8, random_state=rs,
            )
            ridge = Pipeline([
                ("scaler", StandardScaler()),
                ("ridge", Ridge(alpha=1.0)),
            ])
            return _EnsembleModel(
                models=[rf, gb, ridge],
                weights=[0.45, 0.45, 0.10],
            )
        else:
            raise ValueError(f"Unknown model_type: '{self.model_type}'")

    # ------------------------------------------------------------------
    # 4. TRAIN
    # ------------------------------------------------------------------
    def train(self) -> "DemandForecaster":
        """Engineer features, split chronologically, and fit the model."""
        self.logger.info("Starting training pipeline")
        if self.df is None:
            self.logger.error("No data loaded. Call load_data() first.")
            raise RuntimeError("Call load_data() first.")

        self.df_feat = self._engineer_features()

        # Columns that are not features
        drop_cols = [self.date_col, self.target_col]
        feature_cols = [c for c in self.df_feat.columns if c not in drop_cols]
        self.feature_names = feature_cols
        self.logger.info(f"Selected {len(feature_cols)} features for modeling")

        X = self.df_feat[feature_cols].values
        y = self.df_feat[self.target_col].values
        self.logger.info(f"Feature matrix shape: {X.shape}")

        # Chronological split
        split_idx = int(len(X) * (1 - self.test_size))
        self.X_train, self.X_test = X[:split_idx], X[split_idx:]
        self.y_train, self.y_test = y[:split_idx], y[split_idx:]
        self.logger.info(f"Chronological split: {len(self.X_train):,} train | {len(self.X_test):,} test")

        self.logger.info(f"Building {self.model_type} model")
        self.model = self._build_model()
        self.logger.info(f"Fitting model on training data")
        self.model.fit(self.X_train, self.y_train)
        self.logger.info(f"Model '{self.model_type}' successfully fitted")

        return self

    # ------------------------------------------------------------------
    # 5. EVALUATE
    # ------------------------------------------------------------------
    def evaluate(self, cv: bool = False) -> dict:
        """
        Compute test-set metrics.  Optionally run TimeSeriesSplit CV.
        """
        self.logger.info("Starting model evaluation")
        if self.model is None:
            self.logger.error("No trained model. Call train() first.")
            raise RuntimeError("Call train() first.")

        self.logger.info("Generating predictions on test set")
        y_pred = np.maximum(0, self.model.predict(self.X_test))  # clip negatives

        mae   = mean_absolute_error(self.y_test, y_pred)
        rmse  = mean_squared_error(self.y_test, y_pred) ** 0.5
        mape  = mean_absolute_percentage_error(self.y_test, y_pred) * 100
        r2    = r2_score(self.y_test, y_pred)

        self.metrics = {
            "MAE":  round(mae,  3),
            "RMSE": round(rmse, 3),
            "MAPE": round(mape, 3),
            "R2":   round(r2,   4),
        }

        self.logger.info(f"Test Metrics - MAE: {self.metrics['MAE']}, RMSE: {self.metrics['RMSE']}, MAPE: {self.metrics['MAPE']}%, R2: {self.metrics['R2']}")
        print("\n── Test-set Metrics ─────────────────────────────")
        for k, v in self.metrics.items():
            unit = "%" if k == "MAPE" else ""
            print(f"  {k:<6}: {v}{unit}")

        if cv:
            self.logger.info(f"Running {self.n_splits}-fold TimeSeriesSplit cross-validation")
            tscv = TimeSeriesSplit(n_splits=self.n_splits)
            X_all = np.vstack([self.X_train, self.X_test])
            y_all = np.concatenate([self.y_train, self.y_test])
            cv_scores = cross_val_score(
                self.model, X_all, y_all,
                cv=tscv, scoring="neg_mean_absolute_error", n_jobs=-1,
            )
            cv_mae = -cv_scores.mean()
            self.logger.info(f"Cross-validation MAE: {cv_mae:.3f} ± {(-cv_scores).std():.3f}")
            print(f"\n  CV MAE ({self.n_splits}-fold TimeSeries): {cv_mae:.3f} "
                  f"± {(-cv_scores).std():.3f}")
            self.metrics["CV_MAE"] = round(cv_mae, 3)

        print("─────────────────────────────────────────────────\n")
        return self.metrics

    # ------------------------------------------------------------------
    # 6. FEATURE IMPORTANCE
    # ------------------------------------------------------------------
    def feature_importance(self, top_n: int = 20) -> pd.DataFrame:
        """
        Return (and print) the top-N most important features.
        Works for tree-based models and ensembles containing them.
        """
        self.logger.info(f"Computing feature importance (top {top_n})")
        importances = None
        if hasattr(self.model, "feature_importances_"):
            self.logger.debug("Extracting importances from tree-based model")
            importances = self.model.feature_importances_
        elif isinstance(self.model, _EnsembleModel):
            # Average importances from tree-based sub-models
            self.logger.debug("Averaging importances from ensemble sub-models")
            parts = []
            for m in self.model.models:
                base = m["ridge"] if isinstance(m, Pipeline) else m
                if hasattr(base, "feature_importances_"):
                    parts.append(base.feature_importances_)
            if parts:
                importances = np.mean(parts, axis=0)

        if importances is None:
            self.logger.warning("Feature importance not available for this model type")
            print("[feature_importance] Not available for this model type.")
            return pd.DataFrame()

        fi = (
            pd.DataFrame({"feature": self.feature_names, "importance": importances})
            .sort_values("importance", ascending=False)
            .head(top_n)
            .reset_index(drop=True)
        )
        print(f"\nTop-{top_n} Feature Importances:")
        print(fi.to_string(index=False))
        return fi

    # ------------------------------------------------------------------
    # 7. PLOT RESULTS
    # ------------------------------------------------------------------
    def plot_results(self, save_path: str = None):
        """
        Plot four panels:
          1. Actual vs Predicted on the test set
          2. Residual distribution
          3. Feature importance bar chart
          4. Rolling MAE over time
        """
        self.logger.info("Generating visualization plots")
        if self.model is None:
            self.logger.error("No trained model. Call train() first.")
            raise RuntimeError("Call train() first.")

        y_pred = np.maximum(0, self.model.predict(self.X_test))
        dates_test = self.df_feat[self.date_col].values[-len(self.y_test):]
        residuals = self.y_test - y_pred

        fi = self.feature_importance(top_n=15)

        fig, axes = plt.subplots(2, 2, figsize=(18, 12))
        fig.suptitle(f"Demand Forecaster — {self.model_type.replace('_', ' ').title()}",
                     fontsize=16, fontweight="bold")

        # --- Panel 1: Actual vs Predicted ---
        ax = axes[0, 0]
        ax.plot(dates_test, self.y_test, label="Actual",    alpha=0.7, linewidth=1)
        ax.plot(dates_test, y_pred,      label="Predicted", alpha=0.7, linewidth=1, linestyle="--")
        ax.set_title("Actual vs Predicted Demand (Test Set)")
        ax.set_xlabel("Date")
        ax.set_ylabel("Demand")
        ax.legend()
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right")

        # --- Panel 2: Residual distribution ---
        ax = axes[0, 1]
        ax.hist(residuals, bins=60, color="steelblue", edgecolor="white", alpha=0.85)
        ax.axvline(0, color="red", linestyle="--", linewidth=1.5)
        ax.set_title("Residual Distribution (Actual − Predicted)")
        ax.set_xlabel("Residual")
        ax.set_ylabel("Count")
        stats_txt = (f"Mean: {residuals.mean():.1f}\n"
                     f"Std : {residuals.std():.1f}")
        ax.text(0.98, 0.95, stats_txt, transform=ax.transAxes,
                ha="right", va="top", fontsize=9,
                bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))

        # --- Panel 3: Feature importance ---
        ax = axes[1, 0]
        if not fi.empty:
            ax.barh(fi["feature"][::-1], fi["importance"][::-1], color="teal")
            ax.set_title("Top-15 Feature Importances")
            ax.set_xlabel("Importance")
        else:
            ax.text(0.5, 0.5, "Not available", ha="center", va="center")
            ax.set_title("Feature Importances")

        # --- Panel 4: Rolling MAE ---
        ax = axes[1, 1]
        abs_err = np.abs(residuals)
        roll_mae = pd.Series(abs_err).rolling(window=50, min_periods=1).mean().values
        ax.plot(dates_test, roll_mae, color="darkorange", linewidth=1.5)
        ax.set_title("Rolling MAE Over Test Period (window=50)")
        ax.set_xlabel("Date")
        ax.set_ylabel("Rolling MAE")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right")

        plt.tight_layout()

        out = save_path or "demand_forecast_results.png"
        plt.savefig(out, dpi=150, bbox_inches="tight")
        plt.close()
        self.logger.info(f"Plots saved to: {out}")
        print(f"[plot_results] Saved → {out}")

    # ------------------------------------------------------------------
    # 8. PREDICT FUTURE
    # ------------------------------------------------------------------
    def predict_future(
        self,
        periods: int = 30,
        store_id: str = "S001",
        product_id: str = "P0001",
    ) -> pd.DataFrame:
        """
        Generate demand predictions for the next `periods` days for a
        given store/product pair by extrapolating from the last known row.

        Returns a DataFrame with columns [date, predicted_demand].
        """
        self.logger.info(f"Generating {periods}-day forecast for Store={store_id}, Product={product_id}")
        if self.model is None:
            self.logger.error("No trained model. Call train() first.")
            raise RuntimeError("Call train() first.")

        # Grab the last known engineered row for this store/product
        self.logger.debug(f"Encoding store and product identifiers")
        key_enc_store   = self.encoders["Store ID"].transform([store_id])[0]
        key_enc_product = self.encoders["Product ID"].transform([product_id])[0]

        mask = (
            (self.df_feat["Store ID"]   == key_enc_store) &
            (self.df_feat["Product ID"] == key_enc_product)
        )
        subset = self.df_feat[mask].tail(1)
        if subset.empty:
            self.logger.error(f"No data found for Store={store_id}, Product={product_id}")
            raise ValueError(f"No data found for Store={store_id}, Product={product_id}")
        
        self.logger.debug(f"Found {len(self.df_feat[mask]):,} historical records for this store-product")

        last_date   = subset[self.date_col].values[0]
        last_demand = subset[self.target_col].values[0]

        # Build future rows by rolling the template
        future_rows = []
        rolling_demands = list(
            self.df_feat[mask][self.target_col].values[-30:]
        )

        template = subset[self.feature_names].values[0].copy()
        feat_idx = {f: i for i, f in enumerate(self.feature_names)}

        future_dates   = []
        future_demands = []

        current_date   = pd.Timestamp(last_date) + pd.Timedelta(days=1)
        prev_demand    = last_demand

        for step in range(periods):
            row = template.copy()

            # Update date features
            row[feat_idx["year"]]           = current_date.year
            row[feat_idx["month"]]          = current_date.month
            row[feat_idx["day_of_week"]]    = current_date.dayofweek
            row[feat_idx["day_of_year"]]    = current_date.dayofyear
            row[feat_idx["week_of_year"]]   = current_date.isocalendar()[1]
            row[feat_idx["quarter"]]        = current_date.quarter
            row[feat_idx["is_weekend"]]     = int(current_date.dayofweek >= 5)
            row[feat_idx["is_month_end"]]   = int(current_date.is_month_end)
            row[feat_idx["is_month_start"]] = int(current_date.is_month_start)
            row[feat_idx["month_sin"]]      = np.sin(2 * np.pi * current_date.month / 12)
            row[feat_idx["month_cos"]]      = np.cos(2 * np.pi * current_date.month / 12)
            row[feat_idx["dow_sin"]]        = np.sin(2 * np.pi * current_date.dayofweek / 7)
            row[feat_idx["dow_cos"]]        = np.cos(2 * np.pi * current_date.dayofweek / 7)

            # Update lag features using rolling buffer
            for lag, col in [(1, "demand_lag_1"), (7, "demand_lag_7"),
                             (14, "demand_lag_14"), (30, "demand_lag_30")]:
                if len(rolling_demands) >= lag:
                    row[feat_idx[col]] = rolling_demands[-lag]

            # Rolling stats
            for window, mean_col, std_col in [
                (7,  "demand_roll_mean_7",  "demand_roll_std_7"),
                (14, "demand_roll_mean_14", "demand_roll_std_14"),
                (30, "demand_roll_mean_30", "demand_roll_std_30"),
            ]:
                window_vals = rolling_demands[-window:]
                row[feat_idx[mean_col]] = np.mean(window_vals) if window_vals else prev_demand
                row[feat_idx[std_col]]  = np.std(window_vals)  if len(window_vals) > 1 else 0

            pred = max(0, self.model.predict(row.reshape(1, -1))[0])
            future_dates.append(current_date)
            future_demands.append(round(pred, 1))

            rolling_demands.append(pred)
            prev_demand  = pred
            current_date = current_date + pd.Timedelta(days=1)

        result = pd.DataFrame({
            "date": future_dates,
            "predicted_demand": future_demands,
        })
        avg_forecast = np.mean(future_demands)
        self.logger.info(f"Generated {periods}-day forecast. Average predicted demand: {avg_forecast:.1f}")
        print(f"[predict_future] {periods}-day forecast for "
              f"Store={store_id}, Product={product_id}:")
        print(result.to_string(index=False))
        return result

    # ------------------------------------------------------------------
    # 9. SEGMENT ANALYSIS
    # ------------------------------------------------------------------
    def segment_analysis(self) -> pd.DataFrame:
        """
        Compute per-Category mean actual vs. predicted demand on the test set.
        """
        self.logger.info("Starting segment analysis by category")
        if self.model is None:
            self.logger.error("No trained model. Call train() first.")
            raise RuntimeError("Call train() first.")

        self.logger.debug("Generating predictions on test set")
        test_df = self.df_feat.iloc[-len(self.y_test):].copy()
        test_df["predicted"] = np.maximum(0, self.model.predict(self.X_test))

        # Decode category back to string
        cat_enc = test_df["Category"].values
        cat_labels = self.encoders["Category"].inverse_transform(cat_enc)
        test_df["Category_label"] = cat_labels

        summary = (
            test_df.groupby("Category_label")
            .agg(
                actual_mean   =(self.target_col, "mean"),
                predicted_mean=("predicted",     "mean"),
                mae           =(self.target_col, lambda x: mean_absolute_error(
                                    x, test_df.loc[x.index, "predicted"])),
                count         =(self.target_col, "count"),
            )
            .round(2)
            .reset_index()
        )
        self.logger.info(f"Segment analysis complete: {len(summary)} categories analyzed")
        print("\n── Segment Analysis (by Category) ──────────────")
        print(summary.to_string(index=False))
        print("─────────────────────────────────────────────────\n")
        return summary

    # ------------------------------------------------------------------
    # REPR
    # ------------------------------------------------------------------
    def __repr__(self):
        trained = self.model is not None
        return (
            f"DemandForecaster(model_type='{self.model_type}', "
            f"trained={trained}, metrics={self.metrics})"
        )


# ---------------------------------------------------------------------------
# Demo / smoke-test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    fc = DemandForecaster(model_type="ensemble")
    fc.load_data("sales_data/sales_data.csv")
    fc.train()
    fc.evaluate()
    fc.feature_importance(top_n=15)
    fc.segment_analysis()
    fc.plot_results()
    fc.predict_future(periods=30, store_id="S001", product_id="P0001")
