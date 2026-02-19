import pandas as pd
import numpy as np
from datetime import datetime
import os

class DataLoader:
    """Data loading and preprocessing module for XAUUSD historical data"""
    
    def __init__(self, data_path='data/xauusd_daily.csv'):
        self.data_path = data_path
        self.data = None
        self.in_sample_data = None
        self.out_sample_data = None
        
    def load_data(self):
        """Load CSV data and perform basic preprocessing"""
        try:
            if not os.path.exists(self.data_path):
                print(f"Data file not found at {self.data_path}. Generating synthetic data...")
                self._generate_synthetic_data()
            
            df = pd.read_csv(self.data_path)
            
            # Convert Date column to datetime
            df['Date'] = pd.to_datetime(df['Date'])
            
            # Sort by date
            df = df.sort_values('Date').reset_index(drop=True)
            
            # Ensure numeric columns
            numeric_cols = ['Open', 'High', 'Low', 'Close']
            for col in numeric_cols:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Drop any rows with NaN values
            df = df.dropna()
            
            self.data = df
            self._split_data()
            
            print(f"Data loaded successfully: {len(df)} records from {df['Date'].min()} to {df['Date'].max()}")
            return df
            
        except Exception as e:
            print(f"Error loading data: {e}")
            return None
    
    def _split_data(self, split_ratio=0.8):
        """Split data into in-sample (training) and out-of-sample (testing)"""
        if self.data is None:
            return
        
        split_idx = int(len(self.data) * split_ratio)
        self.in_sample_data = self.data.iloc[:split_idx].copy()
        self.out_sample_data = self.data.iloc[split_idx:].copy()
        
        print(f"Data split: {len(self.in_sample_data)} in-sample, {len(self.out_sample_data)} out-of-sample")
    
    def _generate_synthetic_data(self):
        """Generate synthetic XAUUSD data for demonstration/testing"""
        print("Generating synthetic XAUUSD data...")
        
        # Create date range from 2020 to 2025
        dates = pd.date_range(start='2020-01-01', end='2025-12-31', freq='D')
        
        # Filter out weekends (trading days only)
        dates = dates[dates.dayofweek < 5]
        
        np.random.seed(42)  # For reproducibility
        
        # Start with realistic gold price around $1500
        price = 1500
        prices = []
        
        for i in range(len(dates)):
            # Daily return with some trend and volatility
            daily_return = np.random.normal(0.0002, 0.012)  # Mean slightly positive for bullish bias
            
            # Add some trending behavior
            if i % 20 == 0:
                trend = np.random.choice([-1, 1]) * 0.005
            else:
                trend = 0
                
            price = price * (1 + daily_return + trend)
            
            # Generate OHLC from close price
            daily_volatility = price * np.random.uniform(0.002, 0.008)
            open_price = price * (1 + np.random.normal(0, 0.002))
            high_price = max(open_price, price) + abs(np.random.normal(0, daily_volatility * 0.5))
            low_price = min(open_price, price) - abs(np.random.normal(0, daily_volatility * 0.5))
            
            prices.append({
                'Date': dates[i].strftime('%Y-%m-%d'),
                'Open': round(open_price, 2),
                'High': round(high_price, 2),
                'Low': round(low_price, 2),
                'Close': round(price, 2)
            })
        
        # Create DataFrame and save to CSV
        df = pd.DataFrame(prices)
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
        
        # Save to CSV
        df.to_csv(self.data_path, index=False)
        print(f"Synthetic data generated and saved to {self.data_path}")
    
    def get_data_by_period(self, period='all'):
        """Get data for specified period: 'all', 'in-sample', or 'out-of-sample'"""
        if self.data is None:
            self.load_data()
            
        if period == 'in-sample':
            return self.in_sample_data
        elif period == 'out-of-sample':
            return self.out_sample_data
        else:
            return self.data
    
    def get_data_info(self):
        """Get information about the loaded dataset"""
        if self.data is None:
            return {}
        
        return {
            'total_records': len(self.data),
            'start_date': self.data['Date'].min().strftime('%Y-%m-%d'),
            'end_date': self.data['Date'].max().strftime('%Y-%m-%d'),
            'in_sample_records': len(self.in_sample_data) if self.in_sample_data is not None else 0,
            'out_sample_records': len(self.out_sample_data) if self.out_sample_data is not None else 0
        }