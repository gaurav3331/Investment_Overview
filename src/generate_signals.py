
import pandas as pd

# Load indicator data
df = pd.read_csv("data/processed/stock_indicators.csv")

df["Date"] = pd.to_datetime(df["Date"])

# Sort stock-wise
df = df.sort_values(["Symbol", "Date"])

# Previous day's moving averages
df["Previous_MA_20"] = df.groupby("Symbol")["MA_20"].shift(1)
df["Previous_MA_50"] = df.groupby("Symbol")["MA_50"].shift(1)

# BUY condition: MA 20 crosses above MA 50
buy_condition = (
    (df["MA_20"] > df["MA_50"]) &
    (df["Previous_MA_20"] <= df["Previous_MA_50"])
)

# SELL condition: MA 20 crosses below MA 50
sell_condition = (
    (df["MA_20"] < df["MA_50"]) &
    (df["Previous_MA_20"] >= df["Previous_MA_50"])
)

# Generate signals
df["Signal"] = ""

df.loc[buy_condition, "Signal"] = "BUY"
df.loc[sell_condition, "Signal"] = "SELL"

# Keep only signal records
signals = df[df["Signal"] != ""][
    ["Date", "Symbol", "Close", "MA_20", "MA_50", "Signal"]
].copy()

# Save signals
signals.to_csv(
    "data/processed/trading_signals.csv",
    index=False
)

print("Signal generation completed!")

print("\nSignal summary:")
print(signals["Signal"].value_counts())

print("\nSignals by stock:")
print(pd.crosstab(signals["Symbol"], signals["Signal"]))

print("\nLatest signals:")
print(signals.tail(10))

print("\nTotal signals:", len(signals))
