# Complete CI/CD Pipeline Setup Guide

## 🎯 Overview

Your demand forecasting CI/CD pipeline is now fully configured with enterprise-grade features:

✅ **Commit-level validation** (Every push)  
✅ **PR-level testing** (Pull requests)  
✅ **Model training & validation**  
✅ **WMAPE tracking by store/product**  
✅ **A/B testing framework**  
✅ **Model drift detection**  
✅ **Slack alerts & notifications**  
✅ **Dashboard data export** (QuickSight/Tableau)  
✅ **Baseline fallback models**  
✅ **Monthly automated refresh**  

---

## 📋 Pipeline Stages

### STAGE 1: Lint & Format (Every Commit)
- **Trigger:** `push` to any branch
- **Duration:** ~1-2 minutes
- **Tools:** Black, Flake8, Pylint
- **Output:** Code quality report
- **Fails if:** Code style violations

### STAGE 2: Unit Tests (Every Commit)
- **Trigger:** After lint passes
- **Duration:** ~2-3 minutes
- **Coverage:** 35+ unit tests for core functionality
- **Output:** `coverage.xml`, HTML report
- **Fails if:** Test fails or coverage < threshold

### STAGE 3: Data Validation (PR + Schedule only)
- **Trigger:** Pull request or scheduled jobs
- **Duration:** ~1 minute
- **Checks:**
  - Missing/duplicate columns
  - Null values detection
  - Numeric ranges validation
  - Categorical value validation
  - Statistical outlier detection
  - Data consistency checks
- **Output:** Validation report CSV

### STAGE 4: Integration Tests (PR only)
- **Trigger:** Pull request approval
- **Duration:** ~3-5 minutes
- **Tests:**
  - Data generation pipeline
  - Model training on new data
  - Metrics calculation
  - Multi-month pipeline
- **Fails if:** Integration test fails

### STAGE 5: Train & Validate Model (Push + Schedule)
- **Trigger:** Push to main or weekly schedule
- **Duration:** ~5-10 minutes
- **Steps:**
  1. Data validation
  2. Model training (Ensemble: RF 45%, GB 45%, Ridge 10%)
  3. Cross-validation evaluation
  4. WMAPE tracking by store/product
  5. Export predictions for dashboard
- **Metrics tracked:**
  - MAE (threshold: ≤50)
  - RMSE (threshold: ≤70)
  - WMAPE (threshold: ≤30%)
  - R² (threshold: ≥0.5)
  - By-store WMAPE
- **Output:** Model pickle, metrics JSON, dashboard CSVs

### STAGE 6: A/B Testing (Main push only)
- **Trigger:** Deploy to main branch
- **Duration:** ~5 minutes
- **Compares:** Baseline vs. candidate model
- **Decision logic:**
  - WMAPE improvement > 2% → **PROMOTE**
  - More stores improved than degraded → **PROMOTE**
  - Mixed results → **INVESTIGATE**
  - WMAPE degradation → **KEEP CURRENT**
- **Output:** A/B test report with recommendation

### STAGE 7: Docker Build (Main push only)
- **Trigger:** Main branch deployment
- **Duration:** ~3-5 minutes
- **Builds:** Docker image for model serving
- **Caches:** Layer caching for faster builds
- **Output:** Ready for registry push

### STAGE 8: Model Drift Detection (Weekly + Monthly)
- **Trigger:** Scheduled weekly/monthly jobs
- **Duration:** ~2 minutes
- **Detects:** Performance degradation > 10% error increase
- **Alerts:** Slack notification if drift found
- **Actions:** Can trigger manual review or auto-retrain

### STAGE 9: Deploy to Production (Main push only)
- **Trigger:** Successful tests + A/B test approval
- **Duration:** ~5 minutes
- **Steps:**
  1. Verify model performance
  2. Push Docker image to registry (configure in secrets)
  3. Update production endpoints
  4. Upload dashboard data to S3
  5. Smoke tests on production
- **Requires:** AWS credentials in GitHub secrets

### MONTHLY REFRESH (Automated)
- **Trigger:** 1st of month at 2 AM UTC (configurable)
- **Duration:** ~15-30 minutes
- **Steps:**
  1. Auto-detect latest data in CSV
  2. Generate next month synthetic data
  3. Retrain model on extended dataset
  4. Calculate WMAPE by store/product
  5. Detect data drift
  6. Generate monthly report
  7. Export to dashboard
  8. Send Slack notification
- **Cadence:** Can also trigger weekly

---

## 🔧 Configuration Setup

### 1. **GitHub Repository Secrets**

Add these secrets to `Settings → Secrets and variables → Actions`:

```
SLACK_WEBHOOK_URL = https://hooks.slack.com/services/YOUR/WEBHOOK/URL
AWS_ACCESS_KEY_ID = your-access-key
AWS_SECRET_ACCESS_KEY = your-secret-key
AWS_REGION = us-east-1
DOCKER_REGISTRY_USERNAME = your-docker-username
DOCKER_REGISTRY_PASSWORD = your-docker-password
```

### 2. **Slack Setup**

1. Go to your Slack workspace settings
2. Create incoming webhook:
   - Apps → Build → Create New App
   - From scratch → name your app
   - Enable Incoming Webhooks
   - Add New Webhook to Workspace
   - Copy the webhook URL
3. Add to GitHub secrets as `SLACK_WEBHOOK_URL`

### 3. **AWS S3 for Dashboard Data**

```bash
# Create S3 bucket for dashboard data
aws s3 mb s3://your-company-demand-forecast

# Configure bucket permissions (example policy)
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "quicksight.amazonaws.com"},
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::your-company-demand-forecast/*"
  }]
}
```

### 4. **QuickSight Dashboard Setup**

1. **Connect Data Source:**
   - AWS QuickSight console
   - New Data Set → S3
   - Configure Bucket: `s3://your-company-demand-forecast/`
   - Import metrics CSVs

2. **Create Dashboards:**

   **Dashboard 1: Store Performance**
   - KPI: Overall WMAPE (%)
   - Bar Chart: Top 10 Stores by WMAPE
   - Scatter: MAE vs RMSE by Store
   - Table: Store rankings

   **Dashboard 2: Prediction Accuracy**
   - Line Chart: Actual vs Predicted (over time)
   - Histogram: Error distribution
   - Trend: Accuracy improving/degrading
   - By-product breakdown

   **Dashboard 3: A/B Tests**
   - Comparison: Baseline vs Candidate WMAPE
   - Bar: Stores Improved vs Degraded
   - Timeline: Test history
   - Decision: Recommendation rationale

   **Dashboard 4: Data Quality**
   - KPI: Data Quality Score (0-100)
   - Table: Data issues found
   - Trend: Issue count over time
   - Heatmap: Issues by dimension

---

## 📊 New Modules

### `data_validator.py`
Comprehensive data quality checks before model training:
- Schema validation
- Null value detection
- Numeric range checking
- Categorical value validation
- Date continuity checks
- Business logic consistency
- Statistical outlier detection

**Usage:**
```python
from data_validator import validate_training_data
is_valid, summary = validate_training_data('sales_data/sales_data.csv')
```

### `metrics_tracker.py`
Track and calculate metrics by dimension:
- **WMAPE calculation** (weighted mean absolute percentage error)
- Metrics by store/product
- Alert generation
- Threshold enforcement
- Model version comparisons
- Trend analysis

**Usage:**
```python
from metrics_tracker import MetricsTracker
tracker = MetricsTracker()
report = tracker.generate_report(
    y_actual, y_predicted,
    dimensions={'Store': store_ids, 'Product': product_ids}
)
tracker.print_report(report)
```

### `slack_alerts.py`
Send alerts to Slack for monitoring:
- Metric alerts (with thresholds)
- Data quality issues
- Model drift detection
- A/B test results
- Monthly refresh status

**Usage:**
```python
from slack_alerts import SlackAlerts
SlackAlerts.send_metric_alert(
    metric_name='WMAPE',
    value=28.5,
    threshold=30,
    severity='warning'
)
```

### `ab_testing.py`
A/B testing framework:
- Compare baseline vs candidate model
- Group-level analysis (by store, product)
- Statistical significance testing
- Automated promotion decision
- Confidence scoring

**Usage:**
```python
from ab_testing import ABTest
ab = ABTest(baseline_name='Production', candidate_name='Ensemble')
result = ab.run(y_actual, y_baseline, y_candidate, group_by=store_ids)
ab.print_report(result)
```

### `baseline_model.py`
Statistical baseline models for fallback:
- **SeasonalBaseline:** Historical patterns by day/month
- **ExponentialSmoothing:** Trend smoothing
- **MovingAverage:** Simple N-day average
- **AdaptiveBaseline:** Hybrid approach

**Usage:**
```python
from baseline_model import get_baseline_model
baseline = get_baseline_model('adaptive')
baseline.fit(historical_data)
forecast = baseline.predict(steps_ahead=30)
```

### `dashboard_exporter.py`
Export metrics for dashboard visualization:
- Predictions vs actuals
- Metrics by store/product
- A/B test results
- Monthly summaries
- Data quality reports
- S3 upload support

**Usage:**
```python
from dashboard_exporter import DashboardExporter
exporter = DashboardExporter()
exporter.export_metrics_by_store(metrics, 'v1.0')
exporter.export_ab_test_results(test_result, 'weekly')
```

---

## 🚨 Alert Thresholds

### Data Quality
- Null values > 10% → Error
- Numeric outliers detected → Warning
- Date gaps > 7 days → Warning

### Model Performance
- WMAPE > 50% → Critical alert
- WMAPE > 30% → Warning
- MAE > 50 → Warning
- RMSE > 70 → Warning
- R² < 0.5 → Warning

### Model Drift
- Error increase > 10% → Warning alert
- Error increase > 20% → Critical alert
- Degradation in > 5 stores → Warning

### A/B Testing
- Improvement > 2% WMAPE → Promote
- More stores improved → Can promote
- Mixed results → Investigate
- Degradation → Keep current

---

## 📈 Monthly Refresh Workflow

**Runs 1st of month at 2 AM UTC:**

```
1. Auto-detect latest date in sales_data.csv
   ↓
2. Generate next month synthetic data (28 days)
   ↓
3. Append to training dataset
   ↓
4. Validate data quality
   ↓
5. Retrain model
   ↓
6. Calculate WMAPE by store/product
   ↓
7. Detect data drift (vs previous month)
   ↓
8. Compare with baseline model
   ↓
9. Generate monthly report (metrics, charts)
   ↓
10. Export to dashboard (S3)
   ↓
11. Send Slack notification with summary
   ↓
12. Archive previous model version
```

---

## 🔍 Monitoring & Troubleshooting

### Check Pipeline Status
- **GitHub:** Actions tab → See all workflow runs
- **Artifact:** Download models, reports, dashboard data
- **Logs:** Click on job to see detailed logs

### Common Issues

**Issue: Tests fail after data update**
- Run data validation: `pytest tests/test_data_validation.py -v`
- Check for new categorical values or outliers
- Review data quality report

**Issue: Model drift alert triggered**
- Check recent data for seasonal changes
- Compare WMAPE by store to find affected areas
- Consider retraining on fresh data

**Issue: A/B test says "keep current"**
- Review detailed metrics by store/product
- Check if candidate model has stability issues
- May need hyperparameter tuning

**Issue: Slack alerts not sending**
- Verify `SLACK_WEBHOOK_URL` secret is set
- Test webhook: `curl -X POST $WEBHOOK_URL -d '{"text":"Test"}'`

---

## 📚 Local Testing

Before committing to main branch:

```bash
# Install dependencies
pip install -r requirements.txt

# Run full pipeline locally
python -m pytest tests/ -v

# Validate data
python -c "from data_validator import validate_training_data; validate_training_data('sales_data/sales_data.csv')"

# Generate next month
python data_simulator.py --auto

# Run monthly refresh
python run_monthly_refresh.py

# Test Slack alerts locally (dry run)
python -c "
from slack_alerts import SlackAlerts
SlackAlerts.send_metric_alert('WMAPE', 25.5, 30, severity='warning', dry_run=True)
"
```

---

## 📞 Support

For issues or questions:
1. Check GitHub Actions logs
2. Run local tests to reproduce
3. Check dashboard CSV exports for data issues
4. Review Slack alerts for hints
5. Use `--verbose` flag on Python scripts for debug output

---

## 🎓 Next Steps

### Immediate (Week 1)
- [ ] Set up GitHub secrets
- [ ] Configure Slack webhook
- [ ] Push enhanced workflow
- [ ] Test on develop branch first
- [ ] Monitor first few runs

### Short-term (Week 2-3)
- [ ] Set up AWS S3 bucket
- [ ] Create QuickSight dashboards
- [ ] Configure Docker registry
- [ ] Set up model serving (API/Lambda)
- [ ] Train team on monitoring dashboards

### Medium-term (Month 2)
- [ ] Add A/B testing guardrails
- [ ] Implement automatic rollback
- [ ] Setup cost monitoring
- [ ] Archive old models to cheap storage
- [ ] Document runbooks for on-call

### Long-term (Month 3+)
- [ ] Advanced drift detection (Kolmogorov-Smirnov)
- [ ] Feature importance tracking
- [ ] Customer feedback loop integration
- [ ] Multi-model ensemble orchestration
- [ ] Real-time model serving (Lambda/SageMaker)

---

## ✨ Key Metrics to Monitor

**Measure Success By:**
- WMAPE < 25% (retail best-practice)
- Model retraining Success Rate > 99%
- Alert false positive rate < 5%
- Pipeline SLA: 15 min for full monthly refresh
- Data quality score > 95%
- A/B test confidence > 80%

---

**Last Updated:** 2024-02-01  
**Pipeline Version:** 2.0 (Enterprise)
