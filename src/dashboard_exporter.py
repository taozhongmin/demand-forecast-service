"""
dashboard_exporter.py
=====================
Export metrics and predictions for dashboard visualization.

Outputs:
  - HTML dashboards with interactive visualizations
  - CSV files for AWS QuickSight, Grafana, or Tableau
  - Monthly metrics by store/product
  - Daily predictions vs actual
  - Model performance trends

HTML Dashboard Features:
  - Interactive metrics tables with sorting
  - Performance charts and trends
  - Data quality status
  - Self-contained HTML files (no external dependencies needed)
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
    
    def export_metrics_html(
        self,
        metrics: Dict,
        model_version: str = 'v1',
        title: str = 'Demand Forecast - Performance Metrics',
    ) -> str:
        """
        Export metrics as interactive HTML dashboard.
        
        Args:
            metrics: Dict from MetricsTracker.calculate_metrics()
            model_version: Model version identifier
            title: Dashboard title
        
        Returns:
            Path to exported HTML file
        """
        overall = metrics.get('overall', {})
        by_store = metrics.get('by_store', {})
        by_product = metrics.get('by_product', {})
        
        # Build store metrics table
        store_rows = []
        for store_id, store_metrics in sorted(by_store.items()):
            store_rows.append(f"""
            <tr>
                <td>{store_id}</td>
                <td>{store_metrics.get('count', 0)}</td>
                <td>{store_metrics.get('wmape', 0):.2f}%</td>
                <td>{store_metrics.get('mae', 0):.2f}</td>
                <td>{store_metrics.get('rmse', 0):.2f}</td>
                <td>{store_metrics.get('trend', 0):.2f}</td>
            </tr>
            """)
        
        # Build product metrics table
        product_rows = []
        for product_id, prod_metrics in sorted(by_product.items()):
            product_rows.append(f"""
            <tr>
                <td>{product_id}</td>
                <td>{prod_metrics.get('count', 0)}</td>
                <td>{prod_metrics.get('wmape', 0):.2f}%</td>
                <td>{prod_metrics.get('mae', 0):.2f}</td>
                <td>{prod_metrics.get('rmse', 0):.2f}</td>
            </tr>
            """)
        
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 30px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 32px;
            margin-bottom: 10px;
        }}
        
        .header p {{
            opacity: 0.9;
            font-size: 14px;
        }}
        
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            padding: 30px;
            border-bottom: 1px solid #eee;
        }}
        
        .metric-card {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
            text-align: center;
        }}
        
        .metric-card h3 {{
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            margin-bottom: 10px;
            letter-spacing: 1px;
        }}
        
        .metric-card .value {{
            font-size: 28px;
            font-weight: bold;
            color: #333;
        }}
        
        .metric-card .unit {{
            font-size: 12px;
            color: #999;
            margin-top: 5px;
        }}
        
        .section {{
            padding: 30px;
        }}
        
        .section h2 {{
            font-size: 20px;
            margin-bottom: 20px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }}
        
        .table-wrapper {{
            overflow-x: auto;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }}
        
        th {{
            background: #f8f9fa;
            padding: 12px;
            text-align: left;
            font-weight: 600;
            color: #333;
            border-bottom: 2px solid #ddd;
            font-size: 13px;
            text-transform: uppercase;
        }}
        
        td {{
            padding: 12px;
            border-bottom: 1px solid #eee;
            font-size: 14px;
        }}
        
        tr:hover {{
            background: #f8f9fa;
        }}
        
        .footer {{
            background: #f8f9fa;
            padding: 20px 30px;
            text-align: center;
            color: #666;
            font-size: 12px;
            border-top: 1px solid #eee;
        }}
        
        .status {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }}
        
        .status.good {{
            background: #d4edda;
            color: #155724;
        }}
        
        .status.warning {{
            background: #fff3cd;
            color: #856404;
        }}
        
        .status.critical {{
            background: #f8d7da;
            color: #721c24;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 {title}</h1>
            <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Model Version: {model_version}</p>
        </div>
        
        <div class="metrics">
            <div class="metric-card">
                <h3>Overall WMAPE</h3>
                <div class="value">{overall.get('wmape', 0):.2f}%</div>
                <div class="unit">Weighted Mean Absolute %</div>
            </div>
            <div class="metric-card">
                <h3>MAE</h3>
                <div class="value">{overall.get('mae', 0):.2f}</div>
                <div class="unit">Mean Absolute Error</div>
            </div>
            <div class="metric-card">
                <h3>RMSE</h3>
                <div class="value">{overall.get('rmse', 0):.2f}</div>
                <div class="unit">Root Mean Squared Error</div>
            </div>
            <div class="metric-card">
                <h3>R² Score</h3>
                <div class="value">{overall.get('r2', 0):.4f}</div>
                <div class="unit">Coefficient of Determination</div>
            </div>
        </div>
        
        <div class="section">
            <h2>📈 Store Performance Metrics</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Store ID</th>
                            <th>Records</th>
                            <th>WMAPE</th>
                            <th>MAE</th>
                            <th>RMSE</th>
                            <th>Trend</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(store_rows) if store_rows else '<tr><td colspan="6" style="text-align:center;">No store data available</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="section">
            <h2>🏭 Product Performance Metrics</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Product ID</th>
                            <th>Records</th>
                            <th>WMAPE</th>
                            <th>MAE</th>
                            <th>RMSE</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(product_rows) if product_rows else '<tr><td colspan="5" style="text-align:center;">No product data available</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="footer">
            <strong>Demand Forecasting Engine</strong> | Production Ready | 
            <a href="#" style="color: #667eea; text-decoration: none;">View Documentation</a>
        </div>
    </div>
</body>
</html>
        """
        
        filepath = os.path.join(
            self.output_dir,
            f"metrics_dashboard_{model_version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        )
        
        with open(filepath, 'w') as f:
            f.write(html_content)
        
        logger.info(f"✅ Exported HTML metrics dashboard to {filepath}")
        return filepath
    
    def export_predictions_html(
        self,
        y_actual: pd.Series,
        y_predicted: pd.Series,
        dates: pd.Series,
        model_version: str = 'v1',
    ) -> str:
        """
        Export predictions vs actuals as HTML report.
        
        Args:
            y_actual: Actual values
            y_predicted: Predicted values
            dates: Date for each record
            model_version: Model version identifier
        
        Returns:
            Path to exported HTML file
        """
        df = pd.DataFrame({
            'Date': pd.to_datetime(dates),
            'Actual': y_actual.values,
            'Predicted': y_predicted.values,
            'Error': y_actual.values - y_predicted.values,
            'AbsError': np.abs(y_actual.values - y_predicted.values),
        }).sort_values('Date')
        
        # Summary stats
        mae = df['AbsError'].mean()
        rmse = np.sqrt((df['Error'] ** 2).mean())
        mape = (df['AbsError'] / np.maximum(df['Actual'], 1) * 100).mean()
        
        # Generate recent predictions table (last 20)
        pred_rows = []
        for _, row in df.tail(20).iterrows():
            pred_rows.append(f"""
            <tr>
                <td>{row['Date'].strftime('%Y-%m-%d')}</td>
                <td>{row['Actual']:.2f}</td>
                <td>{row['Predicted']:.2f}</td>
                <td>{row['Error']:.2f}</td>
                <td>{row['AbsError']/max(row['Actual'], 1)*100:.2f}%</td>
            </tr>
            """)
        
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Predictions Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 30px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 28px;
            margin-bottom: 10px;
        }}
        
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            padding: 30px;
            background: #f8f9fa;
            border-bottom: 1px solid #ddd;
        }}
        
        .stat {{
            text-align: center;
            padding: 15px;
            background: white;
            border-radius: 8px;
            border-left: 3px solid #667eea;
        }}
        
        .stat-label {{
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 5px;
        }}
        
        .stat-value {{
            font-size: 20px;
            font-weight: bold;
            color: #333;
        }}
        
        .section {{
            padding: 30px;
        }}
        
        .section h2 {{
            font-size: 18px;
            margin-bottom: 15px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }}
        
        .table-wrapper {{
            overflow-x: auto;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        
        th {{
            background: #f8f9fa;
            padding: 12px;
            text-align: left;
            font-weight: 600;
            font-size: 12px;
            text-transform: uppercase;
            border-bottom: 2px solid #ddd;
        }}
        
        td {{
            padding: 12px;
            border-bottom: 1px solid #eee;
            font-size: 13px;
        }}
        
        tr:hover {{
            background: #f8f9fa;
        }}
        
        .footer {{
            background: #f8f9fa;
            padding: 20px 30px;
            text-align: center;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📈 Predictions vs Actuals Report</h1>
            <p>Model Version: {model_version} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="stats">
            <div class="stat">
                <div class="stat-label">MAE</div>
                <div class="stat-value">{mae:.2f}</div>
            </div>
            <div class="stat">
                <div class="stat-label">RMSE</div>
                <div class="stat-value">{rmse:.2f}</div>
            </div>
            <div class="stat">
                <div class="stat-label">MAPE</div>
                <div class="stat-value">{mape:.2f}%</div>
            </div>
            <div class="stat">
                <div class="stat-label">Samples</div>
                <div class="stat-value">{len(df):,}</div>
            </div>
        </div>
        
        <div class="section">
            <h2>Recent Predictions (Last 20)</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>Actual</th>
                            <th>Predicted</th>
                            <th>Error</th>
                            <th>% Error</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(pred_rows)}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="footer">
            Total Records: {len(df):,} | Date Range: {df['Date'].min().strftime('%Y-%m-%d')} to {df['Date'].max().strftime('%Y-%m-%d')}
        </div>
    </div>
</body>
</html>
        """
        
        filepath = os.path.join(
            self.output_dir,
            f"predictions_report_{model_version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        )
        
        with open(filepath, 'w') as f:
            f.write(html_content)
        
        logger.info(f"✅ Exported HTML predictions report to {filepath}")
        return filepath
    
    def export_ab_test_html(
        self,
        test_result: Dict,
        test_name: str = 'ab_test',
    ) -> str:
        """
        Export A/B test results as interactive HTML report.
        
        Args:
            test_result: Dict from ABTest.run()
            test_name: Name of test
        
        Returns:
            Path to exported HTML file
        """
        overall = test_result.get('overall', {})
        baseline = overall.get('baseline', {})
        candidate = overall.get('candidate', {})
        lift = overall.get('lift', {})
        
        winner = 'Candidate' if candidate.get('wmape', 0) < baseline.get('wmape', 0) else 'Baseline'
        winner_class = 'good' if winner == 'Candidate' else 'neutral'
        
        by_groups = test_result.get('by_groups', {})
        group_rows = []
        for group_id, group_metrics in by_groups.items():
            if not group_metrics.get('valid'):
                continue
            
            group_rows.append(f"""
            <tr>
                <td>{group_id}</td>
                <td>{group_metrics.get('baseline_wmape', 0):.2f}%</td>
                <td>{group_metrics.get('candidate_wmape', 0):.2f}%</td>
                <td>{group_metrics.get('lift', 0):+.2f}%</td>
                <td><strong>{group_metrics.get('winner', '?')}</strong></td>
            </tr>
            """)
        
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>A/B Test Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1000px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 30px;
            text-align: center;
        }}
        
        .result {{
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 20px;
            padding: 40px 30px;
            background: #f8f9fa;
            text-align: center;
            border-bottom: 1px solid #ddd;
        }}
        
        .result-box {{
            background: white;
            padding: 30px;
            border-radius: 8px;
            border-top: 3px solid #667eea;
        }}
        
        .result-label {{
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            margin-bottom: 10px;
            letter-spacing: 1px;
        }}
        
        .result-value {{
            font-size: 32px;
            font-weight: bold;
            color: #333;
            margin-bottom: 5px;
        }}
        
        .result-sub {{
            font-size: 12px;
            color: #999;
        }}
        
        .winner-badge {{
            background: #d4edda;
            color: #155724;
            padding: 12px 24px;
            border-radius: 20px;
            font-weight: 600;
            display: inline-block;
            margin: 10px 0;
        }}
        
        .section {{
            padding: 30px;
        }}
        
        .section h2 {{
            font-size: 18px;
            margin-bottom: 20px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }}
        
        .table-wrapper {{
            overflow-x: auto;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        
        th {{
            background: #f8f9fa;
            padding: 12px;
            text-align: left;
            font-weight: 600;
            font-size: 12px;
            text-transform: uppercase;
            border-bottom: 2px solid #ddd;
        }}
        
        td {{
            padding: 12px;
            border-bottom: 1px solid #eee;
        }}
        
        tr:hover {{
            background: #f8f9fa;
        }}
        
        .footer {{
            background: #f8f9fa;
            padding: 20px 30px;
            text-align: center;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧪 A/B Test Results - {test_name}</h1>
            <p>Test ID: {test_result.get('test_id')} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="result">
            <div class="result-box">
                <div class="result-label">Baseline WMAPE</div>
                <div class="result-value">{baseline.get('wmape', 0):.2f}%</div>
                <div class="result-sub">Original Model</div>
            </div>
            <div class="result-box">
                <div class="result-label">Candidate WMAPE</div>
                <div class="result-value">{candidate.get('wmape', 0):.2f}%</div>
                <div class="result-sub">New Model</div>
            </div>
            <div class="result-box">
                <div class="result-label">Lift</div>
                <div class="result-value">{lift.get('wmape', 0):+.2f}%</div>
                <div class="result-sub">Improvement</div>
            </div>
        </div>
        
        <div style="text-align: center; padding: 20px;">
            <div class="winner-badge">🏆 Winner: {winner}</div>
        </div>
        
        <div class="section">
            <h2>By-Group Results</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Group</th>
                            <th>Baseline WMAPE</th>
                            <th>Candidate WMAPE</th>
                            <th>Lift</th>
                            <th>Winner</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(group_rows) if group_rows else '<tr><td colspan="5" style="text-align:center;">No group results available</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="footer">
            Sample Size: {test_result.get('sample_size', 0):,} | Status: Test Complete
        </div>
    </div>
</body>
</html>
        """
        
        filepath = os.path.join(
            self.output_dir,
            f"ab_test_report_{test_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        )
        
        with open(filepath, 'w') as f:
            f.write(html_content)
        
        return filepath
    
    def get_quicksight_connection_string(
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
   
   Dashboard 3: Data Quality
   - KPI: Data Quality Score
   - Table: Data Issues
   - Trend: Issue Counts Over Time

Files Location: {self.output_dir}
Last Export: {datetime.now().isoformat()}
"""
        
        return instructions
