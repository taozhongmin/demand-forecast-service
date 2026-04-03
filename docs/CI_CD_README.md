# CI/CD Setup for Demand Forecaster

This document describes the CI/CD pipeline setup for the Demand Forecaster model.

## 📋 Overview

The CI/CD pipeline automates:
- ✅ Code linting and formatting checks
- ✅ Unit test execution with coverage reports
- ✅ Model training and validation
- ✅ Performance metrics tracking
- ✅ Docker image building
- ✅ Model drift detection
- ✅ Production deployment

## 🏗️ Project Structure

```
demand-forecast/
├── .github/workflows/
│   └── ci-train-deploy.yml          # Main CI/CD pipeline
├── tests/
│   └── test_demand_forecaster.py    # Unit tests
├── models/                           # Trained models storage
│   ├── model_YYYYMMDD_HHMMSS.pkl    # Model weights
│   ├── metrics_YYYYMMDD_HHMMSS.json # Performance metrics
│   └── metadata_YYYYMMDD_HHMMSS.json# Model metadata
├── demand_forecaster.py             # Main forecaster class
├── model_manager.py                 # Model versioning & monitoring
├── requirements.txt                 # Python dependencies
├── Dockerfile                       # Container configuration
└── README.md                        # This file
```

## 🚀 Getting Started

### 1. Local Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run tests locally
pytest tests/ -v

# Run linting
black demand_forecaster.py
flake8 demand_forecaster.py
```

### 2. Push to GitHub

```bash
# Initialize git (if not already done)
git init
git add .
git commit -m "Initial commit with CI/CD setup"
git remote add origin https://github.com/taozhongmin/demand-forecast-service.git
git push -u origin main
```

### 3. GitHub Actions Activation

The CI/CD pipeline will automatically trigger on:
- **Push to `main` or `develop` branches** → Run full pipeline
- **Pull requests to `main`** → Run tests only
- **Daily at 2 AM UTC** → Schedule model training and drift detection

## 📊 Pipeline Stages

### Stage 1: Lint & Format Check
- Runs Black formatter check
- Runs Flake8 linter
- Runs Pylint for code quality

**When triggered:** Every push/PR

### Stage 2: Unit Tests
```bash
pytest tests/ -v --cov=. --cov-report=xml
```
- Tests data loading
- Tests feature engineering
- Tests model training
- Tests evaluation metrics
- Tests predictions

**When triggered:** Every push/PR (after lint passes)

### Stage 3: Train & Validate
- Trains the ensemble model
- Validates metrics against thresholds:
  - MAE ≤ 50.0
  - RMSE ≤ 70.0
  - MAPE ≤ 30.0
  - R² ≥ 0.5

**When triggered:** Scheduled daily + Push to main

**Artifacts saved:**
- `models/model_YYYYMMDD_HHMMSS.pkl` - Trained model
- `models/metrics_YYYYMMDD_HHMMSS.json` - Performance metrics
- `models/metadata_YYYYMMDD_HHMMSS.json` - Model metadata

### Stage 4: Docker Image Build
- Builds Docker container with trained model
- Caches layers for faster builds

**When triggered:** Push to main branch only

### Stage 5: Model Drift Detection
- Compares current metrics vs. previous run
- Alerts if drift detected:
  - R² decreased > 5%
  - Error metrics increased > 10%

**When triggered:** Scheduled daily

### Stage 6: Deploy
- Placeholder for production deployment
- Customize based on your target (AWS, Azure, K8s, etc.)

**When triggered:** Push to main branch

## 📈 Model Management

### Using ModelRegistry

```python
from model_manager import ModelRegistry

registry = ModelRegistry(models_dir="models")

# Save a trained model
version_id = registry.save_model(
    model=fc.model,
    metrics={
        "MAE": 45.2,
        "RMSE": 62.1,
        "MAPE": 18.5,
        "R2": 0.75
    },
    metadata={
        "model_type": "ensemble",
        "training_samples": 800,
        "feature_count": 45
    }
)
print(f"Model saved: {version_id}")

# Load latest model
model, metrics, metadata, version_id = registry.load_model()

# Compare models
models_info = registry.list_models()
comparison = registry.compare_models()
```

### Using ModelMonitor

```python
from model_manager import ModelMonitor

monitor = ModelMonitor(drift_threshold=0.1)  # 10% threshold

# Check for drift
drift_report = monitor.check_drift(
    current_metrics=new_metrics,
    baseline_metrics=old_metrics
)

if drift_report["drifted"]:
    print("Model drift detected!")
    for alert in drift_report["alerts"]:
        print(f"  ⚠️ {alert}")

# Get trend analysis
trend = monitor.get_drift_trend("MAE", lookback=10)
print(f"MAE trend: {trend['trend']}")
print(f"Current: {trend['current']:.2f} (±{trend['std']:.2f})")
```

## 🔧 Configuration

### .github/workflows/ci-train-deploy.yml

Edit performance thresholds:
```yaml
# Around line 177
thresholds = {
    'MAE': 50.0,      # Increase for higher tolerance
    'RMSE': 70.0,
    'MAPE': 30.0,
    'R2': 0.5         # Increase for stricter requirement
}
```

### model_manager.py

Configure drift detection:
```python
monitor = ModelMonitor(models_dir="models", drift_threshold=0.1)  # 10%
```

### .github/workflows/ci-train-deploy.yml

Modify training schedule (cron format):
```yaml
schedule:
  # Run daily at 2 AM UTC
  - cron: '0 2 * * *'
```

Common cron examples:
- `0 2 * * *` - Daily at 2 AM UTC
- `0 */6 * * *` - Every 6 hours
- `0 9 * * 1` - Monday at 9 AM UTC

## 📝 Running Tests Locally

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=. --cov-report=html

# Run specific test
pytest tests/test_demand_forecaster.py::TestModelTraining -v

# Run tests matching pattern
pytest tests/ -k "train" -v
```

## 🐳 Docker

### Build locally

```bash
docker build -t demand-forecaster:latest .
```

### Run container

```bash
docker run --rm \
  -v $(pwd)/sales_data:/app/sales_data \
  -v $(pwd)/models:/app/models \
  demand-forecaster:latest
```

### Push to registry

```bash
# Docker Hub
docker tag demand-forecaster:latest your-username/demand-forecaster:latest
docker push your-username/demand-forecaster:latest

# AWS ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker tag demand-forecaster:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/demand-forecaster:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/demand-forecaster:latest
```

## 🚨 Troubleshooting

### Tests fail locally but pass in CI

- Check Python version: `python --version` (should be 3.9+)
- Reinstall dependencies: `pip install -r requirements.txt --force-reinstall`
- Clear cache: `rm -rf .pytest_cache/ __pycache__/`

### Model training times out

- Adjust timeout in workflow (default: no timeout)
- Reduce training data size
- Reduce number of trees/estimators in model

### Metrics not improving

1. Check data quality in `tests/test_demand_forecaster.py`
2. Review feature engineering in `demand_forecaster.py`
3. Tune hyperparameters in `_build_model()`
4. Add more training data

### Docker build fails

- Check Python version in Dockerfile (3.9 recommended)
- Verify all files are included: `.dockerignore`
- Test locally before pushing: `docker build -t test .`

## 📊 Monitoring

### View workflow runs

Go to: `https://github.com/taozhongmin/demand-forecast-service/actions`

### View model artifacts

- Click on workflow run
- Scroll to "Artifacts" section
- Download `trained-models` ZIP file

### Monitor model drift

- Check workflow logs for drift alerts
- Review metrics JSON files in model artifacts
- Compare trends over time

## 🔐 Secrets Management (Optional)

If deploying to cloud services, add secrets:

1. Go to repository Settings → Secrets and variables → Actions
2. Add required secrets:
   - `AWS_ACCESS_KEY_ID`
   - `AWS_SECRET_ACCESS_KEY`
   - `DOCKER_USERNAME`
   - `DOCKER_PASSWORD`

3. Use in workflow:
   ```yaml
   - name: Login to Docker
     uses: docker/login-action@v2
     with:
       username: ${{ secrets.DOCKER_USERNAME }}
       password: ${{ secrets.DOCKER_PASSWORD }}
   ```

## 📚 Next Steps

1. **Customize deployment**: Edit the `deploy` job in workflow
2. **Add data validation**: Enhance tests for your data format
3. **Set alerts**: Configure GitHub notifications for failures
4. **Add monitoring**: Integrate with cloud monitoring (CloudWatch, Datadog, etc.)
5. **Performance optimization**: Profile and optimize model training

## 📞 Support

For issues or questions:
1. Check workflow logs in GitHub Actions
2. Review test output: `pytest tests/ -v --tb=short`
3. Check model metrics: `models/metrics_*.json`

## 📄 License

MIT License
