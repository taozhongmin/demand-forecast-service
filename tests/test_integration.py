"""
Integration Test Suite for Demand Forecaster
=============================================
Tests with new monthly data to ensure pipeline handles data correctly.

Run with: pytest tests/test_integration.py -v
"""

import pytest
import tempfile
import os
import pandas as pd
import numpy as np
from datetime import datetime
from demand_forecaster import DemandForecaster
from data_simulator import MonthlyDataSimulator


@pytest.fixture
def sample_data_csv():
    """Create a sample CSV file for testing."""
    data = {
        "Date": pd.date_range(start="2023-01-01", periods=300, freq="D"),
        "Store ID": ["S001"] * 300,
        "Product ID": ["P0001"] * 300,
        "Category": ["Electronics"] * 300,
        "Region": ["North"] * 300,
        "Inventory Level": np.random.randint(50, 500, 300),
        "Units Sold": np.random.randint(10, 100, 300),
        "Units Ordered": np.random.randint(20, 150, 300),
        "Price": np.random.uniform(50, 200, 300),
        "Discount": np.random.uniform(0, 30, 300),
        "Weather Condition": np.random.choice(["Sunny", "Rainy", "Cloudy"], 300),
        "Promotion": np.random.choice([0, 1], 300),
        "Competitor Pricing": np.random.uniform(45, 220, 300),
        "Seasonality": np.random.choice(["Peak", "Off-peak"], 300),
        "Epidemic": [0] * 300,
        "Demand": np.random.uniform(20, 150, 300),
    }
    
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        pd.DataFrame(data).to_csv(f.name, index=False)
        temp_path = f.name
    
    yield temp_path
    os.remove(temp_path)


@pytest.fixture
def simulator(sample_data_csv):
    """Initialize data simulator."""
    return MonthlyDataSimulator(sample_data_csv)


class TestMonthlyDataGeneration:
    """Test monthly data generation."""
    
    def test_generate_month_creates_data(self, simulator):
        """Test that month generation creates data."""
        new_data = simulator.generate_month(2024, 2, num_days=28)
        
        assert len(new_data) > 0
        assert new_data['Date'].dt.year.unique()[0] == 2024
        assert new_data['Date'].dt.month.unique()[0] == 2
        assert 'Demand' in new_data.columns
    
    def test_generated_data_has_all_columns(self, simulator):
        """Test that generated data has all required columns."""
        new_data = simulator.generate_month(2024, 2)
        
        required_cols = [
            'Date', 'Store ID', 'Product ID', 'Category', 'Region',
            'Inventory Level', 'Units Sold', 'Units Ordered',
            'Price', 'Discount', 'Weather Condition', 'Promotion',
            'Competitor Pricing', 'Seasonality', 'Epidemic', 'Demand'
        ]
        
        for col in required_cols:
            assert col in new_data.columns
    
    def test_generated_demand_is_positive(self, simulator):
        """Test that generated demand values are positive."""
        new_data = simulator.generate_month(2024, 2)
        
        assert (new_data['Demand'] > 0).all()
    
    def test_generated_prices_are_reasonable(self, simulator):
        """Test that generated prices are within reasonable range."""
        new_data = simulator.generate_month(2024, 2)
        
        # Prices should be > 0 and < 1000
        assert (new_data['Price'] > 0).all()
        assert (new_data['Price'] < 1000).all()
    
    def test_discount_ranges(self, simulator):
        """Test that discounts are within 0-100%."""
        new_data = simulator.generate_month(2024, 2)
        
        assert (new_data['Discount'] >= 0).all()
        assert (new_data['Discount'] <= 100).all()
    
    def test_units_sold_less_than_demand(self, simulator):
        """Test that units sold is typically less than demand."""
        new_data = simulator.generate_month(2024, 2)
        
        # Most units sold should be < demand (some supply constraints)
        ratio = (new_data['Units Sold'] / new_data['Demand']).mean()
        assert 0.5 < ratio < 1.0


class TestMonthlyDataAppend:
    """Test appending monthly data."""
    
    def test_append_increases_records(self, sample_data_csv, simulator):
        """Test that appending increases record count."""
        original_count = len(pd.read_csv(sample_data_csv))
        
        simulator.append_month(sample_data_csv, 2024, 2, num_days=28)
        
        new_count = len(pd.read_csv(sample_data_csv))
        assert new_count > original_count
    
    def test_appended_data_maintains_schema(self, sample_data_csv, simulator):
        """Test that appended data maintains schema."""
        original_df = pd.read_csv(sample_data_csv)
        original_cols = set(original_df.columns)
        
        simulator.append_month(sample_data_csv, 2024, 2, num_days=28)
        
        new_df = pd.read_csv(sample_data_csv)
        new_cols = set(new_df.columns)
        
        assert original_cols == new_cols


class TestTrainingWithNewData:
    """Test model training with newly generated data."""
    
    def test_train_with_new_monthly_data(self, sample_data_csv, simulator):
        """Test that model can train on new monthly data."""
        # Append new month
        simulator.append_month(sample_data_csv, 2024, 2, num_days=28)
        
        # Train model
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(sample_data_csv)
        fc.train()
        
        assert fc.model is not None
        assert len(fc.X_train) > 0
    
    def test_evaluation_metrics_valid(self, sample_data_csv, simulator):
        """Test that evaluation metrics are valid on new data."""
        simulator.append_month(sample_data_csv, 2024, 2, num_days=28)
        
        fc = DemandForecaster(model_type="ensemble")
        fc.load_data(sample_data_csv)
        fc.train()
        metrics = fc.evaluate()
        
        assert 'MAE' in metrics
        assert metrics['MAE'] >= 0
        assert metrics['R2'] > 0  # Should have some predictive power


class TestDataDrift:
    """Test data drift detection between months."""
    
    def test_demand_statistics_across_months(self, simulator):
        """Test that demand statistics exist across months."""
        month1 = simulator.generate_month(2024, 1, num_days=28)
        month2 = simulator.generate_month(2024, 2, num_days=28)
        
        # Both months should have demand
        assert month1['Demand'].mean() > 0
        assert month2['Demand'].mean() > 0
        
        # Statistics should be comparable
        ratio = month2['Demand'].mean() / month1['Demand'].mean()
        assert 0.5 < ratio < 2.0  # Reasonable variation
    
    def test_target_distribution_preserved(self, simulator):
        """Test that target distribution is preserved across months."""
        data_samples = []
        
        for month in [1, 2, 3]:
            data = simulator.generate_month(2024, month, num_days=28)
            data_samples.append(data['Demand'].std())
        
        # Standard deviations should be similar
        mean_std = np.mean(data_samples)
        for std in data_samples:
            ratio = std / mean_std
            assert 0.5 < ratio < 2.0


class TestMonthlyRetrainingWorkflow:
    """Test complete monthly retraining workflow."""
    
    def test_full_retraining_pipeline(self, sample_data_csv, simulator):
        """Test complete monthly retraining pipeline."""
        # Month 1: Train initial model
        simulator.append_month(sample_data_csv, 2024, 1, num_days=28)
        
        fc1 = DemandForecaster(model_type="ensemble")
        fc1.load_data(sample_data_csv)
        fc1.train()
        metrics1 = fc1.evaluate()
        
        assert metrics1['MAE'] > 0
        
        # Month 2: Add data and retrain
        simulator.append_month(sample_data_csv, 2024, 2, num_days=28)
        
        fc2 = DemandForecaster(model_type="ensemble")
        fc2.load_data(sample_data_csv)
        fc2.train()
        metrics2 = fc2.evaluate()
        
        assert metrics2['MAE'] > 0
        
        # Both training should work without errors
        assert fc2.model is not None
    
    def test_batch_monthly_training(self, sample_data_csv, simulator):
        """Test training across multiple months."""
        base_csv = sample_data_csv
        
        # Simulate 3 months of data
        for month in [1, 2, 3]:
            simulator.append_month(base_csv, 2024, month, num_days=28)
        
        # Train model on all months
        fc = DemandForecaster(model_type="random_forest")
        fc.load_data(base_csv)
        fc.train()
        
        metrics = fc.evaluate()
        assert metrics is not None
        assert len(fc.y_test) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
