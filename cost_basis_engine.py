#!/usr/bin/env python3
"""
Cost Basis Tracking Engine
Advanced cost basis calculations with support for corporate actions,
wash sale rules, and different accounting methods (FIFO, LIFO, Average Cost).
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
import json


@dataclass
class TaxLot:
    """Individual tax lot for cost basis tracking"""
    id: str
    symbol: str
    quantity: float
    cost_basis_per_share: float
    acquisition_date: str
    transaction_id: str
    wash_sale_adjustment: float = 0.0
    
    @property
    def total_cost_basis(self) -> float:
        return self.quantity * self.cost_basis_per_share


@dataclass
class Position:
    """Current position with cost basis tracking"""
    symbol: str
    total_quantity: float
    tax_lots: List[TaxLot]
    corporate_actions: List[Dict]
    unrealized_gain_loss: float = 0.0
    
    @property
    def average_cost_basis(self) -> float:
        if self.total_quantity <= 0:
            return 0.0
        total_cost = sum(lot.total_cost_basis for lot in self.tax_lots)
        return total_cost / self.total_quantity
    
    @property
    def total_cost_basis(self) -> float:
        return sum(lot.total_cost_basis for lot in self.tax_lots)


class CostBasisEngine:
    """Advanced cost basis tracking with corporate actions support"""
    
    def __init__(self, accounting_method: str = 'FIFO'):
        """
        Initialize cost basis engine
        
        Args:
            accounting_method: 'FIFO', 'LIFO', or 'AVERAGE_COST'
        """
        self.accounting_method = accounting_method
        self.positions: Dict[str, Position] = {}
        self.realized_gains_losses: List[Dict] = []
        self.wash_sales: List[Dict] = []
        
    def process_transaction(self, transaction: Dict) -> None:
        """Process a transaction and update cost basis"""
        tx_type = transaction['type']
        symbol = transaction['symbol']
        
        if not symbol:
            return
        
        if tx_type == 'BUY':
            self._process_buy(transaction)
        elif tx_type == 'SELL':
            self._process_sell(transaction)
        elif tx_type == 'SPLIT':
            self._process_stock_split(transaction)
        elif tx_type == 'MERGER':
            self._process_merger(transaction)
        elif tx_type == 'SPINOFF':
            self._process_spinoff(transaction)
        elif tx_type == 'DIVIDEND':
            self._process_dividend(transaction)
    
    def _process_buy(self, transaction: Dict) -> None:
        """Process buy transaction"""
        symbol = transaction['symbol']
        quantity = transaction['quantity']
        total_amount = transaction['total_amount']
        fees = transaction.get('fees', 0.0) or 0.0
        
        # Calculate cost basis per share including fees
        cost_basis_per_share = (total_amount + fees) / quantity
        
        # Create tax lot
        tax_lot = TaxLot(
            id=f"{transaction['id']}_lot",
            symbol=symbol,
            quantity=quantity,
            cost_basis_per_share=cost_basis_per_share,
            acquisition_date=transaction['timestamp'],
            transaction_id=transaction['id']
        )
        
        # Add to position
        if symbol not in self.positions:
            self.positions[symbol] = Position(
                symbol=symbol,
                total_quantity=0.0,
                tax_lots=[],
                corporate_actions=[]
            )
        
        self.positions[symbol].tax_lots.append(tax_lot)
        self.positions[symbol].total_quantity += quantity
        
        # Check for wash sale adjustment
        self._check_wash_sale(transaction, tax_lot)
    
    def _process_sell(self, transaction: Dict) -> None:
        """Process sell transaction"""
        symbol = transaction['symbol']
        quantity_to_sell = transaction['quantity']
        sale_proceeds = transaction['total_amount']
        fees = transaction.get('fees', 0.0) or 0.0
        sale_date = transaction['timestamp']
        
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        remaining_to_sell = quantity_to_sell
        total_cost_basis = 0.0
        sold_lots = []
        
        # Determine which lots to sell based on accounting method
        lots_to_process = self._get_lots_for_sale(position, self.accounting_method)
        
        for lot in lots_to_process:
            if remaining_to_sell <= 0:
                break
            
            if lot.quantity <= remaining_to_sell:
                # Sell entire lot
                sold_quantity = lot.quantity
                cost_basis = lot.total_cost_basis
                remaining_to_sell -= sold_quantity
                
                # Remove lot from position
                position.tax_lots.remove(lot)
            else:
                # Partial sale
                sold_quantity = remaining_to_sell
                cost_basis = lot.cost_basis_per_share * sold_quantity
                
                # Reduce lot quantity
                lot.quantity -= sold_quantity
                remaining_to_sell = 0
            
            total_cost_basis += cost_basis
            sold_lots.append({
                'lot_id': lot.id,
                'quantity': sold_quantity,
                'cost_basis': cost_basis,
                'acquisition_date': lot.acquisition_date
            })
        
        # Update position quantity
        position.total_quantity -= quantity_to_sell
        
        # Calculate realized gain/loss
        net_proceeds = sale_proceeds - fees
        realized_gain_loss = net_proceeds - total_cost_basis
        
        # Record realized gain/loss
        self.realized_gains_losses.append({
            'symbol': symbol,
            'sale_date': sale_date,
            'quantity': quantity_to_sell,
            'proceeds': net_proceeds,
            'cost_basis': total_cost_basis,
            'gain_loss': realized_gain_loss,
            'sold_lots': sold_lots,
            'transaction_id': transaction['id']
        })
        
        # Check for wash sale
        self._check_wash_sale_on_loss(transaction, realized_gain_loss)
    
    def _get_lots_for_sale(self, position: Position, method: str) -> List[TaxLot]:
        """Get tax lots in order for sale based on accounting method"""
        if method == 'FIFO':
            return sorted(position.tax_lots, key=lambda x: x.acquisition_date)
        elif method == 'LIFO':
            return sorted(position.tax_lots, key=lambda x: x.acquisition_date, reverse=True)
        else:  # AVERAGE_COST
            return position.tax_lots.copy()
    
    def _process_stock_split(self, transaction: Dict) -> None:
        """Process stock split"""
        symbol = transaction['symbol']
        split_ratio = transaction.get('split_ratio', '1:1')
        
        if symbol not in self.positions:
            return
        
        # Parse split ratio (e.g., "2:1" means 2 new shares for 1 old share)
        try:
            new_shares, old_shares = map(int, split_ratio.split(':'))
            split_multiplier = new_shares / old_shares
        except (ValueError, ZeroDivisionError):
            return
        
        position = self.positions[symbol]
        
        # Adjust all tax lots
        for lot in position.tax_lots:
            lot.quantity *= split_multiplier
            lot.cost_basis_per_share /= split_multiplier
        
        # Update total quantity
        position.total_quantity *= split_multiplier
        
        # Record corporate action
        position.corporate_actions.append({
            'type': 'SPLIT',
            'date': transaction['timestamp'],
            'ratio': split_ratio,
            'multiplier': split_multiplier,
            'transaction_id': transaction['id']
        })
    
    def _process_merger(self, transaction: Dict) -> None:
        """Process merger/acquisition"""
        symbol = transaction['symbol']
        merger_details = transaction.get('merger_details', {})
        
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        
        # Record corporate action
        position.corporate_actions.append({
            'type': 'MERGER',
            'date': transaction['timestamp'],
            'details': merger_details,
            'transaction_id': transaction['id']
        })
        
        # For cash mergers, this would trigger a sale
        # For stock mergers, shares would be converted
        # Implementation depends on merger type
    
    def _process_spinoff(self, transaction: Dict) -> None:
        """Process spinoff"""
        symbol = transaction['symbol']
        spinoff_details = transaction.get('spinoff_details', {})
        
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        
        # Record corporate action
        position.corporate_actions.append({
            'type': 'SPINOFF',
            'date': transaction['timestamp'],
            'details': spinoff_details,
            'transaction_id': transaction['id']
        })
        
        # Spinoffs typically create new positions
        # Cost basis is allocated between parent and spun-off entity
    
    def _process_dividend(self, transaction: Dict) -> None:
        """Process dividend (may affect cost basis for return of capital)"""
        symbol = transaction['symbol']
        dividend_type = transaction.get('dividend_type', 'ORDINARY')
        
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        
        # For return of capital dividends, reduce cost basis
        if dividend_type == 'RETURN_OF_CAPITAL':
            dividend_per_share = transaction.get('dividend_amount_per_share', 0.0)
            
            for lot in position.tax_lots:
                lot.cost_basis_per_share = max(0, lot.cost_basis_per_share - dividend_per_share)
        
        # Record corporate action
        position.corporate_actions.append({
            'type': 'DIVIDEND',
            'date': transaction['timestamp'],
            'dividend_type': dividend_type,
            'amount_per_share': transaction.get('dividend_amount_per_share'),
            'total_amount': transaction.get('total_amount'),
            'transaction_id': transaction['id']
        })
    
    def _check_wash_sale(self, buy_transaction: Dict, new_lot: TaxLot) -> None:
        """Check for wash sale rule application on new purchase"""
        symbol = buy_transaction['symbol']
        timestamp_str = buy_transaction['timestamp']
        
        # Handle various datetime formats
        try:
            if timestamp_str.endswith('Z'):
                buy_date = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            elif '+00:00' in timestamp_str:
                buy_date = datetime.fromisoformat(timestamp_str)
            else:
                # Try parsing without timezone info
                buy_date = datetime.fromisoformat(timestamp_str.split('+')[0].split('Z')[0])
        except ValueError:
            return  # Skip wash sale check if datetime parsing fails
        
        # Look for sales with losses in the 30 days before and after
        start_date = buy_date - timedelta(days=30)
        end_date = buy_date + timedelta(days=30)
        
        for realized_gl in self.realized_gains_losses:
            if (realized_gl['symbol'] == symbol and 
                realized_gl['gain_loss'] < 0):  # Loss sale
                
                try:
                    sale_date_str = realized_gl['sale_date']
                    if sale_date_str.endswith('Z'):
                        sale_date = datetime.fromisoformat(sale_date_str.replace('Z', '+00:00'))
                    elif '+00:00' in sale_date_str:
                        sale_date = datetime.fromisoformat(sale_date_str)
                    else:
                        sale_date = datetime.fromisoformat(sale_date_str.split('+')[0].split('Z')[0])
                except ValueError:
                    continue
                
                if start_date <= sale_date <= end_date:
                    # Wash sale detected - defer loss
                    wash_sale_loss = abs(realized_gl['gain_loss'])
                    new_lot.wash_sale_adjustment += wash_sale_loss
                    new_lot.cost_basis_per_share += wash_sale_loss / new_lot.quantity
                    
                    self.wash_sales.append({
                        'symbol': symbol,
                        'loss_sale_date': realized_gl['sale_date'],
                        'buy_date': buy_transaction['timestamp'],
                        'deferred_loss': wash_sale_loss,
                        'new_lot_id': new_lot.id
                    })
    
    def _check_wash_sale_on_loss(self, sell_transaction: Dict, realized_gain_loss: float) -> None:
        """Check if this loss sale triggers wash sale rule"""
        if realized_gain_loss >= 0:  # No loss, no wash sale
            return
        
        symbol = sell_transaction['symbol']
        try:
            timestamp_str = sell_transaction['timestamp']
            if timestamp_str.endswith('Z'):
                sale_date = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            elif '+00:00' in timestamp_str:
                sale_date = datetime.fromisoformat(timestamp_str)
            else:
                sale_date = datetime.fromisoformat(timestamp_str.split('+')[0].split('Z')[0])
        except ValueError:
            return
        
        # Implementation would check for purchases within wash sale period
        # and adjust accordingly
    
    def get_position_summary(self, symbol: str) -> Optional[Dict]:
        """Get detailed position summary for a symbol"""
        if symbol not in self.positions:
            return None
        
        position = self.positions[symbol]
        
        return {
            'symbol': symbol,
            'total_quantity': position.total_quantity,
            'average_cost_basis': position.average_cost_basis,
            'total_cost_basis': position.total_cost_basis,
            'tax_lots': [
                {
                    'quantity': lot.quantity,
                    'cost_basis_per_share': lot.cost_basis_per_share,
                    'total_cost_basis': lot.total_cost_basis,
                    'acquisition_date': lot.acquisition_date,
                    'wash_sale_adjustment': lot.wash_sale_adjustment
                }
                for lot in position.tax_lots
            ],
            'corporate_actions': position.corporate_actions
        }
    
    def get_all_positions_summary(self) -> Dict:
        """Get summary of all positions"""
        return {
            symbol: self.get_position_summary(symbol)
            for symbol in self.positions.keys()
        }
    
    def get_realized_gains_losses_summary(self) -> Dict:
        """Get summary of all realized gains and losses"""
        total_gains = sum(gl['gain_loss'] for gl in self.realized_gains_losses if gl['gain_loss'] > 0)
        total_losses = sum(gl['gain_loss'] for gl in self.realized_gains_losses if gl['gain_loss'] < 0)
        
        return {
            'total_realized_gains': total_gains,
            'total_realized_losses': abs(total_losses),
            'net_realized_gain_loss': total_gains + total_losses,
            'total_transactions': len(self.realized_gains_losses),
            'wash_sales_count': len(self.wash_sales),
            'details': self.realized_gains_losses
        }