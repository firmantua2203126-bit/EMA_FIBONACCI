import numpy as np
import pandas as pd

class MetricsCalculator:
    """Calculate trading performance metrics"""
    
    @staticmethod
    def calculate_ema(prices, period):
        """Calculate Exponential Moving Average"""
        ema = prices.ewm(span=period, adjust=False).mean()
        return ema
    
    @staticmethod
    def calculate_total_return(initial_capital, final_equity):
        """Calculate total return percentage"""
        return ((final_equity - initial_capital) / initial_capital) * 100
    
    @staticmethod
    def calculate_sharpe_ratio(returns, risk_free_rate=0, periods_per_year=252):
        """Calculate annualized Sharpe Ratio"""
        if len(returns) == 0 or np.std(returns) == 0:
            return 0
        
        excess_returns = returns - risk_free_rate
        sharpe = np.mean(excess_returns) / np.std(returns) * np.sqrt(periods_per_year)
        return sharpe
    
    @staticmethod
    def calculate_max_drawdown(equity_curve):
        """Calculate Maximum Drawdown percentage"""
        if len(equity_curve) == 0:
            return 0
        
        # Calculate running maximum
        running_max = np.maximum.accumulate(equity_curve)
        
        # Calculate drawdown
        drawdown = (running_max - equity_curve) / running_max
        
        # Get maximum drawdown
        max_dd = np.max(drawdown) * 100
        
        return max_dd
    
    @staticmethod
    def calculate_win_rate(trades):
        """Calculate Win Rate percentage"""
        if len(trades) == 0:
            return 0
        
        winning_trades = [t for t in trades if t.get('profit', 0) > 0]
        return (len(winning_trades) / len(trades)) * 100
    
    @staticmethod
    def calculate_profit_factor(trades):
        """Calculate Profit Factor"""
        if len(trades) == 0:
            return 0
        
        total_profit = sum([t.get('profit', 0) for t in trades if t.get('profit', 0) > 0])
        total_loss = abs(sum([t.get('profit', 0) for t in trades if t.get('profit', 0) < 0]))
        
        if total_loss == 0:
            return float('inf') if total_profit > 0 else 0
        
        return total_profit / total_loss
    
    @staticmethod
    def calculate_daily_returns(equity_curve):
        """Calculate daily returns from equity curve"""
        if len(equity_curve) < 2:
            return np.array([0])
        
        returns = np.diff(equity_curve) / equity_curve[:-1]
        return returns
    
    @staticmethod
    def fibonacci_numbers():
        """Return list of Fibonacci numbers for EMA periods"""
        return [8, 13, 21, 34, 55, 89, 144]
    
    @staticmethod
    def conventional_parameters():
        """Return conventional EMA parameter pairs"""
        return [(10, 26), (12, 30)]
    
    @staticmethod
    def fibonacci_pairs():
        """Generate Fibonacci parameter pairs (fast, slow)"""
        fib = MetricsCalculator.fibonacci_numbers()
        pairs = []
        
        # Generate all combinations where fast < slow
        for i, fast in enumerate(fib[:-1]):  # Exclude last for fast
            for slow in fib[i+1:]:  # Only larger numbers for slow
                pairs.append((fast, slow))
        
        return pairs