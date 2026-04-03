"""
Model Management Utilities
===========================
Contains utilities for model versioning, loading, and monitoring.
"""

import os
import json
import pickle
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import numpy as np


logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    Manages model versioning, storage, and retrieval.
    
    Features:
    - Save models with timestamp versioning
    - Track model metrics and metadata
    - Load models by version or latest
    - Compare model performance across versions
    """
    
    def __init__(self, models_dir: str = "models"):
        """
        Initialize ModelRegistry.
        
        Parameters
        ----------
        models_dir : str
            Directory to store models and metadata
        """
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.info(f"ModelRegistry initialized with directory: {self.models_dir}")
    
    def save_model(self, model: Any, metrics: Dict[str, float], metadata: Optional[Dict] = None) -> str:
        """
        Save model with metrics and metadata.
        
        Parameters
        ----------
        model : Any
            Trained model object
        metrics : Dict[str, float]
            Performance metrics (MAE, RMSE, MAPE, R2, etc.)
        metadata : Dict, optional
            Additional metadata (model_type, features_count, etc.)
        
        Returns
        -------
        str
            Version ID (timestamp)
        """
        version_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        model_path = self.models_dir / f"model_{version_id}.pkl"
        metrics_path = self.models_dir / f"metrics_{version_id}.json"
        metadata_path = self.models_dir / f"metadata_{version_id}.json"
        
        # Save model
        with open(model_path, "wb") as f:
            pickle.dump(model, f)
        self.logger.info(f"Model saved: {model_path}")
        
        # Save metrics
        with open(metrics_path, "w") as f:
            json.dump(metrics, f, indent=2)
        self.logger.info(f"Metrics saved: {metrics_path}")
        
        # Save metadata
        if metadata is None:
            metadata = {}
        metadata["saved_at"] = datetime.now().isoformat()
        metadata["version_id"] = version_id
        
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)
        self.logger.info(f"Metadata saved: {metadata_path}")
        
        return version_id
    
    def load_model(self, version_id: Optional[str] = None) -> tuple:
        """
        Load model by version ID or latest.
        
        Parameters
        ----------
        version_id : str, optional
            Version ID to load. If None, loads latest.
        
        Returns
        -------
        tuple
            (model, metrics, metadata, version_id)
        """
        if version_id is None:
            # Find latest model
            model_files = sorted(self.models_dir.glob("model_*.pkl"))
            if not model_files:
                raise FileNotFoundError("No models found in registry")
            version_id = model_files[-1].stem.replace("model_", "")
        
        model_path = self.models_dir / f"model_{version_id}.pkl"
        metrics_path = self.models_dir / f"metrics_{version_id}.json"
        metadata_path = self.models_dir / f"metadata_{version_id}.json"
        
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        
        # Load model
        with open(model_path, "rb") as f:
            model = pickle.load(f)
        self.logger.info(f"Model loaded: {model_path}")
        
        # Load metrics
        metrics = {}
        if metrics_path.exists():
            with open(metrics_path, "r") as f:
                metrics = json.load(f)
        
        # Load metadata
        metadata = {}
        if metadata_path.exists():
            with open(metadata_path, "r") as f:
                metadata = json.load(f)
        
        return model, metrics, metadata, version_id
    
    def list_models(self) -> list:
        """
        List all available models with their metrics.
        
        Returns
        -------
        list
            List of dicts with model info
        """
        models = []
        model_files = sorted(self.models_dir.glob("model_*.pkl"))
        
        for model_file in model_files:
            version_id = model_file.stem.replace("model_", "")
            metrics_path = self.models_dir / f"metrics_{version_id}.json"
            
            metrics = {}
            if metrics_path.exists():
                with open(metrics_path, "r") as f:
                    metrics = json.load(f)
            
            models.append({
                "version_id": version_id,
                "path": str(model_file),
                "metrics": metrics
            })
        
        return models
    
    def compare_models(self, version_ids: Optional[list] = None) -> Dict:
        """
        Compare metrics across models.
        
        Parameters
        ----------
        version_ids : list, optional
            List of version IDs to compare. If None, compares all.
        
        Returns
        -------
        Dict
            Comparison report
        """
        if version_ids is None:
            models = self.list_models()
            version_ids = [m["version_id"] for m in models]
        
        comparison = {}
        for version_id in version_ids:
            _, metrics, _, _ = self.load_model(version_id)
            comparison[version_id] = metrics
        
        # Calculate improvements
        if len(version_ids) >= 2:
            comparisons = {}
            version_list = sorted(version_ids)
            for i in range(1, len(version_list)):
                prev_id = version_list[i - 1]
                curr_id = version_list[i]
                
                prev_metrics = comparison[prev_id]
                curr_metrics = comparison[curr_id]
                
                changes = {}
                for metric in prev_metrics:
                    if metric in curr_metrics:
                        delta = curr_metrics[metric] - prev_metrics[metric]
                        pct_change = (delta / prev_metrics[metric] * 100) if prev_metrics[metric] != 0 else 0
                        changes[metric] = {
                            "previous": prev_metrics[metric],
                            "current": curr_metrics[metric],
                            "change": delta,
                            "pct_change": pct_change
                        }
                comparisons[f"{prev_id} → {curr_id}"] = changes
            
            return {
                "models": comparison,
                "comparisons": comparisons
            }
        
        return {"models": comparison}


class ModelMonitor:
    """
    Monitors model performance and detects drift.
    
    Features:
    - Track metrics over time
    - Detect performance degradation
    - Alert on significant drift
    """
    
    def __init__(self, models_dir: str = "models", drift_threshold: float = 0.1):
        """
        Initialize ModelMonitor.
        
        Parameters
        ----------
        models_dir : str
            Directory containing models and metrics
        drift_threshold : float
            Threshold for detecting drift (as percentage change, e.g., 0.1 = 10%)
        """
        self.models_dir = Path(models_dir)
        self.drift_threshold = drift_threshold
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def check_drift(self, current_metrics: Dict[str, float], baseline_metrics: Optional[Dict] = None) -> Dict:
        """
        Check if current metrics indicate model drift.
        
        Parameters
        ----------
        current_metrics : Dict[str, float]
            Current model metrics
        baseline_metrics : Dict, optional
            Baseline metrics. If None, uses previous model's metrics.
        
        Returns
        -------
        Dict
            Drift report with detected issues
        """
        if baseline_metrics is None:
            # Get previous model's metrics
            metrics_files = sorted(self.models_dir.glob("metrics_*.json"))
            if len(metrics_files) < 2:
                self.logger.warning("Not enough historical data for drift detection")
                return {"drifted": False, "reason": "Insufficient historical data"}
            
            with open(metrics_files[-2], "r") as f:
                baseline_metrics = json.load(f)
        
        report = {
            "drifted": False,
            "metric_changes": {},
            "alerts": []
        }
        
        for metric_name, current_value in current_metrics.items():
            if metric_name not in baseline_metrics:
                continue
            
            baseline_value = baseline_metrics[metric_name]
            if baseline_value == 0:
                continue
            
            pct_change = (current_value - baseline_value) / abs(baseline_value)
            
            report["metric_changes"][metric_name] = {
                "baseline": baseline_value,
                "current": current_value,
                "pct_change": pct_change
            }
            
            # Check thresholds based on metric type
            is_drift = False
            if metric_name == "R2":
                # R2 should not decrease significantly
                if pct_change < -self.drift_threshold:
                    is_drift = True
                    report["alerts"].append(
                        f"R² decreased by {abs(pct_change)*100:.1f}% ({baseline_value:.4f} → {current_value:.4f})"
                    )
            else:
                # Error metrics (MAE, RMSE, MAPE) should not increase significantly
                if pct_change > self.drift_threshold:
                    is_drift = True
                    report["alerts"].append(
                        f"{metric_name} increased by {pct_change*100:.1f}% ({baseline_value:.2f} → {current_value:.2f})"
                    )
            
            if is_drift:
                report["drifted"] = True
        
        return report
    
    def get_drift_trend(self, metric_name: str, lookback: int = 10) -> Dict:
        """
        Get trend for a specific metric over recent models.
        
        Parameters
        ----------
        metric_name : str
            Metric to track (e.g., "MAE", "R2")
        lookback : int
            Number of models to look back
        
        Returns
        -------
        Dict
            Trend analysis with values and direction
        """
        metrics_files = sorted(self.models_dir.glob("metrics_*.json"))[-lookback:]
        
        values = []
        dates = []
        
        for metrics_file in metrics_files:
            with open(metrics_file, "r") as f:
                metrics = json.load(f)
            
            if metric_name in metrics:
                values.append(metrics[metric_name])
                dates.append(metrics_file.stem.replace("metrics_", ""))
        
        if not values:
            return {"error": f"No data for metric: {metric_name}"}
        
        # Calculate trend
        trend = "stable"
        if len(values) >= 2:
            if values[-1] > values[-2]:
                trend = "increasing" if metric_name != "R2" else "decreasing"
            elif values[-1] < values[-2]:
                trend = "decreasing" if metric_name != "R2" else "increasing"
        
        return {
            "metric": metric_name,
            "values": values,
            "dates": dates,
            "mean": np.mean(values),
            "std": np.std(values),
            "min": np.min(values),
            "max": np.max(values),
            "trend": trend,
            "current": values[-1]
        }


if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.INFO)
    
    # Initialize registry
    registry = ModelRegistry()
    
    # Example: Save a dummy model
    dummy_model = {"type": "example"}
    dummy_metrics = {"MAE": 45.2, "RMSE": 62.1, "MAPE": 18.5, "R2": 0.75}
    
    version_id = registry.save_model(dummy_model, dummy_metrics, {"model_type": "ensemble"})
    print(f"Model saved with version: {version_id}")
    
    # List all models
    models = registry.list_models()
    print(f"\nAvailable models: {len(models)}")
    for m in models:
        print(f"  - {m['version_id']}: {m['metrics']}")
    
    # Monitor drift
    monitor = ModelMonitor()
    new_metrics = {"MAE": 48.5, "RMSE": 65.0, "MAPE": 20.1, "R2": 0.72}
    drift_report = monitor.check_drift(new_metrics, dummy_metrics)
    print(f"\nDrift Report: {drift_report}")
