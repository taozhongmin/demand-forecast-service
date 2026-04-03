"""
Unit tests for DemandForecaster class.
Run with: pytest tests/test_demand_forecaster.py -v
"""

import pytest
import tempfile
import os
import numpy as np
import pandas as pd
from demand_forecaster import DemandForecaster


@pytest.fixture
def sample_data():
    """Generate minimal synthetic data for testing."""
    np.random.seed(42)
    dates = pd.date_range(start="2023-01-01", periods=100, freq="D")
    
    data = {
        "Date": dates,
        "Store ID": ["S001"] * 100,
        "Product ID": ["P0001"] * 100,
        "Category": ["Electronics"] * 100,
        "Region": ["North"] * 100,
        "Inventory Level": np.random.randint(50, 500, 100),
        "Units Sold": np.random.randint(10, 100, 100),
        "Units Ordered": np.random.randint(20, 150, 100),
        "Price": np.random.uniform(50, 200, 100),
        "Discount": np.random.uniform(0, 30, 100),
        "Weather Condition": ["Sunny"] * 100,
        "Promotion": [0, 1] * 50,
        "Competitor Pricing": np.random.uniform(45, 220, 100),
        "Seasonality": np.random.choice(["Peak", "Off-peak"], 100),
        "Epidemic": [0] * 100,
        "Demand": np.random.uniform(20, 150, 100),
    }
    return pd.DataFrame(data)


@pytest.fixture
def temp_csv(sample_data):
    """Create a temporary CSV file with sample data."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        sample_data.to_csv(f.name, index=False)
        temp_path = f.name
    yield temp_path
    os.remove(temp_path)


class TestDataLoading:
    """Tests for data loading functionality."""
    
    def test_load_data_basic(self, temp_csv):
        """Test basic data loading."""
        fc = DemandForecaster()
        fc.load_data(temp_csv)
        
        assert fc.df is not None
        assert len(fc.df) == 100
        assert "Demand" in fc.df.columns
    
    def test_load_data_sorting(self, temp_csv):
        """Test that data is sorted by date."""
        fc = DemandForecaster()
        fc.load_data(temp_csv)
        
        dates = fc.df["Date"].values
        assert np.all(dates[:-1] <= dates[1:]), "Data should be sorted by date"
    
    def test_missing_values_handling(self):
        """Test handling of missing values."""
        df = pd.DataFrame({
            "Date": pd.date_range("2023-01-01", periods=10),
            "Demand": [10, 20, np.nan, 40, 50, np.nan, 70, 80, 90, 100],
        })
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            df.to_csv(f.name, index=False)
            temp_path = f.name
        
        try:
            fc = DemandForecaster(target_col="Demand", date_col="Date")
            fc.load_data(temp_path)
            # Forward fill should remove NaN values
            assert fc.df["Demand"].isnull().sum() == 0
        finally:
            os.remove(temp_path)


class TestFeatureEngineering:
    """Tests for feature engineering."""
    
    def test_feature_engineering_creates_features(self, temp_csv):
        """Test that feature engineering creates new features."""
        fc = DemandForecaster()
        fc.load_data(temp_csv)
        
        df_feat = fc._engineer_features()
        
        # Check that new features were created
        assert "year" in df_feat.columns
        assert "month" in df_feat.columns
        assert "day_of_week" in df_feat.columns
        assert "demand_lag_1" in df_feat.columns
        assert len(df_feat.columns) > len(fc.df.columns)
    
    def test_feature_engineering_no_nan(self, temp_csv):
        """Test that feature engineering removes NaN values."""
        fc = DemandForecaster()
        fc.load_data(temp_csv)
        
        df_feat = fc._engineer_features()
        
        # No NaN values should remain
        assert df_feat.isnull().sum().sum() == 0


class TestModelTraining:
    """Tests for model training."""
    
    def test_train_ensemble_model(self, temp_csv):
        """Test training with ensemble model."""
        fc = DemandForecaster(model_type="ensemble")
        fc.load_data(temp_csv)
        fc.train()
        
        assert fc.model is not None
        assert fc.X_train is not None
        assert fc.y_train is not None
        assert len(fc.X_train) > 0
    
    def test_train_random_forest_model(self, temp_csv):
        """Test training with random forest model."""
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(temp_csv)
        fc.train()
        
        assert fc.model is not None
        assert hasattr(fc.model, "predict")
    
    def test_train_requires_data(self):
        """Test that train() requires data to be loaded first."""
        fc = DemandForecaster()
        
        with pytest.raises(RuntimeError):
            fc.train()


class TestEvaluation:
    """Tests for model evaluation."""
    
    def test_evaluate_returns_metrics(self, temp_csv):
        """Test that evaluate() returns metrics."""
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(temp_csv)
        fc.train()
        
        metrics = fc.evaluate()
        
        assert "MAE" in metrics
        assert "RMSE" in metrics
        assert "MAPE" in metrics
        assert "R2" in metrics
        assert all(isinstance(v, (int, float)) for v in metrics.values())
    
    def test_metrics_are_non_negative(self, temp_csv):
        """Test that metrics are non-negative."""
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(temp_csv)
        fc.train()
        
        metrics = fc.evaluate()
        
        assert metrics["MAE"] >= 0
        assert metrics["RMSE"] >= 0
        assert metrics["MAPE"] >= 0


class TestPrediction:
    """Tests for future predictions."""
    
    def test_predict_future_shape(self, temp_csv):
        """Test that predict_future returns correct shape."""
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(temp_csv)
        fc.train()
        
        periods = 10
        future = fc.predict_future(periods=periods)
        
        assert len(future) == periods
        assert "date" in future.columns
        assert "predicted_demand" in future.columns
    
    def test_predict_future_all_positive(self, temp_csv):
        """Test that predictions are non-negative."""
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(temp_csv)
        fc.train()
        
        future = fc.predict_future(periods=10)
        
        assert all(future["predicted_demand"] >= 0)


class TestSegmentAnalysis:
    """Tests for segment analysis."""
    
    def test_segment_analysis_returns_dataframe(self, temp_csv):
        """Test that segment_analysis returns a DataFrame."""
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(temp_csv)
        fc.train()
        
        summary = fc.segment_analysis()
        
        assert isinstance(summary, pd.DataFrame)
        assert "Category_label" in summary.columns
        assert "actual_mean" in summary.columns
        assert "predicted_mean" in summary.columns


class TestModelTypes:
    """Tests for different model types."""
    
    @pytest.mark.parametrize("model_type", ["random_forest", "gradient_boosting", "ridge", "ensemble"])
    def test_model_types_train_successfully(self, temp_csv, model_type):
        """Test that all model types train successfully."""
        fc = DemandForecaster(model_type=model_type)
        fc.load_data(temp_csv)
        fc.train()
        
        assert fc.model is not None
        metrics = fc.evaluate()
        assert "MAE" in metrics


class TestInvalidInputs:
    """Tests for handling invalid inputs."""
    
    def test_invalid_model_type(self, temp_csv):
        """Test that invalid model_type raises error."""
        fc = DemandForecaster(model_type="invalid_model")
        fc.load_data(temp_csv)
        
        with pytest.raises(ValueError):
            fc.train()
    
    def test_evaluate_without_training(self, temp_csv):
        """Test that evaluate() without training raises error."""
        fc = DemandForecaster()
        fc.load_data(temp_csv)
        
        with pytest.raises(RuntimeError):
            fc.evaluate()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
