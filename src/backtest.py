
import pandas as pd
import numpy as np
import math

INITIAL_CAPITAL = 1000000
MAX_POSITIONS = 5

BROKERAGE_RATE = 0.0003
SLIPPAGE_RATE = 0.0005

# Load data
prices = pd.read_csv(
    "data/processed/cleaned_stock_prices.csv"
)

signals = pd.read_csv(
    "data/processed/trading_signals.csv"
)

prices["Date"] = pd.to_datetime(prices["Date"])
signals["Date"] = pd.to_datetime(signals["Date"])

prices = prices.sort_values(["Date", "Symbol"])

# Find the next trading date for each stock
prices["Next_Date"] = (
    prices.groupby("Symbol")["Date"].shift(-1)
)

signals = signals.merge(
    prices[["Date", "Symbol", "Next_Date"]],
    on=["Date", "Symbol"],
    how="left"
)

signals = signals.dropna(subset=["Next_Date"])

# Create buy/sell events for the next trading day
events = {}

for _, row in signals.iterrows():

    event_date = row["Next_Date"]
    symbol = row["Symbol"]
    signal = row["Signal"]

    events.setdefault(event_date, []).append(
        (symbol, signal)
    )

# Organize daily prices
price_lookup = {
    (row.Date, row.Symbol): row
    for row in prices.itertuples(index=False)
}

all_dates = sorted(prices["Date"].unique())

cash = INITIAL_CAPITAL
positions = {}
trades = []
portfolio_history = []

previous_close = {}

# Backtesting loop
for date in all_dates:

    # Process SELL signals first
    for symbol, signal in events.get(date, []):

        if signal == "SELL" and symbol in positions:

            position = positions.pop(symbol)
            price_row = price_lookup.get((date, symbol))

            if price_row is None:
                positions[symbol] = position
                continue

            exit_open = float(price_row.Open)

            exit_price = exit_open * (1 - SLIPPAGE_RATE)

            exit_value = position["quantity"] * exit_price

            exit_fee = exit_value * BROKERAGE_RATE

            proceeds = exit_value - exit_fee

            cash += proceeds

            gross_pnl = (
                exit_open - position["entry_open"]
            ) * position["quantity"]

            net_pnl = proceeds - position["entry_cost"]

            trades.append({
                "Symbol": symbol,
                "Entry_Date": position["entry_date"],
                "Exit_Date": date,
                "Entry_Price": position["entry_open"],
                "Exit_Price": exit_open,
                "Quantity": position["quantity"],
                "Gross_PnL": gross_pnl,
                "Net_PnL": net_pnl,
                "Trade_Status": "CLOSED"
            })

    # Calculate equity using previous closing prices.
    # This avoids using today's closing prices to size today's trades.
    equity = cash + sum(
        position["quantity"] * previous_close.get(
            symbol, position["entry_open"]
        )
        for symbol, position in positions.items()
    )

    # Process BUY signals
    for symbol, signal in events.get(date, []):

        if signal != "BUY":
            continue

        if symbol in positions:
            continue

        if len(positions) >= MAX_POSITIONS:
            continue

        price_row = price_lookup.get((date, symbol))

        if price_row is None:
            continue

        entry_open = float(price_row.Open)

        entry_price = entry_open * (1 + SLIPPAGE_RATE)

        budget = min(
            cash,
            equity / MAX_POSITIONS
        )

        quantity = math.floor(
            budget / (entry_price * (1 + BROKERAGE_RATE))
        )

        if quantity <= 0:
            continue

        entry_value = quantity * entry_price
        entry_fee = entry_value * BROKERAGE_RATE

        entry_cost = entry_value + entry_fee

        if entry_cost > cash:
            continue

        cash -= entry_cost

        positions[symbol] = {
            "entry_date": date,
            "entry_open": entry_open,
            "entry_price": entry_price,
            "quantity": quantity,
            "entry_cost": entry_cost
        }

    # Calculate portfolio value at today's close
    invested_value = 0

    for symbol, position in positions.items():

        price_row = price_lookup.get((date, symbol))

        if price_row is not None:
            close_price = float(price_row.Close)
            previous_close[symbol] = close_price
        else:
            close_price = previous_close.get(
                symbol, position["entry_open"]
            )

        invested_value += (
            position["quantity"] * close_price
        )

    portfolio_value = cash + invested_value

    portfolio_history.append({
        "Date": date,
        "Cash_Balance": cash,
        "Invested_Value": invested_value,
        "Portfolio_Value": portfolio_value,
        "Open_Positions": len(positions)
    })

# Add positions still open at the end of the backtest
for symbol, position in positions.items():

    trades.append({
        "Symbol": symbol,
        "Entry_Date": position["entry_date"],
        "Exit_Date": None,
        "Entry_Price": position["entry_open"],
        "Exit_Price": None,
        "Quantity": position["quantity"],
        "Gross_PnL": None,
        "Net_PnL": None,
        "Trade_Status": "OPEN"
    })

# Save output files
portfolio_df = pd.DataFrame(portfolio_history)
trades_df = pd.DataFrame(trades)

portfolio_df["Daily_Return"] = (
    portfolio_df["Portfolio_Value"].pct_change()
)

portfolio_df["Cumulative_Return"] = (
    portfolio_df["Portfolio_Value"] / INITIAL_CAPITAL - 1
)

portfolio_df.to_csv(
    "data/processed/portfolio_daily.csv",
    index=False
)

trades_df.to_csv(
    "data/processed/backtest_trades.csv",
    index=False
)

print("\nBACKTEST COMPLETED")

print("\nInitial Capital:", INITIAL_CAPITAL)

print(
    "Final Portfolio Value:",
    round(portfolio_df["Portfolio_Value"].iloc[-1], 2)
)

print("Total Trades:", len(trades_df))

print(
    "Closed Trades:",
    len(trades_df[trades_df["Trade_Status"] == "CLOSED"])
)

print(
    "Open Trades:",
    len(trades_df[trades_df["Trade_Status"] == "OPEN"])
)

print("\nOutput files saved successfully.")
