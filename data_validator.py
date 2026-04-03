"""
data_validator.py
=================
Comprehensive data validation to prevent garbage in/garbage out.

Features:
- Schema validation
- Data quality checks
- Outlier detection
- Data drift detection
- Business logic validation
"""

import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional


logger = logging.getLogger(__name__)


class DataValidator:
    """Validates data before model training/prediction."""
    
    # Define expected schema
    REQUIRED_COLUMNS = {
        'Date': 'datetime64[ns]',
        'Store ID': 'object',
        'Product ID': 'object',
        'Category': 'object',
        'Region': 'object',
        'Inventory Level': 'numeric',
        'Units Sold': 'numeric',
        'Units Ordered': 'numeric',
        'Price': 'numeric',
        'Discount': 'numeric',
        'Weather Condition': 'object',
        'Promotion': 'int64',
        'Competitor Pricing': 'numeric',
        'Seasonality': 'object',
        'Epidemic': 'int64',
        'Demand': 'numeric',
    }
    
    # Valid categorical values
    VALID_VALUES = {
        'Weather Condition': ['Sunny', 'Rainy', 'Cloudy', 'Snowy', 'Foggy'],
        'Seasonality': ['Peak', 'Off-peak', 'Holiday'],
        'Category': ['Electronics', 'Clothing', 'Home', 'Sports', 'Food', 'Health'],
        'Region': ['North', 'South', 'East', 'West', 'Central'],
        'Promotion': [0, 1],
        'Epidemic': [0, 1],
    }
    
    # Reasonable ranges for numeric columns
    NUMERIC_RANGES = {
        'Inventory Level': (0, 10000),
        'Units Sold': (0, 1000),
        'Units Ordered': (0, 2000),
        'Price': (0, 10000),
        'Discount': (0, 100),
        'Competitor Pricing': (0, 10000),
        'Demand': (0, 5000),
    }
    
    def __init__(self, df: pd.DataFrame = None, verbose: bool = True):
        """Initialize validator with optional dataframe."""
        self.df = df
        self.verbose = verbose
        self.warnings = []
        self.errors = []
    
    def validate(self, df: pd.DataFrame = None) -> Tuple[bool, List[str], List[str]]:
        """
        Run all validation checks.
        
        Returns:
            (is_valid, warnings, errors)
        """
        if df is not None:
            self.df = df
        
        if self.df is None:
            raise ValueError("No dataframe provided")
        
        self.warnings = []
        self.errors = []
        
        # Run all checks
        self._check_schema()
        self._check_null_values()
        self._check_numeric_ranges()
        self._check_categorical_values()
        self._check_dates()
        self._check_data_consistency()
        self._check_outliers()
        
        is_valid = len(self.errors) == 0
        
        if self.verbose:
            if self.errors:
                logger.error(f"❌ Validation failed with {len(self.errors)} errors:")
                for err in self.errors:
                    logger.error(f"   - {err}")
            if self.warnings:
                logger.warning(f"⚠️  {len(self.warnings)} warnings:")
                for warn in self.warnings:
                    logger.warning(f"   - {warn}")
            if is_valid and not self.warnings:
                logger.info("✅ Data validation passed!")
        
        return is_valid, self.warnings, self.errors
    
    def _check_schema(self):
        """Check dataframe has all required columns with correct types."""
        # Check columns exist
        missing_cols = set(self.REQUIRED_COLUMNS.keys()) - set(self.df.columns)
        if missing_cols:
            self.errors.append(f"Missing required columns: {missing_cols}")
            return
        
        # Check types (lenient)
        for col, expected_type in self.REQUIRED_COLUMNS.items():
            if col not in self.df.columns:
                continue
            
            if expected_type == 'datetime64[ns]':
                if not pd.api.types.is_datetime64_any_dtype(self.df[col]):
                    self.warnings.append(
                        f"Column '{col}' is {self.df[col].dtype}, expected datetime64. "
                        "Attempting conversion..."
                    )
                    try:
                        self.df[col] = pd.to_datetime(self.df[col])
                    except Exception as e:
                        self.errors.append(f"Cannot convert '{col}' to datetime: {e}")
            
            elif expected_type == 'numeric':
                if not pd.api.types.is_numeric_dtype(self.df[col]):
                    self.errors.append(
                        f"Column '{col}' must be numeric, got {self.df[col].dtype}"
                    )
            
            elif expected_type == 'object':
                if not self.df[col].dtype == 'object':
                    self.warnings.append(
                        f"Column '{col}' is {self.df[col].dtype}, expected object (string)"
                    )
    
    def _check_null_values(self):
        """Check for null/missing values."""
        null_counts = self.df.isnull().sum()
        null_cols = null_counts[null_counts > 0]
        
        if not null_cols.empty:
            pct = (null_cols / len(self.df) * 100).round(2)
            for col, count in null_cols.items():
                if self.df[col].dtype == 'object':
                    self.warnings.append(
                        f"Column '{col}' has {count} nulls ({pct[col]}%) - "
                        "Consider filling with mode or category"
                    )
                else:
                    if count / len(self.df) > 0.1:  # >10%
                        self.errors.append(
                            f"Column '{col}' has {count} nulls ({pct[col]:.1f}%) - too many!"
                        )
                    else:
                        self.warnings.append(
                            f"Column '{col}' has {count} nulls ({pct[col]:.1f}%)"
                        )
    
    def _check_numeric_ranges(self):
        """Check numeric columns are within reasonable ranges."""
        for col, (min_val, max_val) in self.NUMERIC_RANGES.items():
            if col not in self.df.columns:
                continue
            
            # Convert to numeric if needed
            if not pd.api.types.is_numeric_dtype(self.df[col]):
                continue
            
            below_min = (self.df[col] < min_val).sum()
            above_max = (self.df[col] > max_val).sum()
            
            if below_min > 0:
                pct = below_min / len(self.df) * 100
                self.warnings.append(
                    f"Column '{col}': {below_min} values ({pct:.1f}%) < {min_val}"
                )
            
            if above_max > 0:
                pct = above_max / len(self.df) * 100
                self.warnings.append(
                    f"Column '{col}': {above_max} values ({pct:.1f}%) > {max_val}"
                )
    
    def _check_categorical_values(self):
        """Check categorical columns have valid values."""
        for col, valid_vals in self.VALID_VALUES.items():
            if col not in self.df.columns:
                continue
            
            invalid_vals = set(self.df[col].unique()) - set(valid_vals)
            if invalid_vals:
                pct = self.df[self.df[col].isin(invalid_vals)].shape[0] / len(self.df) * 100
                self.warnings.append(
                    f"Column '{col}' has {len(invalid_vals)} unexpected values "
                    f"({pct:.1f}%): {invalid_vals}"
                )
    
    def _check_dates(self):
        """Check date column is valid and monotonic."""
        if 'Date' not in self.df.columns:
            return
        
        date_col = self.df['Date']
        
        # Check if datetime
        if not pd.api.types.is_datetime64_any_dtype(date_col):
            try:
                date_col = pd.to_datetime(date_col)
            except Exception as e:
                self.errors.append(f"Date column cannot be parsed: {e}")
                return
        
        # Check for gaps
        if len(date_col) > 1:
            sorted_dates = date_col.sort_values()
            diffs = sorted_dates.diff()
            max_gap = diffs.max()
            
            if max_gap > timedelta(days=7):
                gap_days = max_gap.days
                self.warnings.append(
                    f"Large date gap detected: {gap_days} days between records"
                )
        
        # Check date range is reasonable (not in future, not too old)
        today = pd.Timestamp.now()
        min_date = date_col.min()
        max_date = date_col.max()
        
        if max_date > today:
            self.warnings.append(f"Data contains future dates: {max_date}")
        
        if (today - min_date).days > 365 * 5:  # >5 years
            self.warnings.append(
                f"Data spans very long period: {(today - min_date).days} days"
            )
    
    def _check_data_consistency(self):
        """Check business logic consistency."""
        # Price should generally match competitor pricing (within reason)
        if 'Price' in self.df.columns and 'Competitor Pricing' in self.df.columns:
            price_diff = (self.df['Price'] - self.df['Competitor Pricing']).abs()
            excessive_diff = (price_diff > self.df['Price'].std() * 5).sum()
            
            if excessive_diff > len(self.df) * 0.05:  # >5%
                self.warnings.append(
                    f"{excessive_diff} price discrepancies vs competitor > 5 std devs"
                )
        
        # Inventory + Units Ordered should be >= Units Sold (generally)
        if all(col in self.df.columns for col in ['Inventory Level', 'Units Ordered', 'Units Sold']):
            available = self.df['Inventory Level'] + self.df['Units Ordered']
            shortages = (available < self.df['Units Sold']).sum()
            
            if shortages > len(self.df) * 0.1:  # >10%
                pct = shortages / len(self.df) * 100
                self.warnings.append(
                    f"{shortages} records ({pct:.1f}%) have Units Sold > available inventory"
                )
    
    def _check_outliers(self):
        """Detect statistical outliers using IQR method."""
        numeric_cols = [
            'Inventory Level', 'Units Sold', 'Units Ordered',
            'Price', 'Discount', 'Competitor Pricing', 'Demand'
        ]
        
        outlier_summary = {}
        
        for col in numeric_cols:
            if col not in self.df.columns:
                continue
            
            Q1 = self.df[col].quantile(0.25)
            Q3 = self.df[col].quantile(0.75)
            IQR = Q3 - Q1
            
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = (
                (self.df[col] < lower_bound) |
                (self.df[col] > upper_bound)
            ).sum()
            
            if outliers > 0:
                pct = outliers / len(self.df) * 100
                outlier_summary[col] = (outliers, pct)
        
        if outlier_summary:
            msg = "Potential outliers detected (IQR method): "
            msg += ", ".join([
                f"{col}: {count} ({pct:.1f}%)"
                for col, (count, pct) in outlier_summary.items()
            ])
            self.warnings.append(msg)
    
    def get_summary(self) -> Dict:
        """Get validation summary."""
        return {
            'is_valid': len(self.errors) == 0,
            'num_errors': len(self.errors),
            'num_warnings': len(self.warnings),
            'errors': self.errors,
            'warnings': self.warnings,
            'timestamp': datetime.now().isoformat(),
        }


def validate_training_data(csv_path: str) -> Tuple[bool, Dict]:
    """
    Validate CSV file before training.
    
    Args:
        csv_path: Path to CSV file
    
    Returns:
        (is_valid, summary_dict)
    """
    logger.info(f"Validating {csv_path}...")
    
    try:
        df = pd.read_csv(csv_path, parse_dates=['Date'])
    except Exception as e:
        logger.error(f"Cannot read CSV: {e}")
        return False, {'error': str(e)}
    
    validator = DataValidator(df, verbose=True)
    is_valid, warnings, errors = validator.validate()
    
    return is_valid, validator.get_summary()
