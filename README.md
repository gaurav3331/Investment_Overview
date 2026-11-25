# NSE Stock Portfolio Analytics & Backtesting System

## Project Overview

A Python and MySQL-based financial data analytics project that analyzes 10 NSE-listed stocks using approximately 10 years of historical market data.

The project builds a rule-based moving-average crossover strategy, backtests its historical performance, stores financial data in MySQL, and generates an automated Excel dashboard.

## Project Objectives

- Collect and process historical stock market data.
- Calculate technical indicators using Python.
- Generate algorithmic BUY and SELL signals.
- Backtest a multi-stock portfolio.
- Store market data and trading results in MySQL.
- Perform financial analysis using SQL.
- Generate an automated Excel performance dashboard.

## Technology Stack

| Technology | Application |
|---|---|
| Python | Data processing and backtesting |
| Pandas & NumPy | Financial data analysis |
| MySQL | Financial database |
| SQL | Portfolio and trading analysis |
| Excel | Automated dashboard |
| Matplotlib | Data visualization |
| yfinance | Historical market data |

## Stock Universe

The project analyzes the following 10 NSE stocks:

- Reliance Industries
- HDFC Bank
- ICICI Bank
- Infosys
- TCS
- ITC
- State Bank of India
- Larsen & Toubro
- Tata Motors
- Sun Pharmaceutical

## Strategy Methodology

**Strategy:** Moving Average Crossover

- BUY: 20-day moving average crosses above the 50-day moving average.
- SELL: 20-day moving average crosses below the 50-day moving average.
- Trading direction: Long only.
- Maximum simultaneous positions: 5.
- Initial capital: ₹10,00,000.
- Execution: Next trading day's opening price.

Signals are generated using historical closing prices and executed on the following trading day's open to avoid look-ahead bias.

## Technical Indicators

- 20-day Moving Average
- 50-day Moving Average
- 14-day Relative Strength Index
- 14-day Average True Range

## Database Design

The MySQL database contains six tables:

1. stocks
2. daily_prices
3. indicators
4. signals
5. trades
6. portfolio_daily

## Portfolio Analytics

The project evaluates:

- Total return
- Compound Annual Growth Rate (CAGR)
- Maximum drawdown
- Win rate
- Profit factor
- Stock-wise performance
- Sector-wise performance
- Monthly and yearly returns

## Excel Dashboard

The Python-generated Excel workbook contains:

- Portfolio performance summary
- Portfolio equity curve
- Drawdown analysis
- Stock-wise performance
- Monthly returns
- Trade history

## Project Structure

```text
stock_portfolio_analytics/
│
├── config/
├── data/
│   ├── raw/
│   └── processed/
│
├── src/
├── sql/
├── reports/
├── requirements.txt
├── README.md
└── .gitignore
```

## How to Run

1. Clone the repository.
2. Install dependencies using `pip install -r requirements.txt`.
3. Configure MySQL credentials in `.env`.
4. Create the database using `sql/schema.sql`.
5. Run the Python scripts in the required pipeline order.
6. Generate the Excel dashboard using `python -m src.export_excel`.

## Limitations

- The stock universe consists of currently selected stocks, creating potential survivorship and selection bias.
- Historical backtest results do not guarantee future performance.
- Benchmark comparison and further execution-cost validation are planned improvements.

## Disclaimer

This project is for educational and analytical purposes only. It is not investment advice.
