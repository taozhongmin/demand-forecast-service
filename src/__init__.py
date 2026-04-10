"""
Demand Forecasting Engine - Core Modules

Core components:
- demand_forecaster: Main ML forecasting engine
- data_validator: Data quality validation
- metrics_tracker: Performance metrics tracking
- ab_testing: A/B testing framework
- baseline_model: Statistical baseline models
- model_manager: Model versioning and management
- dashboard_exporter: Dashboard data export
- data_simulator: Synthetic data generation
- slack_alerts: Slack notifications
"""

__version__ = "2.0"
__author__ = "Demand Forecast Team"

from .demand_forecaster import DemandForecaster
from .data_validator import validate_training_data, DataValidator
from .metrics_tracker import MetricsTracker
from .baseline_model import get_baseline_model, SeasonalBaseline, ExponentialSmoothingBaseline, MovingAverageBaseline, AdaptiveBaseline
from .model_manager import ModelRegistry, ModelMonitor
from .dashboard_exporter import DashboardExporter
from .data_simulator import MonthlyDataSimulator
from .ab_testing import ABTest

__all__ = [
    "DemandForecaster",
    "DataValidator",
    "validate_training_data",
    "MetricsTracker",
    "SeasonalBaseline",
    "ExponentialSmoothingBaseline",
    "MovingAverageBaseline",
    "AdaptiveBaseline",
    "get_baseline_model",
    "ModelRegistry",
    "ModelMonitor",
    "DashboardExporter",
    "MonthlyDataSimulator",
    "ABTest",
]
