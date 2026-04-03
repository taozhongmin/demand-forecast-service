"""
metrics_tracker.py
==================
Track and calculate metrics by store/product, especially WMAPE for retail.

WMAPE (Weighted Mean Absolute Percentage Error) is retail-preferred metric:
  - Weights by actual demand (prevents small items from dominating)
  - Better for seasonal/promotional patterns
  - Interpretable percentage format

Thresholds (tunable):
  - WMAPE < 30%: Good
  - WMAPE 30-50%: Acceptable
  - WMAPE > 50%: Poor (investigate)
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class MetricsTracker:
    """Track and calculate performance metrics by dimension."""
    
    def __init__(self, thresholds: Dict = None):
        """
        Initialize tracker.
        
        Args:
            thresholds: Dict with 'wmape_good', 'wmape_warning', 'wmape_poor'
        """
        self.thresholds = thresholds or {
            'wmape_good': 30,
            'wmape_warning': 50,
            'wmape_poor': 100,
        }
        self.history = []
    
    @staticmethod
    def wmape(actual: np.ndarray, predicted: np.ndarray) -> float:
        """
        Calculate Weighted Mean Absolute Percentage Error.
        
        Better than MAPE for retail because:
        - Weights by actual demand (important items weighted more)
        - No division by zero issues
        - Handles seasonal variance
        
        Formula: WMAPE = Σ|actual - predicted| / Σ|actual| * 100
        
        Args:
            actual: Actual demand values
            predicted: Predicted demand values
        
        Returns:
            WMAPE percentage (0-100+)
        """
        # Filter out zero/negative actuals
        mask = actual > 0
        if not mask.any():
            return 0.0
        
        actual = actual[mask]
        predicted = predicted[mask]
        
        numerator = np.sum(np.abs(actual - predicted))
        denominator = np.sum(np.abs(actual))
        
        if denominator == 0:
            return 0.0
        
        return (numerator / denominator) * 100
    
    def calculate_metrics(
        self,
        y_actual: pd.Series,
        y_predicted: pd.Series,
        dimensions: Dict[str, pd.Series] = None,
    ) -> Dict:
        """
        Calculate metrics by dimension (e.g., by store, by product).
        
        Args:
            y_actual: Actual demand values
            y_predicted: Predicted demand values
            dimensions: Dict of {dimension_name: Series} for grouping
                       e.g., {'Store': store_ids, 'Product': product_ids}
        
        Returns:
            {
                'overall': metrics_dict,
                'by_store': {store_id: metrics_dict},
                'by_product': {product_id: metrics_dict},
                ...
            }
        """
        results = {}
        
        # Overall metrics
        results['overall'] = self._calculate_single(y_actual, y_predicted)
        
        # By dimension
        if dimensions:
            for dim_name, dim_series in dimensions.items():
                results[f'by_{dim_name.lower()}'] = {}
                
                for dim_value in dim_series.unique():
                    mask = dim_series == dim_value
                    actual_subset = y_actual[mask]
                    pred_subset = y_predicted[mask]
                    
                    if len(actual_subset) > 0:
                        results[f'by_{dim_name.lower()}'][str(dim_value)] = \
                            self._calculate_single(actual_subset, pred_subset)
        
        return results
    
    def _calculate_single(
        self,
        y_actual: pd.Series,
        y_predicted: pd.Series,
    ) -> Dict:
        """Calculate metrics for single dataset."""
        if len(y_actual) == 0:
            return {}
        
        actual = y_actual.values
        predicted = y_predicted.values
        
        mae = np.mean(np.abs(actual - predicted))
        rmse = np.sqrt(np.mean((actual - predicted) ** 2))
        wmape = self.wmape(actual, predicted)
        
        # Calculate trend (is prediction getting better/worse?)
        errors = np.abs(actual - predicted)
        first_half = np.mean(errors[:len(errors)//2])
        second_half = np.mean(errors[len(errors)//2:])
        trend = ((second_half - first_half) / first_half * 100) if first_half > 0 else 0
        
        return {
            'count': len(y_actual),
            'mae': round(mae, 2),
            'rmse': round(rmse, 2),
            'wmape': round(wmape, 2),
            'actual_mean': round(float(np.mean(actual)), 2),
            'actual_std': round(float(np.std(actual)), 2),
            'pred_mean': round(float(np.mean(predicted)), 2),
            'pred_std': round(float(np.std(predicted)), 2),
            'trend': round(trend, 2),  # Positive = getting worse
            'timestamp': datetime.now().isoformat(),
        }
    
    def get_alerts(self, metrics: Dict) -> List[Dict]:
        """
        Generate alerts based on metrics thresholds.
        
        Args:
            metrics: Metrics dict from calculate_metrics()
        
        Returns:
            List of {severity, message, metric, value}
        """
        alerts = []
        
        # Check overall WMAPE
        if 'overall' in metrics and 'wmape' in metrics['overall']:
            wmape = metrics['overall']['wmape']
            
            if wmape > self.thresholds['wmape_poor']:
                alerts.append({
                    'severity': 'critical',
                    'metric': 'overall_wmape',
                    'value': wmape,
                    'message': f"⛔ Overall WMAPE is {wmape:.1f}% - CRITICAL! "
                              f"Check data quality or model.",
                    'threshold': self.thresholds['wmape_poor'],
                })
            elif wmape > self.thresholds['wmape_warning']:
                alerts.append({
                    'severity': 'warning',
                    'metric': 'overall_wmape',
                    'value': wmape,
                    'message': f"⚠️  Overall WMAPE is {wmape:.1f}% - WARNING. "
                              f"Monitor closely.",
                    'threshold': self.thresholds['wmape_warning'],
                })
        
        # Check by-store WMAPE
        if 'by_store' in metrics:
            for store_id, store_metrics in metrics['by_store'].items():
                if 'wmape' in store_metrics:
                    wmape = store_metrics['wmape']
                    
                    if wmape > self.thresholds['wmape_poor']:
                        alerts.append({
                            'severity': 'warning',
                            'metric': f'store_{store_id}_wmape',
                            'value': wmape,
                            'message': f"⚠️  Store {store_id} WMAPE is {wmape:.1f}% - "
                                      f"above threshold {self.thresholds['wmape_poor']}%",
                            'threshold': self.thresholds['wmape_poor'],
                        })
        
        # Check by-product WMAPE
        if 'by_product' in metrics:
            for product_id, product_metrics in metrics['by_product'].items():
                if 'wmape' in product_metrics:
                    wmape = product_metrics['wmape']
                    
                    if wmape > self.thresholds['wmape_warning']:
                        alerts.append({
                            'severity': 'info',
                            'metric': f'product_{product_id}_wmape',
                            'value': wmape,
                            'message': f"ℹ️  Product {product_id} WMAPE is {wmape:.1f}%",
                            'threshold': self.thresholds['wmape_warning'],
                        })
        
        return alerts
    
    def generate_report(
        self,
        y_actual: pd.Series,
        y_predicted: pd.Series,
        dimensions: Dict[str, pd.Series] = None,
        include_alerts: bool = True,
    ) -> Dict:
        """
        Generate comprehensive metrics report.
        
        Args:
            y_actual: Actual values
            y_predicted: Predicted values
            dimensions: Dict of dimensions for grouping
            include_alerts: Whether to generate alerts
        
        Returns:
            Comprehensive report dict
        """
        metrics = self.calculate_metrics(y_actual, y_predicted, dimensions)
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'thresholds': self.thresholds,
        }
        
        if include_alerts:
            report['alerts'] = self.get_alerts(metrics)
            report['status'] = self._get_status(report['alerts'])
        
        self.history.append(report)
        
        return report
    
    def _get_status(self, alerts: List[Dict]) -> str:
        """Determine overall status from alerts."""
        if not alerts:
            return 'healthy'
        
        severities = [a['severity'] for a in alerts]
        if 'critical' in severities:
            return 'critical'
        elif 'warning' in severities:
            return 'warning'
        else:
            return 'info'
    
    def compare_versions(
        self,
        baseline_metrics: Dict,
        candidate_metrics: Dict,
    ) -> Dict:
        """
        Compare baseline vs candidate model metrics.
        
        Used for A/B testing and model promotion decisions.
        
        Args:
            baseline_metrics: Metrics from production model
            candidate_metrics: Metrics from candidate model
        
        Returns:
            {
                'baseline': {...},
                'candidate': {...},
                'improvements': {...},
                'recommendation': 'promote' | 'keep' | 'investigate',
            }
        """
        baseline_wmape = baseline_metrics.get('overall', {}).get('wmape', 0)
        candidate_wmape = candidate_metrics.get('overall', {}).get('wmape', 0)
        
        wmape_improvement = baseline_wmape - candidate_wmape  # Positive = Good
        wmape_improvement_pct = (wmape_improvement / baseline_wmape * 100) if baseline_wmape > 0 else 0
        
        # Get store-level comparison
        baseline_by_store = baseline_metrics.get('by_store', {})
        candidate_by_store = candidate_metrics.get('by_store', {})
        
        stores_improved = 0
        stores_degraded = 0
        store_details = {}
        
        for store_id in baseline_by_store:
            if store_id in candidate_by_store:
                base_wmape = baseline_by_store[store_id].get('wmape', 0)
                cand_wmape = candidate_by_store[store_id].get('wmape', 0)
                improvement = base_wmape - cand_wmape
                
                store_details[store_id] = {
                    'baseline_wmape': round(base_wmape, 2),
                    'candidate_wmape': round(cand_wmape, 2),
                    'improvement': round(improvement, 2),
                    'direction': 'better' if improvement > 0 else 'worse',
                }
                
                if improvement > 0:
                    stores_improved += 1
                elif improvement < 0:
                    stores_degraded += 1
        
        # Decision logic
        if wmape_improvement > 2:  # >2% improvement
            recommendation = 'promote'
            reason = f"WMAPE improved by {wmape_improvement_pct:.1f}%"
        elif wmape_improvement > 0 and stores_improved > stores_degraded:
            recommendation = 'promote'
            reason = f"Slight improvement ({wmape_improvement_pct:.1f}%) with more stores improved"
        elif abs(wmape_improvement) <= 2:
            recommendation = 'investigate'
            reason = "Metrics are similar - review by dimension"
        else:
            recommendation = 'keep'
            reason = f"WMAPE degraded by {abs(wmape_improvement_pct):.1f}%"
        
        return {
            'baseline_wmape': round(baseline_wmape, 2),
            'candidate_wmape': round(candidate_wmape, 2),
            'wmape_improvement': round(wmape_improvement, 2),
            'wmape_improvement_pct': round(wmape_improvement_pct, 2),
            'stores_improved': stores_improved,
            'stores_degraded': stores_degraded,
            'stores_details': store_details,
            'recommendation': recommendation,
            'reason': reason,
            'timestamp': datetime.now().isoformat(),
        }
    
    def export_to_json(self, filepath: str):
        """Export all history to JSON."""
        with open(filepath, 'w') as f:
            json.dump(self.history, f, indent=2)
        logger.info(f"Metrics exported to {filepath}")
    
    def print_report(self, report: Dict):
        """Pretty print metrics report."""
        print("\n" + "=" * 70)
        print("  METRICS REPORT")
        print("=" * 70)
        
        if 'overall' in report['metrics']:
            overall = report['metrics']['overall']
            print(f"\n📊 Overall Metrics:")
            print(f"  Records: {overall.get('count', 'N/A')}")
            print(f"  MAE: {overall.get('mae', 'N/A')}")
            print(f"  RMSE: {overall.get('rmse', 'N/A')}")
            print(f"  WMAPE: {overall.get('wmape', 'N/A')}%")
            print(f"  Trend: {overall.get('trend', 'N/A')}% "
                  f"({'getting worse' if overall.get('trend', 0) > 0 else 'improving'})")
        
        if 'by_store' in report['metrics'] and report['metrics']['by_store']:
            print(f"\n🏪 By Store (top 5):")
            stores = list(report['metrics']['by_store'].items())[:5]
            for store_id, metrics in stores:
                wmape = metrics.get('wmape', 'N/A')
                count = metrics.get('count', 'N/A')
                print(f"  {store_id}: WMAPE={wmape}% (n={count})")
        
        if 'alerts' in report and report['alerts']:
            print(f"\n🚨 Alerts ({len(report['alerts'])}):")
            for alert in report['alerts'][:5]:
                print(f"  {alert['message']}")
            if len(report['alerts']) > 5:
                print(f"  ... and {len(report['alerts']) - 5} more")
        
        print("\n" + "=" * 70)
