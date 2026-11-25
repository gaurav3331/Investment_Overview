
import yfinance as yf
import pandas as pd

from config.settings import STOCKS, START_DATE, END_DATE


def download_stock_data():

    all_data = []

    for symbol in STOCKS:

        print(f"Downloading {symbol}...")

        try:
            df = yf.download(
                symbol,
                start=START_DATE,
                end=END_DATE,
                interval="1d",
                auto_adjust=True,
                progress=False
            )

            if df.empty:
                print(f"No data found for {symbol}")
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df.reset_index()

            df["Symbol"] = symbol

            df = df[
                ["Date", "Symbol", "Open", "High",
                 "Low", "Close", "Volume"]
            ]

            all_data.append(df)

            print(f"{symbol}: {len(df)} records downloaded")

        except Exception as e:
            print(f"Error downloading {symbol}: {e}")

    if not all_data:
        raise RuntimeError("No stock data was downloaded.")

    final_data = pd.concat(all_data, ignore_index=True)

    return final_data


if __name__ == "__main__":

    data = download_stock_data()

    data.to_csv("data/raw/stock_prices.csv", index=False)

    print("\nDownload completed!")

    print(data.head())

    print("\nTotal records:", len(data))
