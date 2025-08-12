#!/usr/bin/env python3
"""
Main script to process trading data and generate unified transaction JSON
with advanced cost basis tracking and corporate actions support.
"""

import json
import sys
from datetime import datetime
from transaction_processor import TransactionProcessor
from cost_basis_engine import CostBasisEngine


def main():
    """Main execution function"""
    print("=" * 60)
    print("Unified Transaction Processor with Cost Basis Tracking")
    print("=" * 60)
    
    # Initialize processors
    transaction_processor = TransactionProcessor()
    cost_basis_engine = CostBasisEngine(accounting_method='FIFO')
    
    try:
        # Process CSV files
        print("\n1. Processing Alpaca CSV...")
        transaction_processor.process_alpaca_csv('Sample-Input-Files/Alpaca.csv')
        alpaca_count = len(transaction_processor.transactions)
        print(f"   ✓ Processed {alpaca_count} Alpaca transactions")
        
        print("\n2. Processing DriveWealth CSV...")
        drivewealth_start = len(transaction_processor.transactions)
        transaction_processor.process_drivewealth_csv('Sample-Input-Files/DriveWealth.csv')
        drivewealth_count = len(transaction_processor.transactions) - drivewealth_start
        print(f"   ✓ Processed {drivewealth_count} DriveWealth transactions")
        
        total_transactions = len(transaction_processor.transactions)
        print(f"\n   📊 Total transactions processed: {total_transactions}")
        
        # Process transactions through cost basis engine
        print("\n3. Calculating cost basis and positions...")
        processed_count = 0
        for transaction in transaction_processor.transactions:
            # Convert dataclass to dict for cost basis engine
            tx_dict = {
                'id': transaction.id,
                'type': transaction.type,
                'symbol': transaction.symbol,
                'quantity': transaction.quantity,
                'total_amount': transaction.total_amount,
                'fees': transaction.fees,
                'timestamp': transaction.timestamp,
                'split_ratio': transaction.split_ratio,
                'merger_details': transaction.merger_details,
                'spinoff_details': transaction.spinoff_details,
                'dividend_type': transaction.dividend_type,
                'dividend_amount_per_share': transaction.dividend_amount_per_share
            }
            cost_basis_engine.process_transaction(tx_dict)
            processed_count += 1
        
        print(f"   ✓ Processed {processed_count} transactions for cost basis")
        
        # Generate enhanced unified JSON
        print("\n4. Generating unified JSON with cost basis data...")
        
        # Get basic transaction data
        sorted_transactions = sorted(transaction_processor.transactions, key=lambda x: x.timestamp)
        transactions_data = []
        for transaction in sorted_transactions:
            tx_dict = {
                'id': transaction.id,
                'broker': transaction.broker,
                'timestamp': transaction.timestamp,
                'type': transaction.type,
                'symbol': transaction.symbol,
                'original_symbol': transaction.original_symbol,
                'company_name': transaction.company_name,
                'quantity': transaction.quantity,
                'original_quantity': transaction.original_quantity,
                'price': transaction.price,
                'original_price': transaction.original_price,
                'total_amount': transaction.total_amount,
                'side': transaction.side,
                'status': transaction.status,
                'account_balance': transaction.account_balance,
                'fees': transaction.fees,
                'order_id': transaction.order_id,
                'split_ratio': transaction.split_ratio,
                'merger_details': transaction.merger_details,
                'spinoff_details': transaction.spinoff_details,
                'cost_basis_adjustment': transaction.cost_basis_adjustment,
                'wash_sale_adjustment': transaction.wash_sale_adjustment,
                'dividend_type': transaction.dividend_type,
                'dividend_amount_per_share': transaction.dividend_amount_per_share
            }
            transactions_data.append(tx_dict)
        
        # Get enhanced position data from cost basis engine
        positions_with_cost_basis = cost_basis_engine.get_all_positions_summary()
        
        # Get realized gains/losses
        realized_gl_summary = cost_basis_engine.get_realized_gains_losses_summary()
        
        # Create comprehensive summary
        transaction_types = list(set(tx.type for tx in transaction_processor.transactions))
        symbols = list(set(tx.symbol for tx in transaction_processor.transactions if tx.symbol))
        brokers = list(set(tx.broker for tx in transaction_processor.transactions))
        
        summary = {
            'total_transactions': total_transactions,
            'brokers': brokers,
            'date_range': {
                'start': min(tx.timestamp for tx in transaction_processor.transactions) if transaction_processor.transactions else None,
                'end': max(tx.timestamp for tx in transaction_processor.transactions) if transaction_processor.transactions else None
            },
            'transaction_types': transaction_types,
            'symbols': symbols,
            'positions_count': len(positions_with_cost_basis),
            'accounting_method': cost_basis_engine.accounting_method
        }
        
        # Create final comprehensive output
        output_data = {
            'summary': summary,
            'transactions': transactions_data,
            'positions': positions_with_cost_basis,
            'realized_gains_losses': realized_gl_summary,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'processor_version': '1.0.0',
                'includes_cost_basis': True,
                'includes_corporate_actions': True,
                'wash_sale_tracking': True
            }
        }
        
        # Write to JSON file
        output_filename = 'unified_transactions.json'
        with open(output_filename, 'w', encoding='utf-8') as file:
            json.dump(output_data, file, indent=2, default=str)
        
        print(f"   ✓ Generated {output_filename}")
        
        # Print summary statistics
        print("\n" + "=" * 60)
        print("PROCESSING SUMMARY")
        print("=" * 60)
        print(f"📁 Input Files:")
        print(f"   • Alpaca CSV: {alpaca_count} transactions")
        print(f"   • DriveWealth CSV: {drivewealth_count} transactions")
        print(f"\n📊 Transaction Analysis:")
        print(f"   • Total Transactions: {total_transactions}")
        print(f"   • Unique Symbols: {len(symbols)}")
        print(f"   • Transaction Types: {', '.join(transaction_types)}")
        print(f"   • Date Range: {summary['date_range']['start']} to {summary['date_range']['end']}")
        print(f"\n💰 Portfolio Analysis:")
        print(f"   • Current Positions: {len(positions_with_cost_basis)}")
        print(f"   • Realized Transactions: {realized_gl_summary['total_transactions']}")
        print(f"   • Net Realized P&L: ${realized_gl_summary['net_realized_gain_loss']:,.2f}")
        print(f"   • Wash Sales Detected: {realized_gl_summary['wash_sales_count']}")
        
        if positions_with_cost_basis:
            print(f"\n📈 Current Holdings:")
            for symbol, position in positions_with_cost_basis.items():
                if position and position['total_quantity'] > 0:
                    print(f"   • {symbol}: {position['total_quantity']:.4f} shares @ ${position['average_cost_basis']:.2f} avg cost")
        
        print(f"\n✅ Processing complete! Output saved to {output_filename}")
        
    except FileNotFoundError as e:
        print(f"❌ Error: Could not find input file - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error during processing: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()