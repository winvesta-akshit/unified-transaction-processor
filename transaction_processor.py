#!/usr/bin/env python3
"""
Unified Transaction Processor
Processes trading data from multiple brokers (Alpaca, DriveWealth) and creates
a unified transaction format with support for corporate actions.
"""

import csv
import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from decimal import Decimal


@dataclass
class UnifiedTransaction:
    """Unified transaction object for all broker data"""
    id: str
    broker: str
    timestamp: str
    type: str  # BUY, SELL, DEPOSIT, WITHDRAWAL, FEE, DIVIDEND, SPLIT, MERGER, SPINOFF, SYMBOL_CHANGE
    symbol: Optional[str]
    original_symbol: Optional[str]
    company_name: Optional[str]
    quantity: Optional[float]
    original_quantity: Optional[float]
    price: Optional[float]
    original_price: Optional[float]
    total_amount: Optional[float]
    side: Optional[str]  # BUY, SELL, CORPORATE_ACTION
    status: str
    account_balance: Optional[float]
    fees: Optional[float]
    order_id: Optional[str]
    
    # Corporate action specific fields
    split_ratio: Optional[str] = None
    merger_details: Optional[Dict] = None
    spinoff_details: Optional[Dict] = None
    cost_basis_adjustment: Optional[float] = None
    wash_sale_adjustment: Optional[float] = None
    dividend_type: Optional[str] = None
    dividend_amount_per_share: Optional[float] = None


class TransactionProcessor:
    """Main processor for converting broker data to unified format"""
    
    def __init__(self):
        self.transactions: List[UnifiedTransaction] = []
        self.positions: Dict[str, Dict] = {}
        
    def process_alpaca_csv(self, filepath: str) -> None:
        """Process Alpaca CSV file"""
        with open(filepath, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                transaction = self._convert_alpaca_row(row)
                if transaction:
                    self.transactions.append(transaction)
    
    def process_drivewealth_csv(self, filepath: str) -> None:
        """Process DriveWealth CSV file"""
        with open(filepath, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                transaction = self._convert_drivewealth_row(row)
                if transaction:
                    self.transactions.append(transaction)
    
    def _convert_alpaca_row(self, row: Dict) -> Optional[UnifiedTransaction]:
        """Convert Alpaca CSV row to unified transaction"""
        # Skip non-fill activities
        if row['Activity Type'] != 'FILL':
            return None
            
        transaction_type = "BUY" if row['Side'] == 'buy' else "SELL"
        
        # Calculate fees (assuming minimal for Alpaca)
        fees = 0.0
        if row['Broker Fee Recorded'] == 'true' or row['Platform Fee Recorded'] == 'true':
            fees = 0.01  # Minimal fee assumption
        
        return UnifiedTransaction(
            id=row['ID'],
            broker='Alpaca',
            timestamp=row['Transaction Time'],
            type=transaction_type,
            symbol=row['Symbol'],
            original_symbol=None,
            company_name=None,  # Not provided in Alpaca data
            quantity=float(row['Qty']) if row['Qty'] else None,
            original_quantity=None,
            price=float(row['Price']) if row['Price'] else None,
            original_price=None,
            total_amount=float(row['Price']) * float(row['Qty']) if row['Price'] and row['Qty'] else None,
            side=transaction_type,
            status=row['Order Status'],
            account_balance=None,  # Not provided in this format
            fees=fees,
            order_id=row['Order ID']
        )
    
    def _convert_drivewealth_row(self, row: Dict) -> Optional[UnifiedTransaction]:
        """Convert DriveWealth CSV row to unified transaction"""
        transaction_type = self._determine_drivewealth_type(row)
        
        # Calculate total fees
        fees = self._calculate_drivewealth_fees(row)
        
        # Handle different transaction types
        if transaction_type in ['BUY', 'SELL']:
            return self._create_trade_transaction(row, transaction_type, fees)
        elif transaction_type == 'DEPOSIT':
            return self._create_deposit_transaction(row, fees)
        elif transaction_type == 'FEE':
            return self._create_fee_transaction(row, fees)
        elif transaction_type == 'MERGER':
            return self._create_merger_transaction(row, fees)
        elif transaction_type == 'DIVIDEND':
            return self._create_dividend_transaction(row, fees)
        
        return None
    
    def _determine_drivewealth_type(self, row: Dict) -> str:
        """Determine transaction type from DriveWealth row"""
        fin_tran_type = row['FinTranTypeID']
        comment = row['Comment'].lower()
        
        if fin_tran_type == 'SPUR':
            if 'buy' in comment:
                return 'BUY'
            elif 'sell' in comment:
                return 'SELL'
        elif fin_tran_type == 'CSR':
            if 'wire' in comment:
                return 'DEPOSIT'
        elif fin_tran_type == 'FEE':
            return 'FEE'
        elif row['MergerAcquisition Type']:
            return 'MERGER'
        elif row['Dividend Type']:
            return 'DIVIDEND'
        
        return 'OTHER'
    
    def _calculate_drivewealth_fees(self, row: Dict) -> float:
        """Calculate total fees from DriveWealth row"""
        fee_fields = ['FeeSec', 'FeeTaf', 'FeeBase', 'FeeXtraShares', 'FeeExchange']
        total_fees = 0.0
        
        for field in fee_fields:
            if row[field]:
                try:
                    total_fees += float(row[field])
                except ValueError:
                    continue
                    
        return total_fees
    
    def _create_trade_transaction(self, row: Dict, transaction_type: str, fees: float) -> UnifiedTransaction:
        """Create trade transaction from DriveWealth row"""
        quantity = float(row['FillQty']) if row['FillQty'] else None
        price = float(row['FillPx']) if row['FillPx'] else None
        total_amount = float(row['TranAmount']) if row['TranAmount'] else None
        
        return UnifiedTransaction(
            id=row['ID'],
            broker='DriveWealth',
            timestamp=row['TranWhen'],
            type=transaction_type,
            symbol=row['Instrument Symbol'],
            original_symbol=None,
            company_name=row['Instrument Name'],
            quantity=quantity,
            original_quantity=None,
            price=price,
            original_price=None,
            total_amount=total_amount,
            side=transaction_type,
            status='FILLED',
            account_balance=float(row['AccountBalance']) if row['AccountBalance'] else None,
            fees=fees,
            order_id=row['OrderID']
        )
    
    def _create_deposit_transaction(self, row: Dict, fees: float) -> UnifiedTransaction:
        """Create deposit transaction from DriveWealth row"""
        return UnifiedTransaction(
            id=row['ID'],
            broker='DriveWealth',
            timestamp=row['TranWhen'],
            type='DEPOSIT',
            symbol=None,
            original_symbol=None,
            company_name=None,
            quantity=None,
            original_quantity=None,
            price=None,
            original_price=None,
            total_amount=float(row['AccountAmount']) if row['AccountAmount'] else None,
            side='DEPOSIT',
            status='COMPLETED',
            account_balance=float(row['AccountBalance']) if row['AccountBalance'] else None,
            fees=fees,
            order_id=None
        )
    
    def _create_fee_transaction(self, row: Dict, fees: float) -> UnifiedTransaction:
        """Create fee transaction from DriveWealth row"""
        return UnifiedTransaction(
            id=row['ID'],
            broker='DriveWealth',
            timestamp=row['TranWhen'],
            type='FEE',
            symbol=None,
            original_symbol=None,
            company_name=None,
            quantity=None,
            original_quantity=None,
            price=None,
            original_price=None,
            total_amount=float(row['TranAmount']) if row['TranAmount'] else None,
            side='FEE',
            status='COMPLETED',
            account_balance=float(row['AccountBalance']) if row['AccountBalance'] else None,
            fees=fees,
            order_id=None
        )
    
    def _create_merger_transaction(self, row: Dict, fees: float) -> UnifiedTransaction:
        """Create merger transaction from DriveWealth row"""
        merger_details = {
            'type': row['MergerAcquisition Type'],
            'acquirer_id': row['MergerAcquisition Acquirer ID'],
            'acquirer_symbol': row['MergerAcquisition Acquirer Symbol'],
            'acquirer_name': row['MergerAcquisition Acquirer Name'],
            'acquiree_name': row['MergerAcquisition Acquiree Name'],
            'acquiree_id': row['MergerAcquisition Acquiree ID'],
            'acquiree_symbol': row['MergerAcquisition Acquiree Symbol']
        }
        
        return UnifiedTransaction(
            id=row['ID'],
            broker='DriveWealth',
            timestamp=row['TranWhen'],
            type='MERGER',
            symbol=row['Instrument Symbol'],
            original_symbol=row['MergerAcquisition Acquiree Symbol'],
            company_name=row['Instrument Name'],
            quantity=float(row['PositionDelta']) if row['PositionDelta'] else None,
            original_quantity=None,
            price=None,
            original_price=None,
            total_amount=float(row['TranAmount']) if row['TranAmount'] else None,
            side='CORPORATE_ACTION',
            status='COMPLETED',
            account_balance=float(row['AccountBalance']) if row['AccountBalance'] else None,
            fees=fees,
            order_id=None,
            merger_details=merger_details
        )
    
    def _create_dividend_transaction(self, row: Dict, fees: float) -> UnifiedTransaction:
        """Create dividend transaction from DriveWealth row"""
        return UnifiedTransaction(
            id=row['ID'],
            broker='DriveWealth',
            timestamp=row['TranWhen'],
            type='DIVIDEND',
            symbol=row['Instrument Symbol'],
            original_symbol=None,
            company_name=row['Instrument Name'],
            quantity=None,
            original_quantity=None,
            price=None,
            original_price=None,
            total_amount=float(row['TranAmount']) if row['TranAmount'] else None,
            side='DIVIDEND',
            status='COMPLETED',
            account_balance=float(row['AccountBalance']) if row['AccountBalance'] else None,
            fees=fees,
            order_id=None,
            dividend_type=row['Dividend Type'],
            dividend_amount_per_share=float(row['Dividend AmountPerShare']) if row['Dividend AmountPerShare'] else None
        )
    
    def calculate_positions(self) -> Dict[str, Dict]:
        """Calculate current positions from transactions"""
        positions = {}
        
        for transaction in sorted(self.transactions, key=lambda x: x.timestamp):
            if transaction.symbol and transaction.type in ['BUY', 'SELL']:
                if transaction.symbol not in positions:
                    positions[transaction.symbol] = {
                        'quantity': 0.0,
                        'total_cost': 0.0,
                        'avg_cost_basis': 0.0,
                        'transactions': []
                    }
                
                pos = positions[transaction.symbol]
                
                if transaction.type == 'BUY':
                    pos['quantity'] += transaction.quantity or 0
                    pos['total_cost'] += transaction.total_amount or 0
                elif transaction.type == 'SELL':
                    pos['quantity'] -= transaction.quantity or 0
                    # For sells, reduce total cost proportionally
                    if pos['quantity'] > 0:
                        sell_ratio = (transaction.quantity or 0) / (pos['quantity'] + (transaction.quantity or 0))
                        pos['total_cost'] *= (1 - sell_ratio)
                
                # Calculate average cost basis
                if pos['quantity'] > 0:
                    pos['avg_cost_basis'] = pos['total_cost'] / pos['quantity']
                
                pos['transactions'].append(transaction.id)
        
        return positions
    
    def generate_unified_json(self, output_path: str) -> None:
        """Generate unified JSON output"""
        # Sort transactions by timestamp
        sorted_transactions = sorted(self.transactions, key=lambda x: x.timestamp)
        
        # Calculate positions
        positions = self.calculate_positions()
        
        # Prepare data for JSON serialization
        transactions_data = []
        for transaction in sorted_transactions:
            tx_dict = asdict(transaction)
            # Convert None values to null for JSON
            transactions_data.append(tx_dict)
        
        # Create summary data
        summary = {
            'total_transactions': len(self.transactions),
            'brokers': list(set(tx.broker for tx in self.transactions)),
            'date_range': {
                'start': min(tx.timestamp for tx in self.transactions) if self.transactions else None,
                'end': max(tx.timestamp for tx in self.transactions) if self.transactions else None
            },
            'transaction_types': list(set(tx.type for tx in self.transactions)),
            'symbols': list(set(tx.symbol for tx in self.transactions if tx.symbol))
        }
        
        # Create final output structure
        output_data = {
            'summary': summary,
            'transactions': transactions_data,
            'positions': positions,
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'processor_version': '1.0.0'
            }
        }
        
        # Write to JSON file
        with open(output_path, 'w', encoding='utf-8') as file:
            json.dump(output_data, file, indent=2, default=str)


def main():
    """Main execution function"""
    processor = TransactionProcessor()
    
    print("Processing Alpaca CSV...")
    processor.process_alpaca_csv('Sample-Input-Files/Alpaca.csv')
    
    print("Processing DriveWealth CSV...")
    processor.process_drivewealth_csv('Sample-Input-Files/DriveWealth.csv')
    
    print(f"Processed {len(processor.transactions)} transactions")
    
    print("Generating unified JSON...")
    processor.generate_unified_json('unified_transactions.json')
    
    print("Processing complete! Output saved to unified_transactions.json")


if __name__ == "__main__":
    main()