#!/usr/bin/env python
"""
Monthly Data Refresh Script
===========================
Runs monthly data generation and triggers retraining.
Designed to be called by GitHub Actions or cron job.

Usage:
  python run_monthly_refresh.py
  
Environment variables:
  - DATA_FILE: path to sales_data.csv (default: sales_data/sales_data.csv)
  - MODELS_DIR: path to models directory (default: models)
"""

import os
import sys
import json
import pickle
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pandas as pd
import numpy as np

from demand_forecaster import DemandForecaster
from data_simulator import MonthlyDataSimulator


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('monthly_refresh.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class MonthlyRefreshPipeline:
    """
    Complete monthly data and model refresh pipeline.
    
    Steps:
    1. Generate new monthly data
    2. Append to training data
    3. Retrain model
    4. Evaluate performance
    5. Compare with previous model
    6. Save versioned model and metrics
    7. Generate report
    """
    
    def __init__(self, data_file: str = None, models_dir: str = None):
        """
        Initialize pipeline.
        
        Parameters
        ----------
        data_file : str, optional
            Path to sales_data.csv
        models_dir : str, optional
            Path to models directory
        """
        self.data_file = data_file or os.getenv('DATA_FILE', 'sales_data/sales_data.csv')
        self.models_dir = Path(models_dir or os.getenv('MODELS_DIR', 'models'))
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger = logging.getLogger(self.__class__.__name__)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.report = {}
    
    def step1_generate_new_data(self) -> pd.DataFrame:
        """
        Step 1: Generate new monthly data.
        
        Returns
        -------
        pd.DataFrame
            Generated monthly data
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 1: Generating new monthly data")
        self.logger.info("=" * 60)
        
        simulator = MonthlyDataSimulator(self.data_file)
        
        # Get current month
        now = datetime.now()
        
        # Generate data for current month
        new_data = simulator.generate_month(now.year, now.month, num_days=28)
        
        self.logger.info(f"Generated {len(new_data)} new records for {now.year}-{now.month:02d}")
        self.report['data_generation'] = {
            'records_generated': len(new_data),
            'date_range': f"{new_data['Date'].min().date()} to {new_data['Date'].max().date()}",
            'stores': new_data['Store ID'].nunique(),
            'products': new_data['Product ID'].nunique(),
        }
        
        return new_data, simulator
    
    def step2_append_data(self, simulator: MonthlyDataSimulator) -> int:
        """
        Step 2: Append new data to training set.
        
        Parameters
        ----------
        simulator : MonthlyDataSimulator
            Instance of data simulator
        
        Returns
        -------
        int
            Total records after append
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 2: Appending new data to training set")
        self.logger.info("=" * 60)
        
        original_count = len(pd.read_csv(self.data_file))
        
        now = datetime.now()
        simulator.append_month(self.data_file, now.year, now.month, num_days=28)
        
        new_count = len(pd.read_csv(self.data_file))
        added = new_count - original_count
        
        self.logger.info(f"Original records: {original_count}")
        self.logger.info(f"Added records: {added}")
        self.logger.info(f"Total records: {new_count}")
        
        self.report['data_append'] = {
            'original_count': original_count,
            'added_count': added,
            'total_count': new_count,
        }
        
        return new_count
    
    def step3_retrain_model(self) -> tuple:
        """
        Step 3: Retrain model on updated data.
        
        Returns
        -------
        tuple
            (model, DemandForecaster instance)
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 3: Retraining model")
        self.logger.info("=" * 60)
        
        fc = DemandForecaster(model_type="ensemble")
        
        self.logger.info(f"Loading data from {self.data_file}")
        fc.load_data(self.data_file)
        
        self.logger.info("Training model...")
        fc.train()
        
        self.logger.info(f"Training complete. Features: {len(fc.feature_names)}")
        
        self.report['training'] = {
            'total_records': len(fc.df) + len(fc.df_feat),
            'training_samples': len(fc.X_train),
            'test_samples': len(fc.X_test),
            'features': len(fc.feature_names),
        }
        
        return fc
    
    def step4_evaluate_model(self, fc: DemandForecaster) -> Dict:
        """
        Step 4: Evaluate model performance.
        
        Parameters
        ----------
        fc : DemandForecaster
            Trained forecaster instance
        
        Returns
        -------
        Dict
            Metrics dictionary
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 4: Evaluating model")
        self.logger.info("=" * 60)
        
        metrics = fc.evaluate(cv=True)
        
        self.logger.info("Metrics:")
        for k, v in metrics.items():
            unit = "%" if k == "MAPE" else ""
            self.logger.info(f"  {k}: {v}{unit}")
        
        self.report['metrics'] = metrics
        
        return metrics
    
    def step5_compare_with_previous(self, metrics: Dict) -> Dict:
        """
        Step 5: Compare with previous model.
        
        Parameters
        ----------
        metrics : Dict
            Current model metrics
        
        Returns
        -------
        Dict
            Comparison results
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 5: Comparing with previous model")
        self.logger.info("=" * 60)
        
        comparison = {
            'improved': False,
            'metrics_change': {}
        }
        
        # Find latest model
        model_files = sorted(self.models_dir.glob("metrics_*.json"))
        
        if len(model_files) < 2:
            self.logger.info("No previous model found. Skipping comparison.")
            comparison['reason'] = 'First model'
            self.report['comparison'] = comparison
            return comparison
        
        # Load previous metrics
        with open(model_files[-2], 'r') as f:
            previous_metrics = json.load(f)
        
        self.logger.info(f"Previous metrics: {model_files[-2].name}")
        
        # Compare
        mae_improved = metrics.get('MAE', float('inf')) < previous_metrics.get('MAE', float('inf'))
        rmse_improved = metrics.get('RMSE', float('inf')) < previous_metrics.get('RMSE', float('inf'))
        r2_improved = metrics.get('R2', 0) > previous_metrics.get('R2', 0)
        
        comparison['improved'] = mae_improved and rmse_improved and r2_improved
        
        for key in metrics:
            if key in previous_metrics:
                delta = metrics[key] - previous_metrics[key]
                pct = (delta / previous_metrics[key] * 100) if previous_metrics[key] != 0 else 0
                comparison['metrics_change'][key] = {
                    'previous': previous_metrics[key],
                    'current': metrics[key],
                    'change': round(delta, 3),
                    'pct_change': round(pct, 1)
                }
                
                direction = "✓" if (key == "R2" and delta > 0) or (key != "R2" and delta < 0) else "✗"
                self.logger.info(
                    f"  {direction} {key}: {previous_metrics[key]} → {metrics[key]} ({pct:+.1f}%)"
                )
        
        if comparison['improved']:
            self.logger.info("✓ Model IMPROVED compared to previous version!")
        else:
            self.logger.warning("✗ Model did NOT improve. Review model changes.")
        
        self.report['comparison'] = comparison
        
        return comparison
    
    def step6_save_model(self, fc: DemandForecaster, metrics: Dict):
        """
        Step 6: Save versioned model and metrics.
        
        Parameters
        ----------
        fc : DemandForecaster
            Trained forecaster
        metrics : Dict
            Model metrics
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 6: Saving model and metrics")
        self.logger.info("=" * 60)
        
        # Save model
        model_file = self.models_dir / f"model_{self.timestamp}.pkl"
        with open(model_file, 'wb') as f:
            pickle.dump(fc.model, f)
        self.logger.info(f"Model saved: {model_file}")
        
        # Save metrics
        metrics_file = self.models_dir / f"metrics_{self.timestamp}.json"
        with open(metrics_file, 'w') as f:
            json.dump(metrics, f, indent=2)
        self.logger.info(f"Metrics saved: {metrics_file}")
        
        # Save metadata
        metadata = {
            'version': self.timestamp,
            'model_type': fc.model_type,
            'training_samples': len(fc.X_train),
            'test_samples': len(fc.X_test),
            'features': len(fc.feature_names),
            'timestamp': datetime.now().isoformat(),
            'data_date_range': f"{fc.df[fc.date_col].min()} to {fc.df[fc.date_col].max()}",
        }
        
        metadata_file = self.models_dir / f"metadata_{self.timestamp}.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        self.logger.info(f"Metadata saved: {metadata_file}")
        
        self.report['saved_files'] = {
            'model': str(model_file),
            'metrics': str(metrics_file),
            'metadata': str(metadata_file),
        }
    
    def step7_generate_report(self):
        """Step 7: Generate and save full report."""
        self.logger.info("=" * 60)
        self.logger.info("STEP 7: Generating report")
        self.logger.info("=" * 60)
        
        # Save report
        report_file = self.models_dir / f"report_{self.timestamp}.json"
        with open(report_file, 'w') as f:
            json.dump(self.report, f, indent=2)
        
        self.logger.info(f"Report saved: {report_file}")
        
        # Print summary
        self.logger.info("\n" + "=" * 60)
        self.logger.info("MONTHLY REFRESH SUMMARY")
        self.logger.info("=" * 60)
        
        print(f"\nData Generation:")
        print(f"  Records: {self.report['data_generation']['records_generated']}")
        print(f"  Date Range: {self.report['data_generation']['date_range']}")
        
        print(f"\nData Append:")
        print(f"  Total Records: {self.report['data_append']['total_count']}")
        print(f"  Added: {self.report['data_append']['added_count']}")
        
        print(f"\nModel Training:")
        print(f"  Training Samples: {self.report['training']['training_samples']}")
        print(f"  Test Samples: {self.report['training']['test_samples']}")
        print(f"  Features: {self.report['training']['features']}")
        
        print(f"\nEvaluation Metrics:")
        for k, v in self.report['metrics'].items():
            print(f"  {k}: {v}")
        
        print(f"\nComparison with Previous:")
        if 'reason' in self.report['comparison']:
            print(f"  {self.report['comparison']['reason']}")
        else:
            print(f"  Improved: {self.report['comparison']['improved']}")
            for k, v in self.report['comparison']['metrics_change'].items():
                print(f"  {k}: {v['previous']} → {v['current']} ({v['pct_change']:+.1f}%)")
        
        print(f"\nFiles Generated:")
        for k, v in self.report['saved_files'].items():
            print(f"  {k}: {v}")
        
        print("\n" + "=" * 60)
        
        return report_file
    
    def run(self):
        """Run complete monthly refresh pipeline."""
        try:
            self.logger.info(f"Starting monthly refresh pipeline at {self.timestamp}")
            
            # Execute pipeline
            new_data, simulator = self.step1_generate_new_data()
            self.step2_append_data(simulator)
            fc = self.step3_retrain_model()
            metrics = self.step4_evaluate_model(fc)
            self.step5_compare_with_previous(metrics)
            self.step6_save_model(fc, metrics)
            report_file = self.step7_generate_report()
            
            self.logger.info(f"\n✓ Monthly refresh completed successfully!")
            self.logger.info(f"Report: {report_file}")
            
            return 0
        
        except Exception as e:
            self.logger.error(f"\n✗ Monthly refresh failed: {e}", exc_info=True)
            return 1


def main():
    """Main entry point."""
    pipeline = MonthlyRefreshPipeline()
    exit_code = pipeline.run()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
