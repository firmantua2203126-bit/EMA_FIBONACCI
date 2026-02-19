from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime

from utils.data_loader import DataLoader
from utils.backtest import BacktestEngine
from utils.metrics import MetricsCalculator

app = Flask(__name__)

# Initialize data loader
data_loader = DataLoader(data_path='data/xauusd_daily.csv')

# Load data on startup
print("Loading XAUUSD data...")
data_loader.load_data()

# Fibonacci and conventional parameters
FIBONACCI_NUMBERS = [8, 13, 21, 34, 55, 89, 144]
CONVENTIONAL_PAIRS = [(10, 26), (12, 30)]

@app.route('/')
def index():
    """Render main page"""
    data_info = data_loader.get_data_info()
    
    # Generate Fibonacci pairs for frontend
    fib_pairs = []
    for i, fast in enumerate(FIBONACCI_NUMBERS[:-1]):
        for slow in FIBONACCI_NUMBERS[i+1:]:
            fib_pairs.append({'fast': fast, 'slow': slow})
    
    return render_template('index.html', 
                          data_info=data_info,
                          fib_numbers=FIBONACCI_NUMBERS,
                          fib_pairs=fib_pairs,
                          conventional_pairs=CONVENTIONAL_PAIRS)

@app.route('/api/data-info', methods=['GET'])
def get_data_info():
    """API endpoint to get data information"""
    info = data_loader.get_data_info()
    return jsonify(info)

@app.route('/api/backtest', methods=['POST'])
def run_backtest():
    """API endpoint to run backtest with given parameters"""
    try:
        # Get parameters from request
        data = request.json
        fast_period = int(data.get('fast_period', 8))
        slow_period = int(data.get('slow_period', 21))
        period = data.get('period', 'all')  # 'all', 'in-sample', 'out-of-sample'
        initial_capital = float(data.get('initial_capital', 10000))
        spread = float(data.get('spread', 0.0003))
        slippage = float(data.get('slippage', 0.0001))
        
        # Validate periods
        if fast_period >= slow_period:
            return jsonify({
                'success': False,
                'error': f'Fast period ({fast_period}) must be less than slow period ({slow_period})'
            }), 400
        
        # Get data for specified period
        df = data_loader.get_data_by_period(period)
        
        if df is None or len(df) == 0:
            return jsonify({
                'success': False,
                'error': 'No data available for selected period'
            }), 400
        
        # Ensure enough data for EMA calculation
        if len(df) < slow_period:
            return jsonify({
                'success': False,
                'error': f'Insufficient data: Need at least {slow_period} days, but only have {len(df)}'
            }), 400
        
        # Run backtest
        engine = BacktestEngine(
            data=df,
            fast_period=fast_period,
            slow_period=slow_period,
            initial_capital=initial_capital,
            spread=spread,
            slippage=slippage
        )
        
        results = engine.run_backtest()
        
        if results is None:
            return jsonify({
                'success': False,
                'error': 'Backtest failed to produce results'
            }), 500
        
        # Convert numpy types to Python native types for JSON serialization
        results = convert_numpy_types(results)
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/optimize-fibonacci', methods=['POST'])
def optimize_fibonacci():
    """Run optimization for all Fibonacci parameter pairs"""
    try:
        data = request.json
        period = data.get('period', 'all')
        initial_capital = float(data.get('initial_capital', 10000))
        spread = float(data.get('spread', 0.0003))
        slippage = float(data.get('slippage', 0.0001))
        
        # Get data
        df = data_loader.get_data_by_period(period)
        
        if df is None or len(df) == 0:
            return jsonify({'success': False, 'error': 'No data available'}), 400
        
        # Generate all Fibonacci pairs
        fib_pairs = []
        for i, fast in enumerate(FIBONACCI_NUMBERS[:-1]):
            for slow in FIBONACCI_NUMBERS[i+1:]:
                fib_pairs.append((fast, slow))
        
        results = []
        
        for fast, slow in fib_pairs:
            # Skip if insufficient data
            if len(df) < slow:
                continue
            
            engine = BacktestEngine(
                data=df,
                fast_period=fast,
                slow_period=slow,
                initial_capital=initial_capital,
                spread=spread,
                slippage=slippage
            )
            
            result = engine.run_backtest()
            
            if result:
                results.append({
                    'fast_period': fast,
                    'slow_period': slow,
                    'total_return': result['total_return'],
                    'sharpe_ratio': result['sharpe_ratio'],
                    'max_drawdown': result['max_drawdown'],
                    'win_rate': result['win_rate'],
                    'profit_factor': result['profit_factor'],
                    'total_trades': result['total_trades']
                })
        
        # Sort by Sharpe Ratio (descending)
        results.sort(key=lambda x: x['sharpe_ratio'], reverse=True)
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/compare-conventional', methods=['POST'])
def compare_conventional():
    """Run backtest for conventional parameter pairs for comparison"""
    try:
        data = request.json
        period = data.get('period', 'all')
        initial_capital = float(data.get('initial_capital', 10000))
        spread = float(data.get('spread', 0.0003))
        slippage = float(data.get('slippage', 0.0001))
        
        # Get data
        df = data_loader.get_data_by_period(period)
        
        if df is None or len(df) == 0:
            return jsonify({'success': False, 'error': 'No data available'}), 400
        
        results = []
        
        for fast, slow in CONVENTIONAL_PAIRS:
            if len(df) < slow:
                continue
            
            engine = BacktestEngine(
                data=df,
                fast_period=fast,
                slow_period=slow,
                initial_capital=initial_capital,
                spread=spread,
                slippage=slippage
            )
            
            result = engine.run_backtest()
            
            if result:
                results.append({
                    'fast_period': fast,
                    'slow_period': slow,
                    'total_return': result['total_return'],
                    'sharpe_ratio': result['sharpe_ratio'],
                    'max_drawdown': result['max_drawdown'],
                    'win_rate': result['win_rate'],
                    'profit_factor': result['profit_factor'],
                    'total_trades': result['total_trades']
                })
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def convert_numpy_types(obj):
    """Convert numpy types to Python native types for JSON serialization"""
    if isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, pd.Timestamp):
        return obj.strftime('%Y-%m-%d')
    elif pd.isna(obj):
        return None
    else:
        return obj

@app.route('/api/generate-report', methods=['POST'])
def generate_report():
    """Generate and download CSV report of backtest results"""
    try:
        data = request.json
        results = data.get('results', [])
        
        if not results:
            return jsonify({'success': False, 'error': 'No results to export'}), 400
        
        # Create DataFrame
        df = pd.DataFrame(results)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'backtest_report_{timestamp}.csv'
        filepath = os.path.join('data', filename)
        
        # Save to CSV
        df.to_csv(filepath, index=False)
        
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)