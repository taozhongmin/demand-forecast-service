# Monthly Data Refresh & Retraining Guide

## 📅 Overview

This guide explains how to:
1. **Generate** synthetic monthly data following your historical patterns
2. **Append** new data to your training set
3. **Automate** monthly model retraining
4. **Monitor** model performance over time
5. **Test** the entire pipeline locally

---

## 🚀 Quick Start

### Option A: Generate Data Manually (5 min)

```bash
# Generate data for a specific month
python data_simulator.py --mode generate --year 2024 --month 3 --output new_march_2024.csv

# Append to existing training data
python data_simulator.py --mode append --year 2024 --month 3 --input sales_data/sales_data.csv
```

### Option B: Full Monthly Refresh (10 min)

```bash
# Complete pipeline: generate → append → retrain → evaluate → save
python run_monthly_refresh.py
```

### Option C: Run Integration Tests (5 min)

```bash
# Validate data generation and model retraining
pytest tests/test_integration.py -v
```

---

## 📊 Data Simulator Features

The `data_simulator.py` learns patterns from your historical data:

✓ **Store-Product Seasonality** - Demand varies by store/product/day
✓ **Monthly Patterns** - Peak vs. off-peak periods
✓ **Price Elasticity** - Discounts increase demand
✓ **Promotion Impact** - +15% to +35% boost
✓ **Weather Effects** - Sunny/Rainy/Snowy impact
✓ **Realistic Noise** - ±15% random variation

### Generated Data Schema

```python
Date, Store ID, Product ID, Category, Region,
Inventory Level, Units Sold, Units Ordered,
Price, Discount, Weather Condition, Promotion,
Competitor Pricing, Seasonality, Epidemic, Demand
```

---

## 🔄 Monthly Refresh Workflow

### What `run_monthly_refresh.py` Does:

```
STEP 1: Generate new monthly data
   └─ Creates realistic data following historical patterns

STEP 2: Append to training set
   └─ adds new records to sales_data.csv

STEP 3: Retrain model
   └─ Trains ensemble model on all data

STEP 4: Evaluate performance
   └─ Calculates MAE, RMSE, MAPE, R², CV metrics

STEP 5: Compare with previous model
   └─ Checks if new model improved

STEP 6: Save versioned model
   └─ model_YYYYMMDD_HHMMSS.pkl
   └─ metrics_YYYYMMDD_HHMMSS.json
   └─ metadata_YYYYMMDD_HHMMSS.json

STEP 7: Generate report
   └─ report_YYYYMMDD_HHMMSS.json + monthly_refresh.log
```

### Output Files

After running, you'll have:

```
models/
├── model_20240301_023000.pkl          # Trained model
├── metrics_20240301_023000.json       # Performance metrics
├── metadata_20240301_023000.json      # Model info
└── report_20240301_023000.json        # Full report
```

### Report Structure

```json
{
  "data_generation": {
    "records_generated": 5600,
    "date_range": "2024-03-01 to 2024-03-28",
    "stores": 7,
    "products": 40
  },
  "data_append": {
    "original_count": 15000,
    "added_count": 5600,
    "total_count": 20600
  },
  "training": {
    "training_samples": 16480,
    "test_samples": 4120,
    "features": 45
  },
  "metrics": {
    "MAE": 42.5,
    "RMSE": 58.3,
    "MAPE": 16.2,
    "R2": 0.78,
    "CV_MAE": 43.1
  },
  "comparison": {
    "improved": true,
    "metrics_change": {
      "MAE": {
        "previous": 45.2,
        "current": 42.5,
        "change": -2.7,
        "pct_change": -6.0
      }
    }
  }
}
```

---

## 🗓️ Automation Options

### Option 1: GitHub Actions (Recommended)

Scheduled monthly runs with automatic model deployment:

```yaml
schedule:
  - cron: '0 2 1 * *'  # 1st of each month at 2 AM UTC
```

Add to `.github/workflows/ci-train-deploy.yml`:

```yaml
monthly-retrain:
  name: Monthly Refresh & Retrain
  runs-on: ubuntu-latest
  if: github.event_name == 'schedule'
  
  steps:
    - uses: actions/checkout@v3
    - uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    - run: pip install -r requirements.txt
    - run: python run_monthly_refresh.py
    - uses: actions/upload-artifact@v3
      with:
        name: monthly-models
        path: models/
        retention-days: 60
```

### Option 2: Linux Cron Job

```bash
# Add to crontab (runs 1st of month at 2 AM)
0 2 1 * * cd /path/to/demand-forecast && python run_monthly_refresh.py >> monthly_refresh.log 2>&1
```

### Option 3: Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger: Monthly, 1st day, 02:00
4. Set action:
   - Program: `python.exe`
   - Arguments: `run_monthly_refresh.py`
   - Start in: `/path/to/demand-forecast`

---

## 🧪 Testing & Validation

### Run Integration Tests

```bash
pytest tests/test_integration.py -v

# Test coverage:
# - Monthly data generation
# - Data schema validation
# - Value ranges verification
# - Model training on new data
# - Metrics calculation
# - Data drift detection
```

### Manual Testing Steps

```python
from data_simulator import MonthlyDataSimulator
from demand_forecaster import DemandForecaster

# Step 1: Generate new data
simulator = MonthlyDataSimulator('sales_data/sales_data.csv')
new_data = simulator.generate_month(2024, 3, num_days=28)
print(f"Generated {len(new_data)} records")

# Step 2: Verify data quality
print(f"Demand stats: mean={new_data['Demand'].mean():.2f}, std={new_data['Demand'].std():.2f}")
print(f"No NaN: {new_data.isnull().sum().sum() == 0}")
print(f"All positive: {(new_data['Demand'] > 0).all()}")

# Step 3: Simulate append
simulator.append_month('sales_data/sales_data.csv', 2024, 3)
total_records = len(pd.read_csv('sales_data/sales_data.csv'))
print(f"Total records after append: {total_records}")

# Step 4: Train and evaluate
fc = DemandForecaster(model_type='ensemble')
fc.load_data('sales_data/sales_data.csv')
fc.train()
metrics = fc.evaluate()
print(f"MAE: {metrics['MAE']}, R²: {metrics['R2']}")
```

---

## 📈 Monitoring Performance

### Compare Models Over Time

```python
from model_manager import ModelRegistry

registry = ModelRegistry('models')

# List all trained models
models = registry.list_models()
for m in models[-3:]:  # Last 3 months
    print(f"{m['version_id']}: MAE={m['metrics']['MAE']}, R²={m['metrics']['R2']}")

# Compare specific versions
comparison = registry.compare_models()
for version, changes in comparison['comparisons'].items():
    print(f"{version}:")
    for metric, change in changes.items():
        print(f"  {metric}: {change['pct_change']:+.1f}%")
```

### Track Drift

```python
from model_manager import ModelMonitor

monitor = ModelMonitor(drift_threshold=0.10)

# Get trend for MAE over last 10 months
trend = monitor.get_drift_trend('MAE', lookback=10)
print(f"MAE Trend: {trend['trend']}")
print(f"Current: {trend['current']:.2f} (±{trend['std']:.2f})")
```

---

## 🔧 Customization

### Change Data Generation Patterns

Edit `data_simulator.py`:

```python
# Adjust promotion impact (currently +15% to +35%)
promotion_multiplier = np.random.uniform(1.10, 1.30)  # Reduce to +10-30%

# Adjust weather impact
weather_multiplier = {
    'Sunny': 1.15,   # Increase from 1.1
    'Rainy': 0.85,   # Decrease from 0.9
    ...
}

# Adjust noise level (currently ±15%)
noise = np.random.normal(1.0, 0.10)  # Change to ±10%
```

### Adjust Retraining Schedule

In `.github/workflows/ci-train-deploy.yml`:

```yaml
schedule:
  - cron: '0 2 1 * *'    # 1st of month (current)
  - cron: '0 2 15 * *'   # 15th of month (bi-weekly)
  - cron: '0 2 * * 0'    # Weekly
```

### Change Model Type

In `run_monthly_refresh.py`:

```python
fc = DemandForecaster(model_type='ensemble')  # or 'random_forest', 'gradient_boosting'
```

---

## ⚠️ Troubleshooting

### Problem: Generated demand unrealistic

**Cause:** Historical data pattern extraction not working  
**Solution:**
```python
# Check historical data quality
simulator = MonthlyDataSimulator('sales_data/sales_data.csv')
print(simulator.store_product_patterns.head())
print(f"Baseline demand: {simulator.historical_data['Demand'].mean()}")
```

### Problem: Model performance degraded after new data

**Cause:** Data drift detected  
**Solution:**
```python
monitor = ModelMonitor()
drift_report = monitor.check_drift(new_metrics, old_metrics)
if drift_report['drifted']:
    print("Data drift detected. Review:")
    for alert in drift_report['alerts']:
        print(f"  - {alert}")
```

### Problem: Script runs out of memory with large data

**Solution:**
```bash
# Reduce data generation
python data_simulator.py --days 14  # Generate 2 weeks instead of 28 days

# Or process in batches
for month in range(1, 4):
    python run_monthly_refresh.py --month $month
```

### Problem: GitHub Actions workflow timeout

**Solution:**
```yaml
timeout-minutes: 30  # Add timeout in workflow
```

---

## 📋 File Structure

```
demand-forecast/
├── data_simulator.py                  # Generate synthetic data
├── run_monthly_refresh.py             # Full monthly pipeline
├── model_manager.py                   # Model versioning
├── demand_forecaster.py               # Main forecaster
├── models/                            # Versioned models
│   ├── model_*.pkl
│   ├── metrics_*.json
│   ├── metadata_*.json
│   └── report_*.json
├── sales_data/                        # Training data (updated monthly)
├── tests/
│   ├── test_demand_forecaster.py
│   ├── test_integration.py            # NEW: Integration tests
│   └── ...
├── .github/workflows/
│   └── ci-train-deploy.yml            # With monthly schedule
├── USAGE_EXAMPLES.py                  # This file
└── monthly_refresh.log                # Refresh logs
```

---

## ✅ Checklist: First Monthly Refresh

- [ ] Test `data_simulator.py` locally
- [ ] Run integration tests: `pytest tests/test_integration.py -v`
- [ ] Run full refresh: `python run_monthly_refresh.py`
- [ ] Verify models saved to `models/`
- [ ] Check report in .json files
- [ ] Verify model improved vs. previous
- [ ] Commit new model to git (or upload to cloud)
- [ ] Setup GitHub Actions schedule
- [ ] Test cron job (if using local scheduling)
- [ ] Document any custom data patterns discovered

---

## 📞 Questions?

Check:
1. `USAGE_EXAMPLES.py` - Practical code examples
2. `CI-CD-README.md` - Complete pipeline documentation
3. `monthly_refresh.log` - Detailed execution logs
4. Model reports - `models/report_*.json`

---

**Happy forecasting! 🎯**
