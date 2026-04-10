#!/usr/bin/env python
"""
Quick Test: Auto-detect Latest Data and Generate Next Month
===========================================================

This script demonstrates the new --auto functionality that:
1. Reads current sales_data.csv
2. Finds the latest date in the data
3. Automatically generates data for the next month
4. Appends it to the CSV

Run with:
  python test_auto_mode.py
"""

import os
import sys
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pandas as pd
from data_simulator import MonthlyDataSimulator


def main():
    print("\n" + "=" * 70)
    print("  AUTO MODE TEST: Read Latest Data & Generate Next Month")
    print("=" * 70)
    
    # Data file path
    data_file = 'sales_data/sales_data.csv'
    
    # Check if file exists
    if not os.path.exists(data_file):
        print(f"\n✗ Error: {data_file} not found")
        print("  Please ensure you have sales_data.csv in the sales_data/ directory")
        return 1
    
    # Read current data
    print(f"\n1. Reading current data from {data_file}...")
    df = pd.read_csv(data_file, parse_dates=['Date'])
    print(f"   ✓ Loaded {len(df):,} records")
    print(f"   Date range: {df['Date'].min().date()} to {df['Date'].max().date()}")
    
    # Initialize simulator
    print(f"\n2. Initializing simulator...")
    simulator = MonthlyDataSimulator(data_file)
    
    # Get latest date
    print(f"\n3. Finding latest date...")
    latest_date = simulator.get_latest_date()
    print(f"   Latest date: {latest_date.date()}")
    
    # Get next month
    print(f"\n4. Calculating next month...")
    year, month = simulator.get_next_month(latest_date)
    print(f"   Next month: {year}-{month:02d}")
    
    # Generate next month data
    print(f"\n5. Generating synthetic data for next month...")
    new_data, year, month = simulator.generate_next_month_auto(data_file, num_days=28)
    print(f"   ✓ Generated {len(new_data):,} records")
    print(f"   Date range: {new_data['Date'].min().date()} to {new_data['Date'].max().date()}")
    
    # Show sample of new data
    print(f"\n6. Sample of generated data (first 5 rows):")
    print(new_data.head())
    
    # Show statistics
    print(f"\n7. Generated Data Statistics:")
    print(f"   Demand: mean={new_data['Demand'].mean():.2f}, std={new_data['Demand'].std():.2f}")
    print(f"   Price: mean={new_data['Price'].mean():.2f}, std={new_data['Price'].std():.2f}")
    print(f"   Discount: mean={new_data['Discount'].mean():.1f}%, max={new_data['Discount'].max():.1f}%")
    print(f"   Promotion rate: {new_data['Promotion'].sum()} / {len(new_data)} ({new_data['Promotion'].mean()*100:.1f}%)")
    
    # Option to append
    print(f"\n8. Would you like to append this data to {data_file}?")
    print(f"   This will add {len(new_data):,} records (total will be {len(df) + len(new_data):,})")
    response = input("\n   Enter 'yes' to append (y/n): ").strip().lower()
    
    if response in ['y', 'yes']:
        print(f"\n9. Appending data...")
        
        # Append
        combined = pd.concat([df, new_data], ignore_index=True)
        combined = combined.sort_values('Date').reset_index(drop=True)
        
        # Save
        combined.to_csv(data_file, index=False)
        print(f"   ✓ Saved to {data_file}")
        print(f"   ✓ Total records: {len(combined):,}")
        print(f"   ✓ New date range: {combined['Date'].min().date()} to {combined['Date'].max().date()}")
        
        print("\n" + "=" * 70)
        print("  SUCCESS! Data appended and ready for model retraining.")
        print("=" * 70)
    else:
        print("\n   Skipped appending. No changes made to the data file.")
    
    return 0


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
