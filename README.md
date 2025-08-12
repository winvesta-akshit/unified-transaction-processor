# Unified Transaction Processor

A comprehensive Python-based system for processing trading data from multiple brokers (Alpaca, DriveWealth) with advanced cost basis tracking and corporate actions support.

## Features

### 🔄 Multi-Broker Support
- **Alpaca**: Processes trading fills and executions
- **DriveWealth**: Handles trades, deposits, fees, dividends, and corporate actions
- Unified transaction format across all brokers

### 💰 Advanced Cost Basis Tracking
- **Multiple Accounting Methods**: FIFO, LIFO, and Average Cost
- **Tax Lot Management**: Individual lot tracking for accurate cost basis
- **Wash Sale Rules**: Automatic detection and adjustment per IRS regulations
- **Realized P&L Tracking**: Complete gain/loss calculations

### 🏢 Corporate Actions Support
- **Stock Splits**: Automatic quantity and cost basis adjustments
- **Mergers & Acquisitions**: Position conversions and tracking
- **Spin-offs**: Cost basis allocation between entities
- **Dividends**: Including return of capital adjustments
- **Symbol Changes**: Maintains position continuity

## Installation

```bash
git clone <repository-url>
cd Sunny-Malhi-Schedule-FA
```

No additional dependencies required - uses Python standard library only.

## Usage

### Basic Processing

```bash
python3 main.py
```

This will:
1. Process `Sample-Input-Files/Alpaca.csv`
2. Process `Sample-Input-Files/DriveWealth.csv`
3. Calculate cost basis and positions
4. Generate `unified_transactions.json`

### Custom Processing

```python
from transaction_processor import TransactionProcessor
from cost_basis_engine import CostBasisEngine

# Initialize processors
processor = TransactionProcessor()
cost_engine = CostBasisEngine(accounting_method='FIFO')

# Process files
processor.process_alpaca_csv('path/to/alpaca.csv')
processor.process_drivewealth_csv('path/to/drivewealth.csv')

# Generate output
processor.generate_unified_json('output.json')
```

## File Structure

```
.
├── main.py                     # Main execution script
├── transaction_processor.py    # Core transaction processing
├── cost_basis_engine.py       # Advanced cost basis calculations
├── unified_transactions.json   # Generated output
├── Sample-Input-Files/
│   ├── Alpaca.csv             # Alpaca trading data
│   └── DriveWealth.csv        # DriveWealth trading data
└── README.md                  # This file
```

## Input Data Formats

### Alpaca CSV Format
Required columns:
- `ID`, `Activity Type`, `Transaction Time`, `Type`, `Price`, `Qty`, `Side`, `Symbol`, `Order Status`, `Order ID`

### DriveWealth CSV Format
Required columns:
- `ID`, `TranWhen`, `FinTranTypeID`, `FillQty`, `FillPx`, `TranAmount`, `AccountBalance`, `Instrument Symbol`, `Instrument Name`

## Output Format

The generated JSON contains:

```json
{
  "summary": {
    "total_transactions": 1568,
    "brokers": ["DriveWealth", "Alpaca"],
    "date_range": {"start": "...", "end": "..."},
    "transaction_types": ["BUY", "SELL", "DEPOSIT", "FEE", "DIVIDEND"],
    "symbols": ["AAPL", "GOOGL", "..."],
    "positions_count": 102,
    "accounting_method": "FIFO"
  },
  "transactions": [...],
  "positions": {
    "AAPL": {
      "symbol": "AAPL",
      "total_quantity": 127.1529,
      "average_cost_basis": -157.29,
      "total_cost_basis": -19998.45,
      "tax_lots": [...],
      "corporate_actions": [...]
    }
  },
  "realized_gains_losses": {
    "total_realized_gains": 45123.45,
    "total_realized_losses": 67890.12,
    "net_realized_gain_loss": -22766.67,
    "wash_sales_count": 15,
    "details": [...]
  },
  "metadata": {...}
}
```

## Transaction Types Supported

### Trading Transactions
- **BUY**: Purchase transactions
- **SELL**: Sale transactions

### Cash Transactions
- **DEPOSIT**: Cash deposits/wire transfers
- **WITHDRAWAL**: Cash withdrawals
- **FEE**: Account fees and charges

### Income Transactions
- **DIVIDEND**: Dividend payments
- **INTEREST**: Interest payments

### Corporate Actions
- **SPLIT**: Stock splits and stock dividends
- **MERGER**: Merger and acquisition events
- **SPINOFF**: Corporate spin-offs
- **SYMBOL_CHANGE**: Ticker symbol changes

## Cost Basis Calculation Methods

### FIFO (First In, First Out)
- Default method
- Sells oldest shares first
- Commonly used for tax optimization

### LIFO (Last In, First Out)
- Sells newest shares first
- Alternative accounting method

### Average Cost
- Uses weighted average cost
- Simplified calculation method

## Advanced Features

### Wash Sale Detection
Automatically identifies and adjusts for wash sales per IRS rules:
- Tracks sales with losses
- Identifies repurchases within 30-day window
- Adjusts cost basis of new purchases
- Defers loss recognition

### Corporate Action Processing
- **Stock Splits**: Adjusts quantity and cost basis proportionally
- **Mergers**: Handles cash and stock transactions
- **Spin-offs**: Allocates cost basis between parent and new entity
- **Return of Capital**: Reduces cost basis for special dividends

### Tax Lot Tracking
Maintains detailed records for each purchase:
- Individual acquisition dates
- Separate cost basis calculations
- Wash sale adjustments per lot
- Corporate action history

## Data Validation

The system includes validation for:
- Required field presence
- Numeric data integrity
- Date format consistency
- Symbol standardization
- Transaction type mapping

## Performance

- Processes 1,500+ transactions in seconds
- Memory efficient tax lot management
- Scalable to large portfolios
- Real-time cost basis updates

## Error Handling

- Graceful handling of malformed data
- Detailed error reporting
- Fallback mechanisms for missing fields
- Validation warnings for data quality

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues or questions:
1. Check existing documentation
2. Review sample data formats
3. Submit detailed issue reports
4. Include sample data (anonymized)

---

**Note**: This system is designed for portfolio tracking and analysis. Consult with tax professionals for official tax reporting requirements.