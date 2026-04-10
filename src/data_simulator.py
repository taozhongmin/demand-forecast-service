"""
Monthly Data Simulator
======================
Generates synthetic monthly data following existing patterns from sales_data.csv
This simulates new data arriving each month for retraining.

Usage:
  python data_simulator.py --auto                                   # Auto-detect next month
  python data_simulator.py --output sales_data.csv --mode append   # Append current month
  python data_simulator.py --output sales_data.csv --mode generate  # Generate only
  python data_simulator.py --year 2024 --month 3 --mode append     # Specify date
"""

import argparse
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import logging


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class MonthlyDataSimulator:
    """
    Simulates monthly data following patterns from historical data.
    
    Attributes:
    -----------
    historical_data : pd.DataFrame
        Historical sales data to learn patterns from
    """
    
    def __init__(self, historical_csv_path: str):
        """
        Initialize simulator with historical data.
        
        Parameters
        ----------
        historical_csv_path : str
            Path to existing CSV file with historical data
        """
        if not Path(historical_csv_path).exists():
            raise FileNotFoundError(f"Data file not found: {historical_csv_path}")
        
        self.historical_data = pd.read_csv(historical_csv_path, parse_dates=['Date'])
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Extract patterns from historical data
        self._learn_patterns()
        
        self.logger.info(f"Loaded {len(self.historical_data)} historical records")
    
    def _learn_patterns(self):
        """Extract statistical patterns from historical data."""
        self.logger.info("Learning patterns from historical data...")
        
        # Add day of week feature FIRST
        self.historical_data = self._add_day_of_week(self.historical_data)
        
        # Store/Product combinations
        self.store_ids = self.historical_data['Store ID'].unique().tolist()
        self.product_ids = self.historical_data['Product ID'].unique().tolist()
        self.categories = self.historical_data['Category'].unique().tolist()
        self.regions = self.historical_data['Region'].unique().tolist()
        self.weather_conditions = self.historical_data['Weather Condition'].unique().tolist()
        self.seasonalities = self.historical_data['Seasonality'].unique().tolist()
        
        # Aggregate statistics by store-product-day_of_week
        self.store_product_patterns = self.historical_data.groupby(
            ['Store ID', 'Product ID', 'Day of Week']
        ).agg({
            'Demand': ['mean', 'std', 'min', 'max'],
            'Price': 'mean',
            'Discount': 'mean',
            'Inventory Level': 'mean',
            'Units Sold': 'mean',
            'Units Ordered': 'mean',
            'Competitor Pricing': 'mean',
        }).round(2)
        
        # Seasonal patterns: demand by month
        self.historical_data['Month'] = self.historical_data['Date'].dt.month
        self.monthly_patterns = self.historical_data.groupby('Month').agg({
            'Demand': ['mean', 'std'],
            'Discount': 'mean',
            'Promotion': 'mean',
        }).round(2)
        
        # Date range info
        self.min_date = self.historical_data['Date'].min()
        self.max_date = self.historical_data['Date'].max()
        
        self.logger.info(f"Stores: {len(self.store_ids)}, Products: {len(self.product_ids)}")
        self.logger.info(f"Categories: {len(self.categories)}, Regions: {len(self.regions)}")
        self.logger.info(f"Date range: {self.min_date.date()} to {self.max_date.date()}")
    
    def _add_day_of_week(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add day of week feature."""
        df['Day of Week'] = df['Date'].dt.day_name()
        return df
    
    def get_latest_date(self, csv_path: str = None) -> pd.Timestamp:
        """
        Get the latest date from the CSV file.
        
        Parameters
        ----------
        csv_path : str, optional
            Path to CSV file. If None, uses the loaded historical data.
        
        Returns
        -------
        pd.Timestamp
            Latest date in the data
        """
        if csv_path:
            data = pd.read_csv(csv_path, parse_dates=['Date'])
            return data['Date'].max()
        else:
            return self.historical_data['Date'].max()
    
    def get_next_month(self, latest_date: pd.Timestamp = None) -> tuple:
        """
        Calculate year and month for the next month after latest date.
        
        Parameters
        ----------
        latest_date : pd.Timestamp, optional
            Latest date in data. If None, uses max date from historical data.
        
        Returns
        -------
        tuple
            (year, month) for next month
        """
        if latest_date is None:
            latest_date = self.get_latest_date()
        
        # Add one month
        if latest_date.month == 12:
            next_year = latest_date.year + 1
            next_month = 1
        else:
            next_year = latest_date.year
            next_month = latest_date.month + 1
        
        return next_year, next_month
    
    def generate_next_month_auto(self, output_csv: str, num_days: int = 28) -> tuple:
        """
        Automatically generate data for the next month after latest data.
        
        Parameters
        ----------
        output_csv : str
            Path to output CSV file (to read latest date)
        num_days : int
            Number of days to generate
        
        Returns
        -------
        tuple
            (new_data, year, month) - Generated DataFrame and date info
        """
        # Get latest date from CSV
        latest_date = self.get_latest_date(output_csv)
        year, month = self.get_next_month(latest_date)
        
        self.logger.info(f"Latest data: {latest_date.date()}")
        self.logger.info(f"Generating data for next month: {year}-{month:02d}")
        
        # Generate next month
        new_data = self.generate_month(year, month, num_days)
        
        return new_data, year, month
    
    def _generate_demand(self, row: pd.Series) -> float:
        """
        Generate demand following historical patterns.
        
        Uses:
        - Store/Product specific baseline
        - Seasonal multiplier
        - Promotion impact
        - Price elasticity
        """
        store = row['Store ID']
        product = row['Product ID']
        month = row['Date'].month
        dow = row['Date'].dayofweek
        
        # Get baseline from patterns
        try:
            baseline = self.store_product_patterns.loc[(store, product, dow)][('Demand', 'mean')]
        except KeyError:
            # Use category average if specific combo not found
            baseline = self.historical_data[
                self.historical_data['Category'] == row['Category']
            ]['Demand'].mean()
        
        # Add seasonal variation
        seasonal_multiplier = 1.0
        if month in self.monthly_patterns.index:
            seasonal_mean = self.monthly_patterns.loc[month][('Demand', 'mean')]
            overall_mean = self.historical_data['Demand'].mean()
            seasonal_multiplier = seasonal_mean / overall_mean if overall_mean > 0 else 1.0
        
        # Promotion impact: +15% to +35% if promotion active
        promotion_multiplier = 1.0
        if row['Promotion'] == 1:
            promotion_multiplier = np.random.uniform(1.15, 1.35)
        
        # Price elasticity: higher discount = higher demand
        discount_effect = 1.0 + (row['Discount'] / 100) * 0.2  # 1% discount increases demand ~0.2%
        
        # Weather impact
        weather_multiplier = {
            'Sunny': 1.1,
            'Rainy': 0.9,
            'Cloudy': 1.0,
            'Snowy': 0.8,
        }.get(row['Weather Condition'], 1.0)
        
        # Combine factors with some noise
        demand = (
            baseline * 
            seasonal_multiplier * 
            promotion_multiplier * 
            discount_effect * 
            weather_multiplier
        )
        
        # Add random noise (±15%)
        noise = np.random.normal(1.0, 0.15)
        demand = max(5, demand * noise)  # Ensure positive, min 5 units
        
        return round(demand, 1)
    
    def generate_month(self, year: int, month: int, num_days: int = 28) -> pd.DataFrame:
        """
        Generate synthetic data for a specific month.
        
        Parameters
        ----------
        year : int
            Year (e.g., 2024)
        month : int
            Month (1-12)
        num_days : int
            Number of days to generate (default 28 for monthly cycle)
        
        Returns
        -------
        pd.DataFrame
            Generated data for the month
        """
        self.logger.info(f"Generating data for {year}-{month:02d}...")
        
        # Calculate date range
        start_date = pd.Timestamp(year=year, month=month, day=1)
        dates = pd.date_range(start=start_date, periods=num_days, freq='D')
        
        records = []
        
        for date in dates:
            for store in self.store_ids:
                for product in self.product_ids:
                    # Get product category and region
                    sample = self.historical_data[
                        (self.historical_data['Store ID'] == store) &
                        (self.historical_data['Product ID'] == product)
                    ]
                    
                    if sample.empty:
                        continue
                    
                    category = sample['Category'].iloc[0]
                    region = sample['Region'].iloc[0]
                    
                    # Base row
                    row = {
                        'Date': date,
                        'Store ID': store,
                        'Product ID': product,
                        'Category': category,
                        'Region': region,
                    }
                    
                    # Random factors
                    row['Promotion'] = np.random.choice([0, 1], p=[0.85, 0.15])
                    row['Epidemic'] = 0  # Assume no epidemic
                    row['Weather Condition'] = np.random.choice(self.weather_conditions)
                    row['Seasonality'] = np.random.choice(self.seasonalities)
                    
                    # Price variations (±10% from baseline)
                    baseline_price = sample['Price'].mean()
                    row['Price'] = round(np.random.normal(baseline_price, baseline_price * 0.1), 2)
                    row['Price'] = max(10, row['Price'])  # Min price
                    
                    # Competitor pricing (usually similar ±15%)
                    baseline_comp = sample['Competitor Pricing'].mean()
                    row['Competitor Pricing'] = round(
                        np.random.normal(baseline_comp, baseline_comp * 0.15), 2
                    )
                    row['Competitor Pricing'] = max(10, row['Competitor Pricing'])
                    
                    # Discount (0-40%, higher if promotion)
                    if row['Promotion'] == 1:
                        row['Discount'] = round(np.random.uniform(10, 40), 1)
                    else:
                        row['Discount'] = round(np.random.uniform(0, 20), 1)
                    
                    # Demand (using patterns)
                    row_series = pd.Series(row)
                    row['Demand'] = self._generate_demand(row_series)
                    
                    # Units sold (typically 60-80% of demand)
                    row['Units Sold'] = max(1, int(row['Demand'] * np.random.uniform(0.6, 0.8)))
                    
                    # Inventory
                    baseline_inventory = sample['Inventory Level'].mean()
                    row['Inventory Level'] = max(
                        10, 
                        int(np.random.normal(baseline_inventory, baseline_inventory * 0.2))
                    )
                    
                    # Units ordered (depends on inventory and sales trend)
                    if row['Inventory Level'] < baseline_inventory * 0.5:
                        # Low inventory, order more
                        row['Units Ordered'] = int(row['Units Sold'] * np.random.uniform(1.5, 2.5))
                    else:
                        row['Units Ordered'] = int(row['Units Sold'] * np.random.uniform(0.8, 1.5))
                    
                    records.append(row)
        
        df = pd.DataFrame(records)
        df = df[['Date', 'Store ID', 'Product ID', 'Category', 'Region', 
                 'Inventory Level', 'Units Sold', 'Units Ordered', 'Price', 
                 'Discount', 'Weather Condition', 'Promotion', 'Competitor Pricing', 
                 'Seasonality', 'Epidemic', 'Demand']]
        
        self.logger.info(f"Generated {len(df)} records for {year}-{month:02d}")
        return df
    
    def append_month(self, output_csv: str, year: int, month: int, num_days: int = 28):
        """
        Generate and append monthly data to existing CSV.
        
        Parameters
        ----------
        output_csv : str
            Path to output CSV file
        year : int
            Year for new data
        month : int
            Month for new data
        num_days : int
            Number of days to generate
        """
        # Generate new data
        new_data = self.generate_month(year, month, num_days)
        
        # Read existing data
        existing_data = pd.read_csv(output_csv, parse_dates=['Date'])
        
        # Check for overlapping dates
        max_existing_date = existing_data['Date'].max()
        min_new_date = new_data['Date'].min()
        
        if min_new_date <= max_existing_date:
            self.logger.warning(
                f"New data starts {(max_existing_date - min_new_date).days} days before existing data ends"
            )
        
        # Append
        combined = pd.concat([existing_data, new_data], ignore_index=True)
        combined = combined.sort_values('Date').reset_index(drop=True)
        
        # Save
        combined.to_csv(output_csv, index=False)
        self.logger.info(f"Appended data saved to {output_csv} ({len(combined)} total records)")
        
        return combined


def main():
    parser = argparse.ArgumentParser(
        description='Generate and append monthly synthetic data for model retraining'
    )
    parser.add_argument(
        '--input',
        default='sales_data/sales_data.csv',
        help='Path to existing sales data CSV'
    )
    parser.add_argument(
        '--output',
        default='sales_data/sales_data.csv',
        help='Path to output CSV file'
    )
    parser.add_argument(
        '--year',
        type=int,
        default=None,
        help='Year for new data (if not using --auto)'
    )
    parser.add_argument(
        '--month',
        type=int,
        default=None,
        help='Month for new data 1-12 (if not using --auto)'
    )
    parser.add_argument(
        '--days',
        type=int,
        default=28,
        help='Number of days to generate'
    )
    parser.add_argument(
        '--mode',
        choices=['append', 'generate', 'auto'],
        default='append',
        help='append: add to existing CSV, generate: create new CSV, auto: auto-detect next month'
    )
    parser.add_argument(
        '--auto',
        action='store_true',
        help='Auto-detect next month from latest data (shorthand for --mode auto)'
    )
    
    args = parser.parse_args()
    
    # Initialize simulator
    simulator = MonthlyDataSimulator(args.input)
    
    # Determine mode
    mode = 'auto' if args.auto else args.mode
    
    if mode == 'auto':
        # Auto-detect next month and append
        new_data, year, month = simulator.generate_next_month_auto(args.output, args.days)
        
        # Read existing data
        existing_data = pd.read_csv(args.output, parse_dates=['Date'])
        
        # Append
        combined = pd.concat([existing_data, new_data], ignore_index=True)
        combined = combined.sort_values('Date').reset_index(drop=True)
        
        # Save
        combined.to_csv(args.output, index=False)
        logger.info(f"✓ Auto-generated {len(new_data)} records for {year}-{month:02d}")
        logger.info(f"✓ Total records: {len(combined)}")
        logger.info(f"✓ Saved to {args.output}")
    
    elif mode == 'append':
        # Use provided year/month or default to current
        if args.year is None:
            args.year = datetime.now().year
        if args.month is None:
            args.month = datetime.now().month
        
        # Append to existing
        simulator.append_month(args.output, args.year, args.month, args.days)
    
    else:  # generate
        # Use provided year/month or default to current
        if args.year is None:
            args.year = datetime.now().year
        if args.month is None:
            args.month = datetime.now().month
        
        # Generate only
        new_data = simulator.generate_month(args.year, args.month, args.days)
        new_data.to_csv(args.output, index=False)
        logger.info(f"Generated data saved to {args.output}")


if __name__ == '__main__':
    main()
