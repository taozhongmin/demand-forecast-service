"""
tests/test_data_validation.py
=============================
Comprehensive data validation tests to catch bad data before training.

Run with: pytest tests/test_data_validation.py -v
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import tempfile
import os

from data_validator import DataValidator, validate_training_data


@pytest.fixture
def valid_data():
    """Create valid test data."""
    dates = pd.date_range(start='2023-01-01', periods=1000, freq='D')
    
    return pd.DataFrame({
        'Date': dates,
        'Store ID': np.random.choice(['S001', 'S002', 'S003'], 1000),
        'Product ID': np.random.choice(['P0001', 'P0002', 'P0003'], 1000),
        'Category': np.random.choice(['Electronics', 'Clothing', 'Home'], 1000),
        'Region': np.random.choice(['North', 'South', 'East'], 1000),
        'Inventory Level': np.random.randint(50, 500, 1000),
        'Units Sold': np.random.randint(10, 100, 1000),
        'Units Ordered': np.random.randint(20, 150, 1000),
        'Price': np.random.uniform(50, 500, 1000),
        'Discount': np.random.uniform(0, 30, 1000),
        'Weather Condition': np.random.choice(['Sunny', 'Rainy', 'Cloudy'], 1000),
        'Promotion': np.random.choice([0, 1], 1000),
        'Competitor Pricing': np.random.uniform(45, 520, 1000),
        'Seasonality': np.random.choice(['Peak', 'Off-peak'], 1000),
        'Epidemic': np.random.choice([0, 1], 1000),
        'Demand': np.random.uniform(50, 300, 1000),
    })


class TestDataValidatorBasic:
    """Basic validation tests."""
    
    def test_valid_data_passes(self, valid_data):
        """Test that valid data passes all checks."""
        validator = DataValidator(valid_data, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert is_valid
        assert len(errors) == 0
    
    def test_missing_columns(self, valid_data):
        """Test detection of missing columns."""
        df = valid_data.drop(columns=['Demand'])
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert not is_valid
        assert any('Missing' in str(e) for e in errors)
    
    def test_null_values_detection(self, valid_data):
        """Test detection of null values."""
        df = valid_data.copy()
        df.loc[0:10, 'Units Sold'] = np.nan
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('null' in str(w).lower() for w in warnings)
    
    def test_high_null_percentage_errors(self):
        """Test that >10% nulls in numeric column is an error."""
        df = pd.DataFrame({
            'Date': pd.date_range('2023-01-01', periods=100),
            'Units Sold': [np.nan] * 15 + [10] * 85,
            'Store ID': ['S001'] * 100,
            'Product ID': ['P001'] * 100,
            'Category': ['Electronics'] * 100,
            'Region': ['North'] * 100,
            'Inventory Level': [100] * 100,
            'Units Ordered': [50] * 100,
            'Price': [100] * 100,
            'Discount': [5] * 100,
            'Weather Condition': ['Sunny'] * 100,
            'Promotion': [0] * 100,
            'Competitor Pricing': [105] * 100,
            'Seasonality': ['Peak'] * 100,
            'Epidemic': [0] * 100,
            'Demand': [80] * 100,
        })
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert not is_valid
        assert any('null' in str(e).lower() for e in errors)


class TestNumericRanges:
    """Test numeric range validation."""
    
    def test_negative_price_detection(self, valid_data):
        """Test that negative prices are detected."""
        df = valid_data.copy()
        df.loc[0:5, 'Price'] = -10
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('Price' in str(w) and ('exceed' in str(w).lower() or '<' in str(w)) 
                   for w in warnings)
    
    def test_discount_over_100(self, valid_data):
        """Test that discounts >100% are detected."""
        df = valid_data.copy()
        df.loc[0:5, 'Discount'] = 150
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('Discount' in str(w) and '>' in str(w) for w in warnings)
    
    def test_unreasonable_inventory(self, valid_data):
        """Test that extremely high inventory is flagged."""
        df = valid_data.copy()
        df.loc[0:10, 'Inventory Level'] = 50000
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('Inventory' in str(w) for w in warnings)


class TestCategoricalValues:
    """Test categorical value validation."""
    
    def test_invalid_weather_condition(self, valid_data):
        """Test detection of invalid weather values."""
        df = valid_data.copy()
        df.loc[0:5, 'Weather Condition'] = 'InvalidWeather'
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('Weather' in str(w) for w in warnings)
    
    def test_invalid_category(self, valid_data):
        """Test detection of invalid category values."""
        df = valid_data.copy()
        df.loc[0:2, 'Category'] = 'InvalidCategory'
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('Category' in str(w) for w in warnings)
    
    def test_invalid_promotion_values(self, valid_data):
        """Test detection of invalid promotion values."""
        df = valid_data.copy()
        df.loc[0:3, 'Promotion'] = 2
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('Promotion' in str(w) for w in warnings)


class TestDateValidation:
    """Test date validation."""
    
    def test_future_dates_warning(self, valid_data):
        """Test that future dates trigger warning."""
        df = valid_data.copy()
        df.loc[0:5, 'Date'] = pd.Timestamp.now() + timedelta(days=30)
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('future' in str(w).lower() for w in warnings)
    
    def test_date_gaps_warning(self):
        """Test detection of large date gaps."""
        dates = pd.date_range('2023-01-01', periods=10, freq='D').tolist()
        # Add a 30-day gap
        dates.extend(pd.date_range('2023-02-10', periods=10, freq='D'))
        
        df = pd.DataFrame({
            'Date': dates,
            'Store ID': ['S001'] * len(dates),
            'Product ID': ['P001'] * len(dates),
            'Category': ['Electronics'] * len(dates),
            'Region': ['North'] * len(dates),
            'Inventory Level': [100] * len(dates),
            'Units Sold': [50] * len(dates),
            'Units Ordered': [75] * len(dates),
            'Price': [100] * len(dates),
            'Discount': [5] * len(dates),
            'Weather Condition': ['Sunny'] * len(dates),
            'Promotion': [0] * len(dates),
            'Competitor Pricing': [105] * len(dates),
            'Seasonality': ['Peak'] * len(dates),
            'Epidemic': [0] * len(dates),
            'Demand': [80] * len(dates),
        })
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('gap' in str(w).lower() for w in warnings)


class TestDataConsistency:
    """Test business logic consistency."""
    
    def test_inventory_shortage_warning(self, valid_data):
        """Test detection of insufficient inventory."""
        df = valid_data.copy()
        # Make inventory + orders < units sold for some rows
        df.loc[0:20, 'Inventory Level'] = 5
        df.loc[0:20, 'Units Ordered'] = 5
        df.loc[0:20, 'Units Sold'] = 50
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('inventory' in str(w).lower() for w in warnings)
    
    def test_price_consistency_check(self, valid_data):
        """Test price vs competitor pricing consistency."""
        df = valid_data.copy()
        # Make price vastly different from competitor price
        df.loc[0:10, 'Price'] = df.loc[0:10, 'Competitor Pricing'] + 1000
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        # Should trigger outlier detection or consistency warning
        assert len(warnings) > 0


class TestOutlierDetection:
    """Test statistical outlier detection."""
    
    def test_outlier_detection(self, valid_data):
        """Test detection of statistical outliers."""
        df = valid_data.copy()
        # Add extreme outliers
        df.loc[0:5, 'Units Sold'] = 50000
        
        validator = DataValidator(df, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        assert any('outlier' in str(w).lower() for w in warnings)
    
    def test_no_outliers_in_valid_data(self, valid_data):
        """Test that valid data doesn't trigger outlier warnings (much)."""
        validator = DataValidator(valid_data, verbose=False)
        is_valid, warnings, errors = validator.validate()
        
        # Very few or no outlier warnings
        outlier_warnings = [w for w in warnings if 'outlier' in str(w).lower()]
        assert len(outlier_warnings) == 0


class TestValidateTrainingData:
    """Test validate_training_data convenience function."""
    
    def test_validate_csv_file(self, valid_data):
        """Test validation of CSV file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            valid_data.to_csv(f.name, index=False)
            temp_path = f.name
        
        try:
            is_valid, summary = validate_training_data(temp_path)
            assert is_valid
            assert summary['num_errors'] == 0
        finally:
            os.remove(temp_path)
    
    def test_validate_nonexistent_file(self):
        """Test handling of nonexistent file."""
        is_valid, summary = validate_training_data('/nonexistent/file.csv')
        assert not is_valid
        assert 'error' in summary


class TestValidationSummary:
    """Test validation summary generation."""
    
    def test_get_summary(self, valid_data):
        """Test validation summary is properly formatted."""
        validator = DataValidator(valid_data, verbose=False)
        validator.validate()
        
        summary = validator.get_summary()
        
        assert 'is_valid' in summary
        assert 'num_errors' in summary
        assert 'num_warnings' in summary
        assert 'errors' in summary
        assert 'warnings' in summary
        assert 'timestamp' in summary
    
    def test_summary_timestamp(self, valid_data):
        """Test that summary includes valid timestamp."""
        validator = DataValidator(valid_data, verbose=False)
        validator.validate()
        
        summary = validator.get_summary()
        
        # Try to parse timestamp
        ts = datetime.fromisoformat(summary['timestamp'])
        assert ts is not None
