import pandas as pd
import numpy as np
from .metrics import MetricsCalculator

class BacktestEngine:
    """Backtesting engine for EMA Crossover strategy"""
    
    def __init__(self, data, fast_period=8, slow_period=21, 
                 initial_capital=10000, spread=0.0003, slippage=0.0001):
        
        self.data = data.copy()
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.spread = spread
        self.slippage = slippage
        
        # Trading state
        self.in_position = False
        self.entry_price = 0
        self.entry_date = None
        
        # Results storage
        self.equity_curve = []
        self.trades = []
        self.signals = []
        
        # Validate periods
        if fast_period >= slow_period:
            print(f"Warning: Fast period ({fast_period}) should be less than slow period ({slow_period})")
        
        if len(data) < slow_period:
            print(f"Warning: Data length ({len(data)}) less than slow period ({slow_period})")
    
    def calculate_emas(self):
        """Calculate EMA indicators"""
        self.data['EMA_Fast'] = MetricsCalculator.calculate_ema(self.data['Close'], self.fast_period)
        self.data['EMA_Slow'] = MetricsCalculator.calculate_ema(self.data['Close'], self.slow_period)
    
    def generate_signals(self):
        """Generate trading signals based on EMA crossover"""
        self.calculate_emas()
        
        # Previous crossover state
        prev_fast = self.data['EMA_Fast'].shift(1)
        prev_slow = self.data['EMA_Slow'].shift(1)
        
        # Signal generation
        # Golden Cross (BUY): EMA Fast crosses above EMA Slow
        golden_cross = (self.data['EMA_Fast'] > self.data['EMA_Slow']) & (prev_fast <= prev_slow)
        
        # Death Cross (EXIT): EMA Fast crosses below EMA Slow
        death_cross = (self.data['EMA_Fast'] < self.data['EMA_Slow']) & (prev_fast >= prev_slow)
        
        self.data['Signal'] = 0
        self.data.loc[golden_cross, 'Signal'] = 1  # BUY signal
        self.data.loc[death_cross, 'Signal'] = -1  # EXIT signal
        
        # Store signals for plotting
        self.signals = self.data[['Date', 'Signal']].copy()
        
        return self.data
    
    def run_backtest(self):
        """Execute backtest simulation"""
        if len(self.data) < self.slow_period:
            print("Insufficient data for backtest")
            return None
        
        self.generate_signals()
        
        # Initialize equity tracking
        equity = []
        current_position = 0
        position_value = 0
        
        # Track trades
        trades = []
        current_trade = {}
        
        for idx, row in self.data.iterrows():
            date = row['Date']
            close_price = row['Close']
            signal = row['Signal']
            
            # Skip initial periods where EMA might not be calculated
            if pd.isna(row['EMA_Fast']) or pd.isna(row['EMA_Slow']):
                equity.append(self.current_capital)
                continue
            
            # Execute signals
            if signal == 1 and not self.in_position:  # BUY signal
                # Calculate transaction cost
                transaction_cost = close_price * (self.spread + self.slippage)
                effective_price = close_price + transaction_cost
                
                # Enter position
                self.in_position = True
                self.entry_price = effective_price
                self.entry_date = date
                
                current_trade = {
                    'entry_date': date,
                    'entry_price': effective_price,
                    'entry_index': idx
                }
                
                print(f"BUY at {date}: {effective_price:.2f}")
                
            elif signal == -1 and self.in_position:  # EXIT signal
                # Calculate transaction cost for exit
                transaction_cost = close_price * self.slippage
                effective_price = close_price - transaction_cost
                
                # Calculate profit
                profit = (effective_price - self.entry_price) / self.entry_price
                profit_pips = (effective_price - self.entry_price) * 10000  # Approx pips for XAUUSD
                
                # Update capital
                position_value = self.current_capital
                self.current_capital = self.current_capital * (1 + profit)
                
                # Record trade
                trade_record = {
                    'entry_date': self.entry_date,
                    'exit_date': date,
                    'entry_price': self.entry_price,
                    'exit_price': effective_price,
                    'profit_pct': profit * 100,
                    'profit_pips': profit_pips,
                    'profit': self.current_capital - position_value
                }
                trades.append(trade_record)
                current_trade = {}
                
                # Exit position
                self.in_position = False
                self.entry_price = 0
                self.entry_date = None
                
                print(f"EXIT at {date}: {effective_price:.2f}, Profit: {profit*100:.2f}%")
            
            # Track equity
            if self.in_position:
                # Mark-to-market value
                unrealized_pnl = (close_price - self.entry_price) / self.entry_price
                current_equity = self.current_capital * (1 + unrealized_pnl)
            else:
                current_equity = self.current_capital
            
            equity.append(current_equity)
        
        # Close any open position at the end
        if self.in_position and len(trades) > 0:
            last_row = self.data.iloc[-1]
            close_price = last_row['Close']
            transaction_cost = close_price * self.slippage
            effective_price = close_price - transaction_cost
            
            profit = (effective_price - self.entry_price) / self.entry_price
            
            trade_record = {
                'entry_date': self.entry_date,
                'exit_date': last_row['Date'],
                'entry_price': self.entry_price,
                'exit_price': effective_price,
                'profit_pct': profit * 100,
                'profit_pips': (effective_price - self.entry_price) * 10000,
                'profit': self.current_capital * profit
            }
            trades.append(trade_record)
            
            self.current_capital = self.current_capital * (1 + profit)
        
        # Store results
        self.equity_curve = equity
        self.trades = trades
        
        # Calculate metrics
        results = self.calculate_results()
        
        return results
    
    def calculate_results(self):
        """Calculate performance metrics from backtest results"""
        if len(self.equity_curve) == 0:
            return None
        
        # Create equity curve Series with dates
        equity_series = pd.Series(self.equity_curve, index=self.data['Date'][:len(self.equity_curve)])
        
        # Calculate daily returns
        daily_returns = MetricsCalculator.calculate_daily_returns(self.equity_curve)
        
        # Calculate metrics
        total_return = MetricsCalculator.calculate_total_return(self.initial_capital, self.current_capital)
        sharpe_ratio = MetricsCalculator.calculate_sharpe_ratio(daily_returns)
        max_drawdown = MetricsCalculator.calculate_max_drawdown(self.equity_curve)
        win_rate = MetricsCalculator.calculate_win_rate(self.trades)
        profit_factor = MetricsCalculator.calculate_profit_factor(self.trades)
        
        # Calculate additional stats
        total_trades = len(self.trades)
        avg_profit = np.mean([t.get('profit_pct', 0) for t in self.trades]) if self.trades else 0
        
        # Find best and worst trades
        if self.trades:
            best_trade = max(self.trades, key=lambda x: x.get('profit_pct', 0))
            worst_trade = min(self.trades, key=lambda x: x.get('profit_pct', 0))
        else:
            best_trade = {}
            worst_trade = {}
        
        results = {
            'parameters': {
                'fast_period': self.fast_period,
                'slow_period': self.slow_period
            },
            'initial_capital': self.initial_capital,
            'final_equity': self.current_capital,
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'total_trades': total_trades,
            'avg_profit_per_trade': avg_profit,
            'best_trade': best_trade.get('profit_pct', 0),
            'worst_trade': worst_trade.get('profit_pct', 0),
            'trades': self.trades,
            'equity_curve': self.equity_curve,
            'dates': self.data['Date'][:len(self.equity_curve)].dt.strftime('%Y-%m-%d').tolist(),
            'prices': self.data['Close'][:len(self.equity_curve)].tolist(),
            'ema_fast': self.data['EMA_Fast'][:len(self.equity_curve)].tolist(),
            'ema_slow': self.data['EMA_Slow'][:len(self.equity_curve)].tolist()
        }
        
        return results