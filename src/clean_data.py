
import pandas as pd

# Load downloaded data
df = pd.read_csv("data/raw/stock_prices.csv")

print("Original data shape:", df.shape)

# 1. Convert Date into datetime format
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

# 2. Convert price and volume columns into numeric
numeric_columns = ["Open", "High", "Low", "Close", "Volume"]

for col in numeric_columns:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# 3. Remove missing dates and symbols
df = df.dropna(subset=["Date", "Symbol"])

# 4. Remove duplicate stock-date records
df = df.drop_duplicates(subset=["Date", "Symbol"])

# 5. Remove invalid price records
df = df[
    (df["Open"] > 0) &
    (df["High"] > 0) &
    (df["Low"] > 0) &
    (df["Close"] > 0) &
    (df["High"] >= df["Low"])
]

# 6. Remove rows with missing price or volume
df = df.dropna(subset=numeric_columns)

# 7. Sort data
df = df.sort_values(["Symbol", "Date"])

# 8. Save cleaned data
df.to_csv("data/processed/cleaned_stock_prices.csv", index=False)

# Validation report
print("\nCleaned data shape:", df.shape)

print("\nMissing values:")
print(df.isnull().sum())

print("\nDuplicate records:", 
      df.duplicated(subset=["Date", "Symbol"]).sum())

print("\nStocks available:")
print(df["Symbol"].nunique())
print(df["Symbol"].unique())

print("\nDate range:")
print(df["Date"].min(), "to", df["Date"].max())

print("\nCleaning completed!")
