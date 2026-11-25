
import pandas as pd
from src.database import get_connection


def insert_trades():

    # Load backtest trades
    df = pd.read_csv(
        "data/processed/backtest_trades.csv"
    )

    # Convert dates
    df["Entry_Date"] = pd.to_datetime(
        df["Entry_Date"], errors="coerce"
    )

    df["Exit_Date"] = pd.to_datetime(
        df["Exit_Date"], errors="coerce"
    )

    connection = get_connection()
    cursor = connection.cursor()

    try:

        # Get stock IDs
        cursor.execute(
            "SELECT stock_id, symbol FROM stocks"
        )

        stock_map = {
            symbol: stock_id
            for stock_id, symbol in cursor.fetchall()
        }

        records = []

        for row in df.itertuples(index=False):

            stock_id = stock_map.get(row.Symbol)

            if stock_id is None:
                continue

            records.append((
                stock_id,
                row.Entry_Date.date(),
                row.Exit_Date.date()
                if pd.notna(row.Exit_Date) else None,
                float(row.Entry_Price),
                float(row.Exit_Price)
                if pd.notna(row.Exit_Price) else None,
                int(row.Quantity),
                float(row.Gross_PnL)
                if pd.notna(row.Gross_PnL) else None,
                float(row.Net_PnL)
                if pd.notna(row.Net_PnL) else None,
                row.Trade_Status
            ))

        query = """
            INSERT INTO trades
            (
                stock_id,
                entry_date,
                exit_date,
                entry_price,
                exit_price,
                quantity,
                gross_pnl,
                net_pnl,
                trade_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        cursor.executemany(query, records)

        connection.commit()

        print("Trades inserted successfully!")
        print("Records processed:", len(records))

    except Exception as error:

        connection.rollback()

        print("Trade insertion failed:", error)

    finally:

        cursor.close()
        connection.close()


if __name__ == "__main__":
    insert_trades()
