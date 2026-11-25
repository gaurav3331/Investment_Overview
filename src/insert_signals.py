
import pandas as pd
from src.database import get_connection


def insert_signals():

    # Load generated trading signals
    df = pd.read_csv(
        "data/processed/trading_signals.csv"
    )

    df["Date"] = pd.to_datetime(df["Date"])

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
                row.Date.date(),
                row.Signal
            ))

        query = """
            INSERT INTO signals
            (
                stock_id,
                signal_date,
                signal_type
            )
            VALUES (%s, %s, %s)
        """

        cursor.executemany(query, records)

        connection.commit()

        print("Trading signals inserted successfully!")
        print("Records processed:", len(records))

    except Exception as error:

        connection.rollback()

        print("Signal insertion failed:", error)

    finally:

        cursor.close()
        connection.close()


if __name__ == "__main__":
    insert_signals()
