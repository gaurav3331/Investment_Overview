
import pandas as pd
import numpy as np

# Load cleaned stock data
df = pd.read_csv("data/processed/cleaned_stock_prices.csv")

df["Date"] = pd.to_datetime(df["Date"])

# Sort data
df = df.sort_values(["Symbol", "Date"])

# Calculate indicators separately for each stock
def calculate_indicators(group):

    group = group.copy()

    # Moving averages
    group["MA_20"] = group["Close"].rolling(window=20).mean()
    group["MA_50"] = group["Close"].rolling(window=50).mean()

    # Daily price change
    delta = group["Close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14, min_periods=14, adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14, min_periods=14, adjust=False
    ).mean()

    rs = avg_gain / avg_loss

    group["RSI_14"] = 100 - (100 / (1 + rs))

    # ATR calculation
    previous_close = group["Close"].shift(1)

    tr = pd.concat([
        group["High"] - group["Low"],
        (group["High"] - previous_close).abs(),
        (group["Low"] - previous_close).abs()
    ], axis=1).max(axis=1)

    group["ATR_14"] = tr.ewm(
        alpha=1/14, min_periods=14, adjust=False
    ).mean()

    return group


# Apply calculations stock by stock
df = df.groupby("Symbol", group_keys=False).apply(
    calculate_indicators
)

# Save results
df.to_csv(
    "data/processed/stock_indicators.csv",
    index=False
)

print("Technical indicators calculated!")

print("\nLatest indicator values:")
print(
    df.groupby("Symbol").tail(1)[
        ["Symbol", "Date", "Close", "MA_20",
         "MA_50", "RSI_14", "ATR_14"]
    ]
)

print("\nTotal records:", len(df))
