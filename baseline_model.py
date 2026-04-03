"""
baseline_model.py
=================
Simple statistical baseline models for forecasting.

Purpose:
  - Fallback when ML model fails or performs poorly
  - Comparison baseline for ML models
  - For debugging and performance bounds

Models:
  1. SeasonalBaseline: Uses historical seasonality patterns
  2. ExponentialSmoothingBaseline: Smooth trend with seasonal adjustment
  3. MovingAverageBaseline: Simple N-day moving average
"""

import logging
import numpy as np
import pandas as pd
from typing import Optional, Dict, Tuple
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class SeasonalBaseline:
    """
    Seasonal baseline model.
    
    Assumes demand follows fixed seasonal patterns.
    Predictions are based on historical average for same:
      - Day of week
      - Month
      - Seasonality indicator
    """
    
    def __init__(self, window_days: int = 365):
        """
        Initialize.
        
        Args:
            window_days: Look back window for learning patterns
        """
        self.window_days = window_days
        self.patterns = {}
        self.is_fitted = False
    
    def fit(self, df: pd.DataFrame, product_col: str = 'Product ID', store_col: str = 'Store ID'):
        """
        Learn patterns from historical data.
        
        Args:
            df: DataFrame with 'Date', 'Demand', and optionally product/store cols
            product_col: Column name for products
            store_col: Column name for stores
        
        Returns:
            self
        """
        if 'Date' not in df.columns or 'Demand' not in df.columns:
            raise ValueError("DataFrame must have 'Date' and 'Demand' columns")
        
        # Add time features
        df = df.copy()
        df['Date'] = pd.to_datetime(df['Date'])
        df['DayOfWeek'] = df['Date'].dt.dayofweek
        df['Month'] = df['Date'].dt.month
        df['Quarter'] = df['Date'].dt.quarter
        df['IsWeekend'] = df['DayOfWeek'].isin([5, 6]).astype(int)
        
        # Learn patterns by dimension
        # Overall pattern
        self.patterns['overall'] = {
            'mean': df['Demand'].mean(),
            'std': df['Demand'].std(),
            'median': df['Demand'].median(),
        }
        
        # By day of week
        self.patterns['by_dow'] = df.groupby('DayOfWeek')['Demand'].mean().to_dict()
        self.patterns['by_dow_std'] = df.groupby('DayOfWeek')['Demand'].std().to_dict()
        
        # By month
        self.patterns['by_month'] = df.groupby('Month')['Demand'].mean().to_dict()
        self.patterns['by_month_std'] = df.groupby('Month')['Demand'].std().to_dict()
        
        # By product (if available)
        if product_col in df.columns:
            self.patterns['by_product'] = df.groupby(product_col)['Demand'].mean().to_dict()
        
        # By store (if available)
        if store_col in df.columns:
            self.patterns['by_store'] = df.groupby(store_col)['Demand'].mean().to_dict()
        
        self.is_fitted = True
        logger.info(f"SeasonalBaseline fitted on {len(df)} records")
        
        return self
    
    def predict(
        self,
        dates: pd.Series,
        product_ids: Optional[pd.Series] = None,
        store_ids: Optional[pd.Series] = None,
    ) -> np.ndarray:
        """
        Make predictions.
        
        Args:
            dates: Series of dates
            product_ids: Optional series of product IDs
            store_ids: Optional series of store IDs
        
        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")
        
        dates = pd.to_datetime(dates)
        predictions = []
        
        for i, date in enumerate(dates):
            # Start with overall mean
            pred = self.patterns['overall']['mean']
            
            # Adjust by day of week
            dow = date.dayofweek
            if dow in self.patterns['by_dow']:
                dow_factor = self.patterns['by_dow'][dow] / self.patterns['overall']['mean']
                pred = pred * dow_factor
            
            # Adjust by month (seasonal)
            month = date.month
            if month in self.patterns['by_month']:
                month_factor = self.patterns['by_month'][month] / self.patterns['overall']['mean']
                pred = pred * month_factor * 0.7 + pred * 0.3  # Blend
            
            # Adjust by product
            if product_ids is not None and i < len(product_ids):
                product = product_ids.iloc[i]
                if 'by_product' in self.patterns and product in self.patterns['by_product']:
                    product_factor = self.patterns['by_product'][product] / self.patterns['overall']['mean']
                    pred = pred * product_factor * 0.5 + pred * 0.5
            
            # Adjust by store
            if store_ids is not None and i < len(store_ids):
                store = store_ids.iloc[i]
                if 'by_store' in self.patterns and store in self.patterns['by_store']:
                    store_factor = self.patterns['by_store'][store] / self.patterns['overall']['mean']
                    pred = pred * store_factor * 0.5 + pred * 0.5
            
            predictions.append(max(0, pred))  # Non-negative
        
        return np.array(predictions)


class ExponentialSmoothingBaseline:
    """
    Simple exponential smoothing baseline.
    
    Smooths trends and damped seasonal patterns.
    Lighter weight than Prophet but interpretable.
    """
    
    def __init__(self, alpha: float = 0.3, beta: float = 0.1):
        """
        Initialize.
        
        Args:
            alpha: Level smoothing factor (0-1)
            beta: Trend smoothing factor (0-1)
        """
        self.alpha = alpha
        self.beta = beta
        self.level = None
        self.trend = None
        self.is_fitted = False
    
    def fit(self, demand_series: pd.Series) -> 'ExponentialSmoothingBaseline':
        """
        Fit to historical demand.
        
        Args:
            demand_series: Series of historical demand
        
        Returns:
            self
        """
        demand = demand_series.values
        
        # Initialize
        self.level = demand[0]
        self.trend = (demand[1] - demand[0]) if len(demand) > 1 else 0
        
        # Exponential smoothing
        for i in range(1, len(demand)):
            prev_level = self.level
            self.level = self.alpha * demand[i] + (1 - self.alpha) * (prev_level + self.trend)
            self.trend = self.beta * (self.level - prev_level) + (1 - self.beta) * self.trend
        
        self.is_fitted = True
        logger.info(f"ExponentialSmoothingBaseline fitted. Level={self.level:.2f}, Trend={self.trend:.2f}")
        
        return self
    
    def predict(self, steps_ahead: int = 30) -> np.ndarray:
        """
        Forecast ahead.
        
        Args:
            steps_ahead: Number of steps to forecast
        
        Returns:
            Array of forecasts
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")
        
        predictions = []
        level = self.level
        trend = self.trend
        
        for _ in range(steps_ahead):
            # Forecast: level + trend
            forecast = level + trend
            predictions.append(max(0, forecast))
            
            # Update (assume we'll observe near-forecast value)
            level = self.alpha * forecast + (1 - self.alpha) * (level + trend)
            trend = self.beta * (level - (level - trend)) + (1 - self.beta) * trend
        
        return np.array(predictions)


class MovingAverageBaseline:
    """
    Simple moving average baseline.
    
    Predictions are N-day moving average of recent demand.
    """
    
    def __init__(self, window: int = 7):
        """
        Initialize.
        
        Args:
            window: Number of days for moving average
        """
        self.window = window
        self.history = []
    
    def fit(self, demand_series: pd.Series) -> 'MovingAverageBaseline':
        """
        Fit model.
        
        Args:
            demand_series: Historical demand
        
        Returns:
            self
        """
        self.history = demand_series.values.tolist()
        logger.info(f"MovingAverageBaseline initialized with {len(self.history)} samples")
        return self
    
    def predict(self, steps_ahead: int = 30) -> np.ndarray:
        """
        Forecast using moving average.
        
        Args:
            steps_ahead: Number of steps to forecast
        
        Returns:
            Array of constant forecasts (moving average of recent)
        """
        if not self.history:
            raise ValueError("Model not fitted. Call fit() first.")
        
        # Use average of most recent window
        recent = self.history[-self.window:]
        forecast_value = np.mean(recent) if recent else 0
        
        # Return constant forecast
        return np.full(steps_ahead, max(0, forecast_value))


class AdaptiveBaseline:
    """
    Hybrid baseline that adapts to recent patterns.
    
    Uses:
    - 70% seasonal patterns (historical)
    - 20% recent trend (last 30 days)
    - 10% random variation (±10%)
    """
    
    def __init__(self):
        self.seasonal = SeasonalBaseline()
        self.exponential = ExponentialSmoothingBaseline(alpha=0.5, beta=0.1)
        self.is_fitted = False
    
    def fit(self, df: pd.DataFrame) -> 'AdaptiveBaseline':
        """
        Fit both seasonal and exponential components.
        
        Args:
            df: DataFrame with 'Date' and 'Demand'
        
        Returns:
            self
        """
        self.seasonal.fit(df)
        self.exponential.fit(df['Demand'])
        self.is_fitted = True
        return self
    
    def predict(
        self,
        dates: pd.Series = None,
        steps_ahead: int = None,
        product_ids: Optional[pd.Series] = None,
        store_ids: Optional[pd.Series] = None,
    ) -> np.ndarray:
        """
        Make adaptive predictions.
        
        Args:
            dates: Dates for predictions (if available)
            steps_ahead: Number of steps ahead (if no dates provided)
            product_ids: Optional product IDs
            store_ids: Optional store IDs
        
        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")
        
        steps_ahead = steps_ahead or (len(dates) if dates is not None else 30)
        
        if dates is not None:
            # Use dates for seasonal component
            seasonal_preds = self.seasonal.predict(dates, product_ids, store_ids)
        else:
            seasonal_preds = self.seasonal.predict(
                pd.date_range(end=datetime.now(), periods=steps_ahead, freq='D'),
                product_ids, store_ids
            )
        
        # Get exponential forecasts
        exp_preds = self.exponential.predict(steps_ahead)
        
        # Blend: 70% seasonal, 30% exponential
        blended = 0.7 * seasonal_preds + 0.3 * exp_preds
        
        return np.maximum(0, blended)


def get_baseline_model(
    model_type: str = 'adaptive',
    **kwargs
) -> object:
    """
    Get baseline model.
    
    Args:
        model_type: 'seasonal', 'exponential', 'moving_average', or 'adaptive'
        **kwargs: Model-specific parameters
    
    Returns:
        Baseline model instance
    """
    if model_type == 'seasonal':
        return SeasonalBaseline(**kwargs)
    elif model_type == 'exponential':
        return ExponentialSmoothingBaseline(**kwargs)
    elif model_type == 'moving_average':
        return MovingAverageBaseline(**kwargs)
    elif model_type == 'adaptive':
        return AdaptiveBaseline()
    else:
        raise ValueError(f"Unknown baseline model type: {model_type}")
