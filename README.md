# 📊 Demand Forecasting Engine

A production-ready demand forecasting system for retail companies with automated model training, CI/CD integration, data validation, and intelligent alerting.

**Built for:** Retail operations teams working with Python 3.9+  
**License:** MIT  
**Status:** ✅ Production-Ready  

---

## 🎯 What This Project Does

This is a **complete end-to-end demand forecasting solution** featuring:

### ✨ Core Capabilities

- **🤖 Machine Learning Forecasting**
  - Ensemble model: Random Forest (45%) + Gradient Boosting (45%) + Ridge (10%)
  - Automatic hyperparameter tuning
  - Cross-validation with time-series split
  - Feature engineering for retail patterns

- **📈 Retail-Specific Metrics**
  - WMAPE (Weighted Mean Absolute Percentage Error) - the retail standard
  - Store-level and product-level performance tracking
  - Seasonality and promotional impact detection
  - Trend analysis and forecasting accuracy

- **✅ Data Quality Assurance**
  - Automated data validation (schema, ranges, nulls)
  - Outlier detection
  - Business logic consistency checks
  - Data quality scoring (0-100%)

- **🔀 A/B Testing Framework**
  - Compare production vs. candidate models
  - Group-level analysis (by store, product, region)
  - Statistical significance testing
  - Auto-promotion decision engine

- **📉 Model Drift Detection**
  - Continuous performance monitoring
  - Automated degradation alerts
  - Baseline comparison tracking
  - Fallback to statistical models

- **🎯 Baseline Models (Safety Net)**
  - Seasonal baseline: Historical patterns
  - Exponential smoothing: Trend-based
  - Moving average: Simple N-day average
  - Adaptive hybrid approach

- **📊 Dashboard Integration**
  - Export metrics for AWS QuickSight
  - Tableau-compatible CSV exports
  - Monthly performance summaries
  - Store/product rankings

- **🔔 Slack Integration**
  - Real-time metric alerts
  - Data quality notifications
  - Model drift warnings
  - A/B test results
  - Monthly refresh status

- **🤖 Automated Workflows**
  - Monthly full retraining (1st of month)
  - Auto-detection of latest data
  - Next month synthetic data generation
  - Scheduled drift detection

### 🚀 Enterprise Features

- **CI/CD Pipeline** (GitHub Actions)
  - 9-stage automated deployment workflow
  - Lint/format checks on every commit
  - Unit + integration tests on PRs
  - A/B testing before production
  - Docker containerization

- **Model Management**
  - Version tracking with timestamps
  - Rollback on degradation
  - Performance comparison
  - Metadata and lineage tracking

- **Scalable Architecture**
  - Docker support
  - AWS S3 integration
  - Serverless-ready (Lambda)
  - Multi-store/multi-product support

---

## 📁 Project Structure

```
demand-forecast/
├── README.md                              # This file
├── requirements.txt                       # Python dependencies
├── Dockerfile                             # Container configuration
├── .gitignore & .dockerignore            # Git ignore rules
│
├── 🔧 CORE MODULES
├── demand_forecaster.py                   # Main ML forecasting engine (500+ lines)
├── data_validator.py                      # Data quality checks (400+ lines)
├── metrics_tracker.py                     # WMAPE & performance tracking (450+ lines)
├── ab_testing.py                          # A/B testing framework (450+ lines)
├── baseline_model.py                      # Statistical baseline models (350+ lines)
├── model_manager.py                       # Model versioning & registry
├── slack_alerts.py                        # Slack notifications (400+ lines)
├── dashboard_exporter.py                  # Dashboard data export (400+ lines)
│
├── 🔄 DATA & SIMULATION
├── data_simulator.py                      # Synthetic data generation
├── test_auto_mode.py                      # Auto-detection testing
│
├── 📅 SCHEDULING & ORCHESTRATION
├── run_monthly_refresh.py                 # Monthly retraining pipeline (7 steps)
├── demo_monthly_refresh.py                # Demo version with examples
│
├── 📚 DOCUMENTATION
├── COMPLETE_SETUP_GUIDE.md                # Full setup & configuration
├── CI-CD-README.md                        # GitHub Actions pipeline docs
├── MONTHLY_REFRESH_README.md              # Monthly workflow documentation
├── USAGE_EXAMPLES.py                      # Code examples and patterns
│
├── 🧪 TESTS
├── tests/
│   ├── test_demand_forecaster.py          # 35+ unit tests
│   ├── test_data_validation.py            # 40+ validation tests
│   └── test_integration.py                # Integration tests
│
├── 📊 DATA & MODELS
├── sales_data/
│   └── sales_data.csv                     # Training dataset (15 features)
├── models/                                # Trained models directory
├── dashboard_data/                        # Exported dashboard CSVs
│
├── ⚙️ DEPLOYMENT
└── .github/workflows/
    ├── ci-train-deploy.yml                # Classic CI/CD pipeline
    └── enhanced-cicd.yml                  # 9-stage enhanced pipeline
```

---

## 🚀 Quick Start

### 1. Installation

```bash
# Clone repository
git clone https://github.com/your-username/demand-forecast.git
cd demand-forecast

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Train Your First Model

```bash
python -c "
from demand_forecaster import DemandForecaster

# Load and train
forecaster = DemandForecaster(model_type='ensemble')
forecaster.load_data('sales_data/sales_data.csv')
forecaster.train()

# Evaluate
metrics = forecaster.evaluate(cv=True)
print(f'WMAPE: {metrics[\"wmape\"]:.2f}%')

# Predict
future = forecaster.predict_future(days=30)
print(f'30-day forecast shape: {future.shape}')
"
```

### 3. Check Data Quality

```bash
python -c "
from data_validator import validate_training_data
is_valid, summary = validate_training_data('sales_data/sales_data.csv')
print(f'Valid: {is_valid}')
print(f'Issues: {summary[\"num_errors\"]} errors, {summary[\"num_warnings\"]} warnings')
"
```

### 4. Track Metrics by Store

```bash
python -c "
import pandas as pd
from metrics_tracker import MetricsTracker
from demand_forecaster import DemandForecaster

fc = DemandForecaster()
fc.load_data('sales_data/sales_data.csv')
fc.train()

df = pd.read_csv('sales_data/sales_data.csv', parse_dates=['Date'])
y_pred = fc.model.predict(fc.X_test)

tracker = MetricsTracker()
report = tracker.generate_report(
    fc.y_test, y_pred,
    dimensions={'Store': df.loc[fc.X_test.index, 'Store ID']}
)
tracker.print_report(report)
"
```

### 5. Generate Next Month Data

```bash
# Auto-detect latest data and generate next month
python data_simulator.py --auto

# Or manually specify year and month
python data_simulator.py --year 2024 --month 3 --num-days 28
```

---

## 📊 Input Data Format

Expected CSV file with these 15 columns:

| Column | Type | Example | Purpose |
|--------|------|---------|---------|
| Date | datetime | 2024-01-01 | Time index |
| Store ID | string | S001 | Store identifier |
| Product ID | string | P0001 | Product identifier |
| Category | string | Electronics | Product category |
| Region | string | North | Geographic region |
| Inventory Level | int | 250 | Current inventory |
| Units Sold | int | 45 | Historical sales |
| Units Ordered | int | 100 | Incoming stock |
| Price | float | 99.99 | Selling price |
| Discount | float | 15 | Discount % (0-100) |
| Weather Condition | string | Sunny | Weather (Sunny/Rainy/Cloudy) |
| Promotion | int | 1 | Promotion active (0/1) |
| Competitor Pricing | float | 102.50 | Market price |
| Seasonality | string | Peak | Season (Peak/Off-peak) |
| Epidemic | int | 0 | Supply disruption (0/1) |
| Demand | float | 42.5 | Target variable (units/revenue) |

---

## 📈 Output & Metrics

### Model Predictions
- 30-day future forecast
- Prediction intervals (80%, 95% confidence)
- Store/product level forecasts
- Seasonality-adjusted estimates

### Performance Metrics (Calculated Automatically)

| Metric | Best | Acceptable | Poor | Used For |
|--------|------|------------|------|----------|
| WMAPE (%) | <20 | 20-30 | >50 | Retail accuracy |
| MAE | <30 | 30-50 | >100 | Absolute error |
| RMSE | <50 | 50-70 | >100 | Squared error |
| R² | >0.7 | 0.5-0.7 | <0.5 | Variance explained |

### Dashboard Exports (CSV)
- Predictions vs. Actuals (by date)
- Metrics by Store (ranking)
- Metrics by Product (ranking)
- A/B Test Results
- Monthly Summaries
- Data Quality Reports

---

## 🔄 CI/CD Pipeline (9 Stages)

Fully automated GitHub Actions pipeline on every push:

```
COMMIT → STAGE 1: Lint & Format
         ↓
         STAGE 2: Unit Tests (35+ tests)
         ↓
PULL REQUEST → STAGE 3: Data Validation
              STAGE 4: Integration Tests
              ↓
MERGE TO MAIN → STAGE 5: Train Model + WMAPE Tracking
                STAGE 6: A/B Testing (auto promotion)
                STAGE 7: Docker Build
                STAGE 8: Deploy
                ↓
MONTHLY (1st of month) → Auto-generate data + Full retrain + Drift detection
```

**Features:**
- ✅ Lint on every commit (Black, Flake8, Pylint)
- ✅ Unit tests with coverage reporting
- ✅ Data validation before training
- ✅ A/B testing with auto-promotion
- ✅ Model drift detection
- ✅ Slack notifications
- ✅ Docker containerization
- ✅ Monthly automated refresh

---

## 🎯 Key Thresholds

### Data Quality
- **ERROR:** Null values > 10% in numeric columns
- **WARNING:** Numeric outliers detected (IQR method)
- **WARNING:** Date gaps > 7 days
- **WARNING:** Categorical values out of expected range

### Model Performance
- **THRESHOLD:** WMAPE < 30% (required to deploy)
- **WARNING:** WMAPE 30-50% (monitor)
- **CRITICAL:** WMAPE > 50% (investigate)

### A/B Testing
- **PROMOTE:** WMAPE improvement > 2%
- **PROMOTE:** More stores improved than degraded
- **INVESTIGATE:** Mixed results (some better, some worse)
- **KEEP:** WMAPE degradation detected

### Model Drift
- **WARNING:** Error increase > 10%
- **CRITICAL:** Error increase > 20%
- **WARNING:** Performance degradation in > 5 stores

---

## 🚨 Alerts & Notifications

All alerts sent to Slack (configurable):

### Data Quality Alerts
- Missing columns
- High null rate
- Invalid categorical values
- Statistical anomalies

### Model Performance Alerts
- WMAPE threshold exceeded
- Metrics degradation
- Prediction failures
- Loss of training data

### Model Drift Alerts
- Performance degradation detected
- Store-level drift by product
- Recommended actions (retrain, investigate)

### A/B Test Alerts
- Promotion decision (auto-promote vs. keep vs. investigate)
- Stores improved/degraded count
- Statistical significance results

---

## 📚 Detailed Documentation

| Document | Purpose |
|----------|---------|
| [COMPLETE_SETUP_GUIDE.md](COMPLETE_SETUP_GUIDE.md) | Full installation, configuration, and deployment guide |
| [CI-CD-README.md](CI-CD-README.md) | GitHub Actions pipeline setup and troubleshooting |
| [MONTHLY_REFRESH_README.md](MONTHLY_REFRESH_README.md) | Monthly retraining workflow details |
| [USAGE_EXAMPLES.py](USAGE_EXAMPLES.py) | 10+ code examples and patterns |

---

## 🔧 Technology Stack

**Language:** Python 3.9+

**Core Libraries:**
- `scikit-learn` - ML models (Random Forest, Gradient Boosting, Ridge)
- `pandas` - Data manipulation
- `numpy` - Numerical computations
- `matplotlib` - Visualization

**DevOps:**
- `Docker` - Containerization
- `GitHub Actions` - CI/CD automation
- `pytest` - Testing framework
- `black`, `flake8`, `pylint` - Code quality

**Integration:**
- `requests` - Slack webhooks
- `boto3` - AWS S3 support
- `joblib` - Model serialization

---

## 📊 Use Cases

### 1. **Retail Store Forecasting**
```python
# Forecast demand for each store
forecaster = DemandForecaster()
forecaster.load_data('sales_data.csv')
forecaster.train()

# Get store-specific predictions
store_forecast = forecaster.segment_analysis(dimension='Store ID')
```

### 2. **Product-Level Planning**
```python
# Track metrics by product
report = tracker.generate_report(
    y_actual, y_predicted,
    dimensions={'Product': product_ids}
)
```

### 3. **A/B Testing New Models**
```python
# Compare old vs. new model
ab_test = ABTest()
result = ab_test.run(y_actual, old_preds, new_preds)
print(result['recommendation'])  # 'promote', 'keep', or 'investigate'
```

### 4. **Data Quality Gates**
```python
# Validate before training
is_valid, summary = validate_training_data('data.csv')
if not is_valid:
    send_alert("Data quality issues detected")
```

### 5. **Monthly Automated Refresh**
```bash
# Runs every 1st of month automatically
# 1. Auto-generates next month data
# 2. Retrains model
# 3. Checks drift
# 4. Exports dashboard data
# 5. Sends Slack report
python run_monthly_refresh.py
```

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=. --cov-report=html

# Specific test file
pytest tests/test_demand_forecaster.py -v

# Data validation tests only
pytest tests/test_data_validation.py -v
```

**Test Coverage:**
- 35+ unit tests for forecasting logic
- 40+ data validation tests
- Integration tests for full pipeline
- 90%+ code coverage target

---

## 🐳 Docker Deployment

```bash
# Build Docker image
docker build -t demand-forecast:latest .

# Run container
docker run -v $(pwd)/sales_data:/app/sales_data \
           -v $(pwd)/models:/app/models \
           demand-forecast:latest \
           python run_monthly_refresh.py

# Push to registry
docker tag demand-forecast:latest your-registry/demand-forecast:latest
docker push your-registry/demand-forecast:latest
```

---

## 📈 Performance Expectations

Typical performance on retail sales data:

```
Dataset Size: 10,000-50,000 records
Time Range: 1-2 years of daily data
Training Time: 30-120 seconds
Prediction Time: <1 second
Memory Usage: 500 MB - 2 GB
CPU Requirement: 2+ cores recommended

Expected Accuracy (WMAPE):
  Cold start: 30-40%
  After 2-3 months: 20-25%
  Mature model (6+ months): 15-20%
```

---

## 🔐 Security & Best Practices

- ✅ Data validation gates (no garbage in/out)
- ✅ Model versioning for rollback
- ✅ A/B testing before production
- ✅ Automated drift detection
- ✅ Slack alerts for monitoring
- ✅ Baseline fallback models
- ✅ CI/CD with staging environment
- ✅ Docker containerization for consistency

---

## 🤝 Contributing

1. Create feature branch: `git checkout -b feature/new-model`
2. Make changes and add tests
3. Run linter: `black *.py && flake8 *.py`
4. Run tests: `pytest tests/ -v`
5. Submit PR to `develop` branch
6. After approval, merge to `main`

---

## 📞 Support & Troubleshooting

| Issue | Solution |
|-------|----------|
| **Test failures** | Run `pytest tests/ -v` locally first |
| **Data validation fails** | Check data schema, null values, and ranges |
| **WMAPE too high** | More training data or feature engineering needed |
| **Model drift alert** | Check for seasonal changes or data quality issues |
| **Slack alerts not working** | Verify webhook URL in GitHub secrets |

---

## 📋 Roadmap

- [ ] Real-time API endpoint (Flask/FastAPI)
- [ ] Advanced drift detection (Kolmogorov-Smirnov test)
- [ ] Feature importance tracking
- [ ] Customer feedback integration
- [ ] Multi-model ensemble orchestration
- [ ] Serverless deployment (AWS Lambda)
- [ ] Advanced forecasting (Prophet, ARIMA)

---

## 📄 License

MIT License - See LICENSE file for details

---

## 🎓 Learning Resources

- ML Model Training: See `demand_forecaster.py`
- Data Validation: See `data_validator.py` + tests
- Metrics Tracking: See `metrics_tracker.py`
- A/B Testing: See `ab_testing.py`
- CI/CD Setup: See `.github/workflows/enhanced-cicd.yml`
- Usage Examples: See `USAGE_EXAMPLES.py`

---

**Built with ❤️ for retail demand forecasting**

Last Updated: 2024-02-01  
Version: 2.0 (Enterprise Edition)
