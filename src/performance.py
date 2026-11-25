
import pandas as pd
import numpy as np

INITIAL_CAPITAL = 1000000
RISK_FREE_RATE = 0.06

# Load backtest results
portfolio = pd.read_csv(
    "data/processed/portfolio_daily.csv"
)

trades = pd.read_csv(
    "data/processed/backtest_trades.csv"
)

portfolio["Date"] = pd.to_datetime(portfolio["Date"])

# Portfolio returns
final_value = portfolio["Portfolio_Value"].iloc[-1]

total_return = (
    final_value / INITIAL_CAPITAL
) - 1

# CAGR
start_date = portfolio["Date"].iloc[0]
end_date = portfolio["Date"].iloc[-1]

years = (
    end_date - start_date
).days / 365.25

cagr = (
    (final_value / INITIAL_CAPITAL) ** (1 / years)
) - 1

# Maximum drawdown
portfolio["Peak"] = (
    portfolio["Portfolio_Value"].cummax()
)

portfolio["Drawdown"] = (
    portfolio["Portfolio_Value"] /
    portfolio["Peak"] - 1
)

max_drawdown = portfolio["Drawdown"].min()

# Sharpe ratio
daily_returns = portfolio["Daily_Return"].dropna()

daily_rf = (1 + RISK_FREE_RATE) ** (1 / 252) - 1

excess_returns = daily_returns - daily_rf

sharpe_ratio = (
    excess_returns.mean() /
    daily_returns.std()
) * np.sqrt(252)

# Closed trades only
closed_trades = trades[
    trades["Trade_Status"] == "CLOSED"
].copy()

closed_trades["Net_PnL"] = pd.to_numeric(
    closed_trades["Net_PnL"],
    errors="coerce"
)

closed_trades = closed_trades.dropna(
    subset=["Net_PnL"]
)

# Win rate
if len(closed_trades) > 0:

    winning_trades = closed_trades[
        closed_trades["Net_PnL"] > 0
    ]

    losing_trades = closed_trades[
        closed_trades["Net_PnL"] < 0
    ]

    win_rate = (
        len(winning_trades) /
        len(closed_trades)
    )

    gross_profit = winning_trades["Net_PnL"].sum()

    gross_loss = abs(
        losing_trades["Net_PnL"].sum()
    )

    profit_factor = (
        gross_profit / gross_loss
        if gross_loss > 0 else np.nan
    )

    average_trade = closed_trades["Net_PnL"].mean()

else:
    win_rate = np.nan
    profit_factor = np.nan
    average_trade = np.nan

# Display results
print("\n========== PERFORMANCE REPORT ==========")

print(f"Initial Capital: ₹{INITIAL_CAPITAL:,.2f}")

print(f"Final Portfolio Value: ₹{final_value:,.2f}")

print(f"Total Return: {total_return:.2%}")

print(f"CAGR: {cagr:.2%}")

print(f"Maximum Drawdown: {max_drawdown:.2%}")

print(f"Sharpe Ratio: {sharpe_ratio:.2f}")

print(f"Total Closed Trades: {len(closed_trades)}")

print(f"Win Rate: {win_rate:.2%}")

print(f"Profit Factor: {profit_factor:.2f}")

print(f"Average Trade P&L: ₹{average_trade:,.2f}")

# Save performance report
report = pd.DataFrame({
    "Metric": [
        "Initial Capital",
        "Final Portfolio Value",
        "Total Return",
        "CAGR",
        "Maximum Drawdown",
        "Sharpe Ratio",
        "Closed Trades",
        "Win Rate",
        "Profit Factor",
        "Average Trade P&L"
    ],
    "Value": [
        INITIAL_CAPITAL,
        final_value,
        total_return,
        cagr,
        max_drawdown,
        sharpe_ratio,
        len(closed_trades),
        win_rate,
        profit_factor,
        average_trade
    ]
})

report.to_csv(
    "reports/performance_report.csv",
    index=False
)

print("\nPerformance report saved successfully!")
