# 📁 Folder Organization Guide

This document explains the folder structure and recommends how to organize the Demand Forecast project.

## Recommended Organization

```
demand-forecast/
├── README.md                          # ⭐ Main project README
├── requirements.txt                   # Python dependencies
├── Dockerfile                         # Container configuration
├── setup.py                           # (Optional) Python package setup
│
├── 🔧 CORE MODULES (Keep in root for easy imports)
├── demand_forecaster.py               # Main forecasting engine
├── data_validator.py                  # Data validation
├── metrics_tracker.py                 # Performance tracking
├── ab_testing.py                      # A/B testing framework
├── baseline_model.py                  # Baseline models
├── model_manager.py                   # Model management
├── slack_alerts.py                    # Slack notifications
├── dashboard_exporter.py              # Dashboard exports
├── data_simulator.py                  # Data generation
│
├── 📚 DOCUMENTATION (Move to docs/)
├── docs/
│   ├── SETUP_GUIDE.md                 # Installation & setup
│   ├── CI_CD_README.md                # CI/CD pipeline docs
│   ├── MONTHLY_REFRESH.md             # Monthly workflow
│   ├── ARCHITECTURE.md                # System architecture
│   └── TROUBLESHOOTING.md             # Common issues
│
├── 🎯 EXAMPLES (Move to examples/)
├── examples/
│   ├── basic_forecasting.py           # Quick start example
│   ├── model_comparison.py            # A/B testing example
│   ├── data_validation_example.py     # Data validation
│   ├── slack_alerts_example.py        # Slack integration
│   └── dashboard_export_example.py    # Dashboard prep
│
├── 🧪 TESTING
├── tests/
│   ├── test_demand_forecaster.py      # Forecaster tests
│   ├── test_data_validation.py        # Validation tests
│   ├── test_integration.py            # Integration tests
│   └── conftest.py                    # Pytest fixtures
│
├── 📊 DATA & MODELS
├── sales_data/
│   ├── sales_data.csv                 # Training data
│   └── README.md                      # Data format docs
├── models/                            # Trained models (Git ignored)
│   └── .gitkeep                       # Keep directory in Git
├── dashboard_data/                    # Exports for dashboards
│   └── .gitkeep
│
├── ⚙️ DEPLOYMENT
├── .github/
│   └── workflows/
│       ├── ci-train-deploy.yml        # Classic CI/CD
│       └── enhanced-cicd.yml          # Enhanced 9-stage pipeline
│
├── 📋 PROJECT ROOT
├── .gitignore                         # Git ignore rules
├── .dockerignore                      # Docker ignore rules
└── LICENSE                            # MIT License
```

## How to Use This Guide

### Option 1: Quick Organization (Recommended for GitHub)

If you haven't pushed yet:

```bash
# Create directories
mkdir docs examples

# Move documentation to docs/
mv COMPLETE_SETUP_GUIDE.md docs/SETUP_GUIDE.md
mv CI-CD-README.md docs/CI_CD_README.md
mv MONTHLY_REFRESH_README.md docs/MONTHLY_REFRESH.md

# Move examples to examples/
mv USAGE_EXAMPLES.py examples/basic_usage.py
mv test_auto_mode.py examples/
mv demo_monthly_refresh.py examples/

# Verify structure
ls -la
```

### Option 2: Current Structure (As-Is)

Keep files in root directory. This is actually fine for smaller projects and is very common in data science repos.

**Pros:**
- Simpler file structure
- Easier imports
- Faster development

**Cons:**
- Root directory gets crowded
- Harder to navigate as project grows

### Option 3: Modular Package Structure

Create a `src/` directory for all modules:

```bash
mkdir src
mv demand_forecaster.py data_validator.py metrics_tracker.py ... src/
# Create src/__init__.py
touch src/__init__.py
```

**Pros:**
- Professional package structure
- Cleaner root directory
- Scalable

**Cons:**
- Slightly more complex imports
- Need to install package in dev mode

---

## 📂 Directory Details

### `/` (Root)
- **Keep here:** Core Python modules, README, requirements.txt, Dockerfile
- **Why:** Easy to import in tests and examples

### `/docs`
- **Keep here:** All documentation files (guides, API docs, architecture)
- **Examples:** SETUP_GUIDE.md, CI_CD_README.md, TROUBLESHOOTING.md

### `/examples`
- **Keep here:** Example scripts and demos
- **Examples:** basic_forecasting.py, a/b_testing_example.py

### `/tests`
- **Keep here:** All test files
- **Pattern:** `test_*.py` for pytest discovery

### `/sales_data`
- **Keep here:** Training/test datasets
- **Pattern:** Add .gitkeep to keep empty directory in Git

### `/models`
- **Keep here:** Trained model files (ignored by Git)
- **Pattern:** `model_YYYYMMDD_HHMMSS.pkl`, `metrics_*.json`

### `/dashboard_data`
- **Keep here:** Exported CSV files for dashboards
- **Pattern:** Auto-generated, Git ignored

### `/.github/workflows`
- **Keep here:** GitHub Actions workflow files
- **Pattern:** `.yml` files for automation

---

## ✅ Pre-Push Checklist

Before pushing to GitHub:

- [ ] Update README.md (✅ Already done!)
- [ ] Create docs/ folder and move documentation
- [ ] Create examples/ folder and move examples
- [ ] Verify .gitignore covers all generated files
- [ ] Ensure models/ has .gitkeep file
- [ ] Ensure Dashboard_data/ has .gitkeep file
- [ ] Check that sales_data/.csv is in .gitignore except sales_data/sales_data.csv
- [ ] Verify all imports work from root or src/

### Quick Commands

```bash
# Add .gitkeep files
touch models/.gitkeep
touch dashboard_data/.gitkeep
touch sales_data/.gitkeep

# Verify git status
git status

# Check what would be committed
git add .
git status

# Create docs folder
mkdir docs
mv COMPLETE_SETUP_GUIDE.md docs/SETUP_GUIDE.md
mv CI-CD-README.md docs/CI_CD_README.md
mv MONTHLY_REFRESH_README.md docs/MONTHLY_REFRESH.md

# Create examples folder
mkdir examples
mv USAGE_EXAMPLES.py examples/
mv test_auto_mode.py examples/
mv demo_monthly_refresh.py examples/

# Verify structure looks good
tree -L 2 -I '__pycache__|*.pyc'
```

---

## 📝 GitHub Repository Files

**Essential files for GitHub:**
- ✅ README.md (main entry point)
- ✅ requirements.txt (dependencies)
- ✅ .gitignore (ignore patterns)
- ✅ .github/workflows/ (CI/CD)
- ✅ LICENSE (MIT)
- ✅ Dockerfile (optional but recommended)

**Documentation:**
- docs/SETUP_GUIDE.md
- docs/CI_CD_README.md
- docs/CONTRIBUTING.md (optional)

**Code:**
- All .py modules
- tests/ directory
- examples/ directory

**Data:**
- sales_data/sales_data.csv (example data)
- models/.gitkeep (empty, for storage)

**Ignored (won't be pushed):**
- models/*.pkl
- models/*.json
- dashboard_data/*.csv
- __pycache__/
- venv/
- .env

---

## 🚀 GitHub Repository Setup

1. **Create repo on GitHub**
   - Name: `demand-forecast`
   - Description: "Production-ready demand forecasting ML system"
   - Add README: No (we have it locally)
   - License: MIT

2. **Push to remote**
   ```bash
   cd demand-forecast
   git remote add origin https://github.com/your-username/demand-forecast.git
   git branch -M main
   git push -u origin main
   ```

3. **Add GitHub Secrets** (Settings → Secrets and variables → Actions)
   - SLACK_WEBHOOK_URL
   - AWS_ACCESS_KEY_ID
   - AWS_SECRET_ACCESS_KEY
   - DOCKER_REGISTRY_USERNAME
   - DOCKER_REGISTRY_PASSWORD

4. **Enable Actions**
   - Settings → Actions → General
   - Allow all actions and reusable workflows

---

## 📊 Final Structure Check

Run this to verify your structure is production-ready:

```python
import os
from pathlib import Path

# Check required files
required_files = [
    'README.md',
    'requirements.txt',
    'Dockerfile',
    '.gitignore',
    'demand_forecaster.py',
    'data_validator.py',
    'metrics_tracker.py',
    'tests/test_demand_forecaster.py',
]

for file in required_files:
    if Path(file).exists():
        print(f"✅ {file}")
    else:
        print(f"❌ {file} - MISSING")

# Check directories
dirs = ['tests', 'sales_data', 'models', '.github']
for dir in dirs:
    if Path(dir).exists():
        print(f"✅ {dir}/")
    else:
        print(f"❌ {dir}/ - MISSING")
```

---

## 🎯 Recommended Final Structure for Your Repository

Based on your project, here's what I recommend:

```
demand-forecast/
├── README.md                          ✅ COMPREHENSIVE PROJECT README
├── requirements.txt
├── Dockerfile
├── .gitignore                         ✅ UPDATED
├── LICENSE (MIT)
│
├── 📁 Core Modules (Keep in root)
├── demand_forecaster.py
├── data_validator.py
├── metrics_tracker.py
├── ab_testing.py
├── baseline_model.py
├── model_manager.py
├── slack_alerts.py
├── dashboard_exporter.py
├── data_simulator.py
│
├── 📁 docs/                           ← Create & move documentation
│   ├── SETUP_GUIDE.md
│   ├── CI_CD_README.md
│   └── MONTHLY_REFRESH.md
│
├── 📁 examples/                       ← Create & move examples
│   ├── basic_forecasting.py
│   ├── a_b_testing_example.py
│   ├── test_auto_mode.py
│   └── demo_monthly_refresh.py
│
├── 📁 tests/
│   ├── test_demand_forecaster.py
│   ├── test_data_validation.py
│   └── test_integration.py
│
├── 📁 sales_data/
│   ├── sales_data.csv
│   └── .gitkeep
│
├── 📁 models/
│   └── .gitkeep
│
├── 📁 dashboard_data/
│   └── .gitkeep
│
├── 📁 .github/workflows/
│   ├── ci-train-deploy.yml
│   └── enhanced-cicd.yml
│
└── 📁 outputs/  (optional, for demo outputs)
```

---

## ⚡ Quick Start Commands

```bash
# 1. Organize folders (if going with Option 1)
mkdir docs examples
mv COMPLETE_SETUP_GUIDE.md docs/SETUP_GUIDE.md
mv CI-CD-README.md docs/CI_CD_README.md
mv MONTHLY_REFRESH_README.md docs/MONTHLY_REFRESH.md
mv USAGE_EXAMPLES.py examples/
mv test_auto_mode.py examples/
mv demo_monthly_refresh.py examples/

# 2. Add .gitkeep files
touch models/.gitkeep dashboard_data/.gitkeep

# 3. Verify everything
git status

# 4. Stage and commit
git add .
git commit -m "Organize project structure for GitHub"

# 5. Push to remote
git push -u origin main
```

---

## 💡 Pro Tips

1. **Keep modules in root** - Python data science projects commonly keep modules in root for easy access and testing
2. **Use .gitkeep** - Keeps empty directories in Git
3. **Update .gitignore** - Make sure generated files (models, outputs) aren't tracked
4. **Document everything** - Put all docs in docs/ folder for cleaner root
5. **Examples matter** - examples/ folder helps new users get started

---

This organization keeps your project:
- ✅ Clean and professional
- ✅ Easy to navigate
- ✅ Production-ready for GitHub
- ✅ Scalable as it grows
- ✅ Following Python best practices

Good luck with your GitHub push! 🚀
