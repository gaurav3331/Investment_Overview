
import pandas as pd
import numpy as np

# Load backtest data
trades = pd.read_csv(
    "data/processed/backtest_trades.csv"
)

portfolio = pd.read_csv(
    "data/processed/portfolio_daily.csv"
)

portfolio["Date"] = pd.to_datetime(portfolio["Date"])

# ==================================
# 1. STOCK-WISE PERFORMANCE
# ==================================

closed_trades = trades[
    trades["Trade_Status"] == "CLOSED"
].copy()

closed_trades["Net_PnL"] = pd.to_numeric(
    closed_trades["Net_PnL"],
    errors="coerce"
)

stock_analysis = closed_trades.groupby(
    "Symbol"
).agg(
    Total_Trades=("Net_PnL", "count"),
    Total_PnL=("Net_PnL", "sum"),
    Average_PnL=("Net_PnL", "mean"),
    Winning_Trades=("Net_PnL", lambda x: (x > 0).sum())
).reset_index()

stock_analysis["Win_Rate"] = (
    stock_analysis["Winning_Trades"] /
    stock_analysis["Total_Trades"]
)

stock_analysis = stock_analysis.sort_values(
    "Total_PnL",
    ascending=False
)

print("\n========== STOCK-WISE PERFORMANCE ==========")

print(stock_analysis.round(2).to_string(index=False))

stock_analysis.to_csv(
    "reports/stock_wise_analysis.csv",
    index=False
)

# ==================================
# 2. MONTHLY PORTFOLIO RETURNS
# ==================================

portfolio = portfolio.sort_values("Date").copy()

# Add initial capital as the starting equity
first_date = portfolio["Date"].iloc[0]

baseline = pd.DataFrame({
    "Date": [first_date - pd.Timedelta(days=1)],
    "Portfolio_Value": [1000000]
})

monthly_data = pd.concat(
    [baseline, portfolio[["Date", "Portfolio_Value"]]],
    ignore_index=True
)

monthly_data = monthly_data.set_index("Date")

monthly_returns = (
    monthly_data["Portfolio_Value"]
    .resample("ME")
    .last()
    .pct_change()
    .dropna()
    .reset_index()
)

monthly_returns.columns = [
    "Month",
    "Monthly_Return"
]

print("\n========== MONTHLY RETURNS ==========")

print(monthly_returns.tail(12).round(4).to_string(index=False))

monthly_returns.to_csv(
    "reports/monthly_returns.csv",
    index=False
)

# ==================================
# 3. YEAR-WISE RETURNS
# ==================================

yearly_returns = (
    monthly_data["Portfolio_Value"]
    .resample("YE")
    .last()
    .pct_change()
    .dropna()
    .reset_index()
)

yearly_returns.columns = [
    "Year_End",
    "Annual_Return"
]

print("\n========== YEARLY RETURNS ==========")

print(yearly_returns.round(4).to_string(index=False))

yearly_returns.to_csv(
    "reports/yearly_returns.csv",
    index=False
)

print("\nAll portfolio analysis files saved!")
