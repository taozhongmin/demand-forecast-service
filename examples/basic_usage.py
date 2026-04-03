"""
Test and Usage Guide: Monthly Data Simulator
=============================================

Quick Start Examples for Monthly Data Refresh
"""

# ============================================================
# EXAMPLE 1: Simple Monthly Data Generation
# ============================================================

"""
Generate data for February 2024 and save to new file:

    python data_simulator.py --mode generate --year 2024 --month 2 --output sales_data_feb_2024.csv
"""

# ============================================================
# EXAMPLE 2: Append Monthly Data to Existing CSV
# ============================================================

"""
Append data for February 2024 to existing sales_data.csv:

    python data_simulator.py --mode append --year 2024 --month 2 --input sales_data/sales_data.csv --output sales_data/sales_data.csv
"""

# ============================================================
# EXAMPLE 3: Run Full Monthly Refresh Pipeline
# ============================================================

"""
Complete pipeline that:
1. Generates new monthly data
2. Appends to training set
3. Retrains model
4. Evaluates performance
5. Compares with previous model
6. Saves versioned model
7. Generates report

    python run_monthly_refresh.py

Output:
- models/model_YYYYMMDD_HHMMSS.pkl
- models/metrics_YYYYMMDD_HHMMSS.json
- models/metadata_YYYYMMDD_HHMMSS.json
- models/report_YYYYMMDD_HHMMSS.json
- monthly_refresh.log
"""

# ============================================================
# EXAMPLE 4: Python Code - Generate Multiple Months
# ============================================================

"""
from data_simulator import MonthlyDataSimulator

# Initialize with existing data
simulator = MonthlyDataSimulator('sales_data/sales_data.csv')

# Generate month 1
data_jan = simulator.generate_month(2024, 1, num_days=28)
print(f"January: {len(data_jan)} records")

# Generate month 2  
data_feb = simulator.generate_month(2024, 2, num_days=28)
print(f"February: {len(data_feb)} records")

# Combine and save
combined = pd.concat([data_jan, data_feb])
combined.to_csv('new_months.csv', index=False)
"""

# ============================================================
# EXAMPLE 5: Python Code - Train Model on New Data
# ============================================================

"""
from data_simulator import MonthlyDataSimulator
from demand_forecaster import DemandForecaster

# Generate and append new month
simulator = MonthlyDataSimulator('sales_data/sales_data.csv')
simulator.append_month('sales_data/sales_data.csv', 2024, 2, num_days=28)

# Retrain model
fc = DemandForecaster(model_type='ensemble')
fc.load_data('sales_data/sales_data.csv')
fc.train()
metrics = fc.evaluate()

print(f"MAE: {metrics['MAE']}")
print(f"WMAPE: {metrics['MAPE']}%") 
print(f"R²: {metrics['R2']}")

# Generate predictions for next month
future = fc.predict_future(periods=30)
print(future)
"""

# ============================================================
# EXAMPLE 6: Test Your Simulator
# ============================================================

"""
Run integration tests to validate data generation:

    pytest tests/test_integration.py -v

Test coverage:
✓ Monthly data generation
✓ Data schema validation
✓ Value ranges (prices, discounts, etc.)
✓ Demand realism
✓ Data appending
✓ Training with new data
✓ Metrics validation
✓ Data drift detection
"""

# ============================================================
# EXAMPLE 7: Schedule Monthly Runs (Cron)
# ============================================================

"""
Add to /etc/crontab (Linux/Mac) to run on 1st of each month at 2 AM:

0 2 1 * * cd /path/to/demand-forecast && python run_monthly_refresh.py

Windows Task Scheduler:
1. Open Task Scheduler
2. Create Basic Task
3. Trigger: Monthly (1st day, 2:00 AM)
4. Action: Run program > python.exe
5. Arguments: C:\\path\\to\\run_monthly_refresh.py
6. Working directory: C:\\path\\to\\demand-forecast
"""

# ============================================================
# EXAMPLE 8: GitHub Actions - Monthly Retraining Job
# ============================================================

"""
Add to .github/workflows/ci-train-deploy.yml:

  monthly-retrain:
    name: Monthly Model Retraining
    runs-on: ubuntu-latest
    if: github.event_name == 'schedule'
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      
      - name: Install dependencies
        run: pip install -r requirements.txt
      
      - name: Run monthly refresh
        run: python run_monthly_refresh.py
      
      - name: Upload artifacts
        uses: actions/upload-artifact@v3
        with:
          name: monthly-models
          path: models/
      
      - name: Notify Slack
        if: always()
        uses: 8398a7/action-slack@v3
        with:
          status: ${{ job.status }}
          text: 'Monthly retrain: ${{ job.status }}'
          webhook_url: ${{ secrets.SLACK_WEBHOOK }}
"""

# ============================================================
# EXAMPLE 9: Monitor Data Quality During Simulation
# ============================================================

"""
import pandas as pd
from data_simulator import MonthlyDataSimulator

simulator = MonthlyDataSimulator('sales_data/sales_data.csv')

print("Historical Data Summary:")
print(f"  Date range: {simulator.historical_data['Date'].min()} to {simulator.historical_data['Date'].max()}")
print(f"  Stores: {simulator.historical_data['Store ID'].nunique()}")
print(f"  Products: {simulator.historical_data['Product ID'].nunique()}")
print(f"  Avg Demand: {simulator.historical_data['Demand'].mean():.2f}")
print(f"  Demand Std: {simulator.historical_data['Demand'].std():.2f}")

print("\\nGenerated Data Summary:")
new_data = simulator.generate_month(2024, 2)
print(f"  Records: {len(new_data)}")
print(f"  Avg Demand: {new_data['Demand'].mean():.2f}")
print(f"  Demand Std: {new_data['Demand'].std():.2f}")
print(f"  Avg Price: {new_data['Price'].mean():.2f}")
print(f"  Avg Discount: {new_data['Discount'].mean():.1f}%")

print("\\nData Quality Checks:")
print(f"  ✓ No NaN values: {new_data.isnull().sum().sum() == 0}")
print(f"  ✓ Demand > 0: {(new_data['Demand'] > 0).all()}")
print(f"  ✓ Price > 0: {(new_data['Price'] > 0).all()}")
print(f"  ✓ Valid dates: {new_data['Date'].max() > new_data['Date'].min()}")
"""

# ============================================================
# EXAMPLE 10: Compare Models Before/After New Data
# ============================================================

"""
from demand_forecaster import DemandForecaster
from model_manager import ModelRegistry
import json

registry = ModelRegistry('models')

# List all trained models
models = registry.list_models()
print(f"Available models: {len(models)}")

for m in models:
    print(f"\\n{m['version_id']}:")
    print(f"  Path: {m['path']}")
    print(f"  Metrics: {m['metrics']}")

# Compare last 2 models
if len(models) >= 2:
    comparison = registry.compare_models([
        models[-2]['version_id'],
        models[-1]['version_id']
    ])
    print(f"\\nComparison:")
    print(json.dumps(comparison, indent=2))
"""

# ============================================================
# TROUBLESHOOTING
# ============================================================

"""
Problem: Generated demand seems unrealistic
Solution:
- Check historical data distribution is correct
- Verify _generate_demand() logic
- Increase/decrease seasonality multiplier

Problem: Model performance degraded after new data
Solution:
- Check data quality in new month
- Compare historical vs. new data distributions
- Review feature engineering

Problem: High WMAPE (prediction error)
Solution:
- Add more historical data months
- Tune model hyperparameters
- Check for data drift

Problem: Script runs out of memory
Solution:
- Reduce num_days in generate_month()
- Process data in chunks
- Use smaller sample for testing
"""

# ============================================================
# FILE STRUCTURE AFTER MONTHLY REFRESH
# ============================================================

"""
demand-forecast/
├── models/
│   ├── model_20240301_023000.pkl          # Latest model
│   ├── metrics_20240301_023000.json       # Latest metrics
│   ├── metadata_20240301_023000.json      # Latest metadata
│   ├── report_20240301_023000.json        # Latest report
│   │
│   ├── model_20240201_023000.pkl          # Previous model
│   ├── metrics_20240201_023000.json       # Previous metrics
│   └── ...
├── sales_data/
│   └── sales_data.csv                     # Updated with new month
├── monthly_refresh.log                    # Refresh logs
└── ...
"""

print(__doc__)
