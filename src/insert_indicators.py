
import pandas as pd
from src.database import get_connection


def insert_indicators():

    # Load calculated indicators
    df = pd.read_csv(
        "data/processed/stock_indicators.csv"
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
                None if pd.isna(row.MA_20) else float(row.MA_20),
                None if pd.isna(row.MA_50) else float(row.MA_50),
                None if pd.isna(row.RSI_14) else float(row.RSI_14),
                None if pd.isna(row.ATR_14) else float(row.ATR_14)
            ))

        query = """
            INSERT INTO indicators
            (
                stock_id,
                trade_date,
                ma_20,
                ma_50,
                rsi_14,
                atr_14
            )
            VALUES (%s, %s, %s, %s, %s, %s)

            ON DUPLICATE KEY UPDATE
                ma_20 = VALUES(ma_20),
                ma_50 = VALUES(ma_50),
                rsi_14 = VALUES(rsi_14),
                atr_14 = VALUES(atr_14)
        """

        cursor.executemany(query, records)

        connection.commit()

        print("Indicators inserted successfully!")
        print("Records processed:", len(records))

    except Exception as error:

        connection.rollback()

        print("Insertion failed:", error)

    finally:

        cursor.close()
        connection.close()


if __name__ == "__main__":
    insert_indicators()
