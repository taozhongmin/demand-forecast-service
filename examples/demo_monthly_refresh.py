"""
Demo Script: Monthly Refresh Process
====================================
This script demonstrates the complete monthly refresh workflow.
Run with: python demo_monthly_refresh.py
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pandas as pd
import numpy as np


def print_header(title):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def demo_step1_generate_data():
    """Step 1: Generate synthetic monthly data."""
    print_header("STEP 1: GENERATE SYNTHETIC MONTHLY DATA")
    
    print("Simulating data generation for March 2024...")
    
    from data_simulator import MonthlyDataSimulator
    
    # Use the actual sales_data if available, or create demo data
    sales_data_path = 'sales_data/sales_data.csv'
    
    if not Path(sales_data_path).exists():
        print(f"✗ File not found: {sales_data_path}")
        print("  Creating demo data for demonstration...")
        
        # Create minimal demo data
        demo_data = {
            "Date": pd.date_range(start="2023-01-01", periods=100, freq="D"),
            "Store ID": ["S001"] * 100,
            "Product ID": ["P0001"] * 100,
            "Category": ["Electronics"] * 100,
            "Region": ["North"] * 100,
            "Inventory Level": np.random.randint(50, 500, 100),
            "Units Sold": np.random.randint(10, 100, 100),
            "Units Ordered": np.random.randint(20, 150, 100),
            "Price": np.random.uniform(50, 200, 100),
            "Discount": np.random.uniform(0, 30, 100),
            "Weather Condition": np.random.choice(["Sunny", "Rainy", "Cloudy"], 100),
            "Promotion": np.random.choice([0, 1], 100),
            "Competitor Pricing": np.random.uniform(45, 220, 100),
            "Seasonality": np.random.choice(["Peak", "Off-peak"], 100),
            "Epidemic": [0] * 100,
            "Demand": np.random.uniform(20, 150, 100),
        }
        demo_df = pd.DataFrame(demo_data)
        
        # Save demo data
        os.makedirs('sales_data', exist_ok=True)
        demo_df.to_csv(sales_data_path, index=False)
        print(f"✓ Created demo data: {sales_data_path}")
    
    # Initialize simulator
    simulator = MonthlyDataSimulator(sales_data_path)
    
    # Generate new month
    print("\nGenerating data for March 2024...")
    new_data = simulator.generate_month(2024, 3, num_days=28)
    
    print(f"✓ Generated {len(new_data):,} records")
    print(f"✓ Date range: {new_data['Date'].min().date()} to {new_data['Date'].max().date()}")
    print(f"✓ Stores: {new_data['Store ID'].nunique()}")
    print(f"✓ Products: {new_data['Product ID'].nunique()}")
    print(f"\nDemand Statistics:")
    print(f"  Mean: {new_data['Demand'].mean():.2f}")
    print(f"  Std:  {new_data['Demand'].std():.2f}")
    print(f"  Min:  {new_data['Demand'].min():.2f}")
    print(f"  Max:  {new_data['Demand'].max():.2f}")
    
    return simulator, sales_data_path


def demo_step2_append_data(simulator, data_path):
    """Step 2: Append data to training set."""
    print_header("STEP 2: APPEND DATA TO TRAINING SET")
    
    original_size = len(pd.read_csv(data_path))
    print(f"Original records: {original_size:,}")
    
    print("Appending March 2024 data...")
    simulator.append_month(data_path, 2024, 3, num_days=28)
    
    new_size = len(pd.read_csv(data_path))
    added = new_size - original_size
    
    print(f"✓ Added: {added:,} records")
    print(f"✓ Total: {new_size:,} records")
    
    return new_size


def demo_step3_train_model(data_path):
    """Step 3: Train model on updated data."""
    print_header("STEP 3: TRAIN MODEL ON UPDATED DATA")
    
    from demand_forecaster import DemandForecaster
    
    print("Loading data...")
    fc = DemandForecaster(model_type='random_forest')
    fc.load_data(data_path)
    
    print(f"✓ Loaded {len(fc.df):,} records")
    print(f"✓ Date range: {fc.df['Date'].min().date()} to {fc.df['Date'].max().date()}")
    
    print("\nTraining model...")
    fc.train()
    
    print(f"✓ Model trained")
    print(f"✓ Features: {len(fc.feature_names)}")
    print(f"✓ Training samples: {len(fc.X_train):,}")
    print(f"✓ Test samples: {len(fc.X_test):,}")
    
    return fc


def demo_step4_evaluate_model(fc):
    """Step 4: Evaluate model."""
    print_header("STEP 4: EVALUATE MODEL")
    
    print("Evaluating on test set...")
    metrics = fc.evaluate()
    
    print(f"\n✓ Evaluation Complete:")
    for k, v in metrics.items():
        unit = "%" if k == "MAPE" else ""
        print(f"  {k:<8}: {v}{unit}")
    
    return metrics


def demo_step5_save_model(fc, metrics):
    """Step 5: Save model and metrics."""
    print_header("STEP 5: SAVE MODEL")
    
    os.makedirs('demo_models', exist_ok=True)
    
    import pickle
    import json
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save model
    model_file = f'demo_models/model_{timestamp}.pkl'
    with open(model_file, 'wb') as f:
        pickle.dump(fc.model, f)
    print(f"✓ Model saved: {model_file}")
    
    # Save metrics
    metrics_file = f'demo_models/metrics_{timestamp}.json'
    with open(metrics_file, 'w') as f:
        json.dump(metrics, f, indent=2)
    print(f"✓ Metrics saved: {metrics_file}")
    
    # Save metadata
    metadata = {
        'version': timestamp,
        'model_type': fc.model_type,
        'training_samples': len(fc.X_train),
        'test_samples': len(fc.X_test),
        'features': len(fc.feature_names),
    }
    metadata_file = f'demo_models/metadata_{timestamp}.json'
    with open(metadata_file, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"✓ Metadata saved: {metadata_file}")


def demo_step6_display_summary():
    """Step 6: Display summary."""
    print_header("MONTHLY REFRESH COMPLETE!")
    
    print("✓ All steps executed successfully!")
    print("\nGenerated files:")
    print("  - demo_models/model_*.pkl          (Trained model)")
    print("  - demo_models/metrics_*.json       (Performance metrics)")
    print("  - demo_models/metadata_*.json      (Model metadata)")
    print("  - sales_data/sales_data.csv        (Updated training data)")


def main():
    """Run complete demo."""
    print("\n")
    print("╔═" + "═" * 68 + "═╗")
    print("║" + " " * 68 + " ║")
    print("║" + "  DEMAND FORECASTER MONTHLY REFRESH DEMO".center(68) + " ║")
    print("║" + " " * 68 + " ║")
    print("╚═" + "═" * 68 + "═╝")
    
    try:
        # Run through all steps
        simulator, data_path = demo_step1_generate_data()
        demo_step2_append_data(simulator, data_path)
        fc = demo_step3_train_model(data_path)
        metrics = demo_step4_evaluate_model(fc)
        demo_step5_save_model(fc, metrics)
        demo_step6_display_summary()
        
        print("\n" + "=" * 70)
        print("Next Steps:")
        print("=" * 70)
        print("1. Review demo models in demo_models/")
        print("2. Run integration tests: pytest tests/test_integration.py -v")
        print("3. Use run_monthly_refresh.py for production monthly refreshes")
        print("4. Setup GitHub Actions for automated scheduling")
        print("=" * 70 + "\n")
        
        return 0
    
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
