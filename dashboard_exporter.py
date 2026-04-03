"""
dashboard_exporter.py
=====================
Export metrics and predictions for dashboard visualization.

Outputs CSV files optimized for AWS QuickSight, Grafana, or Tableau:
  - Monthly metrics by store/product
  - Daily predictions vs actual
  - Model performance trends
  - A/B test results

QuickSight setup:
  1. Connect to S3 bucket where CSVs are stored
  2. Create data source from CSV files
  3. Build visualizations:
     - WMAPE by store (bar chart)
     - Actual vs Predicted (line chart)
     - Forecast accuracy over time
"""

import os
import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class DashboardExporter:
    """Export metrics for dashboard visualization."""
    
    def __init__(self, output_dir: str = 'dashboard_data'):
        """
        Initialize exporter.
        
        Args:
            output_dir: Directory to save exported files
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def export_predictions(
        self,
        y_actual: pd.Series,
        y_predicted: pd.Series,
        dates: pd.Series,
        store_ids: pd.Series = None,
        product_ids: pd.Series = None,
        model_version: str = 'v1',
    ) -> str:
        """
        Export predictions vs actuals.
        
        Args:
            y_actual: Actual values
            y_predicted: Predicted values
            dates: Date for each record
            store_ids: Optional store IDs
            product_ids: Optional product IDs
            model_version: Model version identifier
        
        Returns:
            Path to exported CSV
        """
        df = pd.DataFrame({
            'Date': dates,
            'Actual': y_actual.values,
            'Predicted': y_predicted.values,
            'Error': y_actual.values - y_predicted.values,
            'AbsError': np.abs(y_actual.values - y_predicted.values),
            'PercentError': np.abs(
                (y_actual.values - y_predicted.values) / np.maximum(y_actual.values, 1) * 100
            ),
            'ModelVersion': model_version,
            'ExportDate': datetime.now().isoformat(),
        })
        
        if store_ids is not None:
            df['StoreID'] = store_ids.values
        
        if product_ids is not None:
            df['ProductID'] = product_ids.values
        
        # Ensure Date column is datetime
        df['Date'] = pd.to_datetime(df['Date'])
        
        # Sort by date
        df = df.sort_values('Date')
        
        filepath = os.path.join(
            self.output_dir,
            f"predictions_{model_version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        df.to_csv(filepath, index=False)
        logger.info(f"✅ Exported {len(df)} predictions to {filepath}")
        
        return filepath
    
    def export_metrics_by_store(
        self,
        metrics: Dict,
        model_version: str = 'v1',
    ) -> str:
        """
        Export metrics by store for dashboard.
        
        Args:
            metrics: Dict from MetricsTracker.calculate_metrics()
                    Expected format: {'by_store': {store_id: {metrics}}}
            model_version: Model version
        
        Returns:
            Path to exported CSV
        """
        by_store = metrics.get('by_store', {})
        
        data = []
        for store_id, store_metrics in by_store.items():
            data.append({
                'StoreID': store_id,
                'RecordCount': store_metrics.get('count', 0),
                'MAE': store_metrics.get('mae', 0),
                'RMSE': store_metrics.get('rmse', 0),
                'WMAPE': store_metrics.get('wmape', 0),
                'ActualMean': store_metrics.get('actual_mean', 0),
                'ActualStd': store_metrics.get('actual_std', 0),
                'PredictedMean': store_metrics.get('pred_mean', 0),
                'PredictedStd': store_metrics.get('pred_std', 0),
                'Trend': store_metrics.get('trend', 0),
                'ModelVersion': model_version,
                'ExportDate': datetime.now().isoformat(),
            })
        
        df = pd.DataFrame(data)
        
        # Sort by WMAPE (worst first)
        df = df.sort_values('WMAPE', ascending=False)
        
        filepath = os.path.join(
            self.output_dir,
            f"metrics_by_store_{model_version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        df.to_csv(filepath, index=False)
        logger.info(f"✅ Exported {len(df)} stores to {filepath}")
        
        return filepath
    
    def export_metrics_by_product(
        self,
        metrics: Dict,
        model_version: str = 'v1',
    ) -> str:
        """
        Export metrics by product.
        
        Args:
            metrics: Dict from MetricsTracker.calculate_metrics()
            model_version: Model version
        
        Returns:
            Path to exported CSV
        """
        by_product = metrics.get('by_product', {})
        
        data = []
        for product_id, prod_metrics in by_product.items():
            data.append({
                'ProductID': product_id,
                'RecordCount': prod_metrics.get('count', 0),
                'MAE': prod_metrics.get('mae', 0),
                'RMSE': prod_metrics.get('rmse', 0),
                'WMAPE': prod_metrics.get('wmape', 0),
                'ActualMean': prod_metrics.get('actual_mean', 0),
                'PredictedMean': prod_metrics.get('pred_mean', 0),
                'Trend': prod_metrics.get('trend', 0),
                'ModelVersion': model_version,
                'ExportDate': datetime.now().isoformat(),
            })
        
        df = pd.DataFrame(data)
        
        # Sort by WMAPE
        df = df.sort_values('WMAPE', ascending=False)
        
        filepath = os.path.join(
            self.output_dir,
            f"metrics_by_product_{model_version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        df.to_csv(filepath, index=False)
        logger.info(f"✅ Exported {len(df)} products to {filepath}")
        
        return filepath
    
    def export_ab_test_results(
        self,
        test_result: Dict,
        test_name: str = 'ab_test',
    ) -> str:
        """
        Export A/B test results.
        
        Args:
            test_result: Dict from ABTest.run()
            test_name: Name of test
        
        Returns:
            Path to exported CSV
        """
        data = []
        
        # Overall metrics
        overall = test_result.get('overall', {})
        baseline = overall.get('baseline', {})
        candidate = overall.get('candidate', {})
        lift = overall.get('lift', {})
        
        data.append({
            'TestID': test_result.get('test_id'),
            'Component': 'Overall',
            'SubComponent': '',
            'BaselineWMAPE': baseline.get('wmape', 0),
            'CandidateWMAPE': candidate.get('wmape', 0),
            'WMAPELift': lift.get('wmape', 0),
            'BaselineMAE': baseline.get('mae', 0),
            'CandidateMAE': candidate.get('mae', 0),
            'MAELift': lift.get('mae', 0),
            'Winner': 'Candidate' if candidate.get('wmape', 0) < baseline.get('wmape', 0) else 'Baseline',
            'SampleSize': test_result.get('sample_size', 0),
            'ExportDate': datetime.now().isoformat(),
        })
        
        # By-group results
        by_groups = test_result.get('by_groups', {})
        for group_id, group_metrics in by_groups.items():
            if not group_metrics.get('valid'):
                continue
            
            data.append({
                'TestID': test_result.get('test_id'),
                'Component': 'ByGroup',
                'SubComponent': group_id,
                'BaselineWMAPE': group_metrics.get('baseline_wmape', 0),
                'CandidateWMAPE': group_metrics.get('candidate_wmape', 0),
                'WMAPELift': group_metrics.get('lift', 0),
                'BaselineMAE': 0,
                'CandidateMAE': 0,
                'MAELift': 0,
                'Winner': group_metrics.get('winner', 'Unknown'),
                'SampleSize': group_metrics.get('sample_size', 0),
                'ExportDate': datetime.now().isoformat(),
            })
        
        df = pd.DataFrame(data)
        
        filepath = os.path.join(
            self.output_dir,
            f"ab_test_{test_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        df.to_csv(filepath, index=False)
        logger.info(f"✅ Exported A/B test results to {filepath}")
        
        return filepath
    
    def export_monthly_summary(
        self,
        month_year: str,
        metrics: Dict,
        data_quality_score: float = None,
        data_quality_issues: List[str] = None,
    ) -> str:
        """
        Export monthly summary for dashboard.
        
        Args:
            month_year: Month in YYYY-MM format
            metrics: Metrics dict
            data_quality_score: 0-100 score
            data_quality_issues: List of issues found
        
        Returns:
            Path to exported CSV
        """
        overall = metrics.get('overall', {})
        
        df = pd.DataFrame([{
            'Month': month_year,
            'OverallWMAEP': overall.get('wmape', 0),
            'OverallMAE': overall.get('mae', 0),
            'OverallRMSE': overall.get('rmse', 0),
            'ActualMean': overall.get('actual_mean', 0),
            'PredictedMean': overall.get('pred_mean', 0),
            'Trend': overall.get('trend', 0),
            'DataQualityScore': data_quality_score or 100,
            'DataIssuesCount': len(data_quality_issues) if data_quality_issues else 0,
            'ExportDate': datetime.now().isoformat(),
        }])
        
        filepath = os.path.join(
            self.output_dir,
            f"monthly_summary_{month_year}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        df.to_csv(filepath, index=False)
        logger.info(f"✅ Exported monthly summary to {filepath}")
        
        return filepath
    
    def export_data_quality_report(
        self,
        validation_summary: Dict,
    ) -> str:
        """
        Export data quality report.
        
        Args:
            validation_summary: From DataValidator.get_summary()
        
        Returns:
            Path to exported CSV
        """
        errors = validation_summary.get('errors', [])
        warnings = validation_summary.get('warnings', [])
        
        data = []
        
        # Add errors
        for error in errors:
            data.append({
                'Type': 'Error',
                'Issue': error,
                'Timestamp': validation_summary.get('timestamp'),
            })
        
        # Add warnings
        for warning in warnings:
            data.append({
                'Type': 'Warning',
                'Issue': warning,
                'Timestamp': validation_summary.get('timestamp'),
            })
        
        # Add summary row
        data.insert(0, {
            'Type': 'Summary',
            'Issue': f"Errors: {len(errors)}, Warnings: {len(warnings)}",
            'Timestamp': validation_summary.get('timestamp'),
        })
        
        df = pd.DataFrame(data)
        
        filepath = os.path.join(
            self.output_dir,
            f"data_quality_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        df.to_csv(filepath, index=False)
        logger.info(f"✅ Exported data quality report to {filepath}")
        
        return filepath
    
    def upload_to_s3(self, s3_client, bucket_name: str, prefix: str = 'demand-forecast/'):
        """
        Upload exported files to S3 for QuickSight.
        
        Args:
            s3_client: boto3 S3 client
            bucket_name: S3 bucket name
            prefix: S3 key prefix
        
        Returns:
            List of uploaded file keys
        """
        uploaded = []
        
        for filename in os.listdir(self.output_dir):
            filepath = os.path.join(self.output_dir, filename)
            
            if os.path.isfile(filepath):
                s3_key = f"{prefix}{filename}"
                
                try:
                    s3_client.upload_file(filepath, bucket_name, s3_key)
                    uploaded.append(s3_key)
                    logger.info(f"✅ Uploaded {s3_key} to S3")
                except Exception as e:
                    logger.error(f"❌ Failed to upload {filename}: {e}")
        
        return uploaded
    
    def get_quicksight_connection_string(
        self,
        s3_bucket: str,
        prefix: str = 'demand-forecast/',
    ) -> str:
        """
        Get QuickSight S3 connection instructions.
        
        Args:
            s3_bucket: S3 bucket name
            prefix: S3 key prefix
        
        Returns:
            Connection instructions
        """
        instructions = f"""
AWS QuickSight Setup Instructions
==================================

1. Open AWS QuickSight console
2. Click "Manage QuickSight" → "Manage Permissions"
3. Ensure QuickSight can access S3 bucket '{s3_bucket}'

4. Create New Data Source:
   - Source: AWS S3
   - S3 Path: s3://{s3_bucket}/{prefix}
   
5. Import these CSV files:
   - predictions_*.csv (Actual vs Predicted)
   - metrics_by_store_*.csv (Store Performance)
   - metrics_by_product_*.csv (Product Performance)
   - ab_test_*.csv (A/B Test Results)
   - monthly_summary_*.csv (Monthly Trends)
   - data_quality_*.csv (Data Quality)

6. Create Visualizations:
   
   Dashboard 1: Store Performance
   - KPI: WMAPE Overall
   - Bar Chart: Top 10 Stores by WMAPE
   - Scatter: MAE vs RMSE
   
   Dashboard 2: Prediction Accuracy
   - Line Chart: Actual vs Predicted (by date)
   - Distribution: Error Distribution
   - Trend: Accuracy Over Time
   
   Dashboard 3: Model Comparison (A/B Tests)
   - Comparison: Baseline vs Candidate WMAPE
   - Bar: Stores Improved/Degraded
   
   Dashboard 4: Data Quality
   - KPI: Data Quality Score
   - Table: Data Issues
   - Trend: Issue Counts Over Time

Files Location: {self.output_dir}
Last Export: {datetime.now().isoformat()}
"""
        
        return instructions
