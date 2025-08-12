#!/usr/bin/env python3
"""
Example usage of the Unified Transaction Processor
"""

import json
from transaction_processor import TransactionProcessor
from cost_basis_engine import CostBasisEngine


def example_search_by_symbol(json_file: str, symbol: str):
    """Example: Search transactions for a specific symbol"""
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    symbol_transactions = [
        tx for tx in data['transactions'] 
        if tx.get('symbol') == symbol
    ]
    
    print(f"\n=== Transactions for {symbol} ===")
    for tx in symbol_transactions:
        print(f"{tx['timestamp']}: {tx['type']} {tx.get('quantity', 0)} @ ${tx.get('price', 0)}")
    
    # Get position info
    if symbol in data['positions']:
        pos = data['positions'][symbol]
        print(f"\nCurrent Position:")
        print(f"  Quantity: {pos['total_quantity']}")
        print(f"  Avg Cost: ${pos['average_cost_basis']:.2f}")
        print(f"  Total Cost Basis: ${pos['total_cost_basis']:.2f}")


def example_calculate_portfolio_value(json_file: str, current_prices: dict):
    """Example: Calculate current portfolio value with given prices"""
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    total_value = 0.0
    total_cost = 0.0
    
    print("\n=== Portfolio Valuation ===")
    for symbol, position in data['positions'].items():
        if position['total_quantity'] > 0:
            current_price = current_prices.get(symbol, 0)
            market_value = position['total_quantity'] * current_price
            cost_basis = position['total_cost_basis']
            unrealized_gl = market_value - cost_basis
            
            total_value += market_value
            total_cost += cost_basis
            
            print(f"{symbol:6}: {position['total_quantity']:8.2f} @ ${current_price:8.2f} = ${market_value:10.2f} (P&L: ${unrealized_gl:8.2f})")
    
    total_unrealized = total_value - total_cost
    realized_gl = data['realized_gains_losses']['net_realized_gain_loss']
    total_gl = total_unrealized + realized_gl
    
    print(f"\n{'='*60}")
    print(f"Portfolio Market Value: ${total_value:,.2f}")
    print(f"Total Cost Basis:      ${total_cost:,.2f}")
    print(f"Unrealized P&L:        ${total_unrealized:,.2f}")
    print(f"Realized P&L:          ${realized_gl:,.2f}")
    print(f"Total P&L:             ${total_gl:,.2f}")


def example_tax_lot_analysis(json_file: str, symbol: str):
    """Example: Analyze tax lots for a specific symbol"""
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    if symbol not in data['positions']:
        print(f"No position found for {symbol}")
        return
    
    position = data['positions'][symbol]
    tax_lots = position.get('tax_lots', [])
    
    print(f"\n=== Tax Lot Analysis for {symbol} ===")
    print(f"{'Quantity':>10} {'Cost/Share':>12} {'Total Cost':>12} {'Acq Date':>12}")
    print("-" * 50)
    
    for lot in tax_lots:
        print(f"{lot['quantity']:>10.4f} ${lot['cost_basis_per_share']:>10.2f} ${lot['total_cost_basis']:>10.2f} {lot['acquisition_date'][:10]:>12}")


def main():
    """Example usage demonstrations"""
    json_file = 'unified_transactions.json'
    
    # Example stock prices (in a real application, you'd fetch these from an API)
    current_prices = {
        'AAPL': 175.00,
        'GOOGL': 140.00,
        'AMZN': 145.00,
        'TSLA': 250.00,
        'META': 520.00,
        'NVDA': 875.00,
        'MSFT': 420.00
    }
    
    print("Unified Transaction Processor - Example Usage")
    print("=" * 50)
    
    # Example 1: Search transactions for a specific symbol
    example_search_by_symbol(json_file, 'AAPL')
    
    # Example 2: Calculate portfolio value
    example_calculate_portfolio_value(json_file, current_prices)
    
    # Example 3: Tax lot analysis
    example_tax_lot_analysis(json_file, 'AAPL')
    
    # Example 4: Show wash sales summary
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    print(f"\n=== Wash Sales Summary ===")
    print(f"Total wash sales detected: {data['realized_gains_losses']['wash_sales_count']}")
    print(f"This may affect your tax reporting - consult a tax professional")


if __name__ == "__main__":
    main()