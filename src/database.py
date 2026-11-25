

import os
import pandas as pd
import mysql.connector

from dotenv import load_dotenv

# Load database credentials from .env
load_dotenv()


# ==========================================
# 1. MYSQL DATABASE CONNECTION
# ==========================================

def get_connection():

    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

    return connection


# ==========================================
# 2. TEST DATABASE CONNECTION
# ==========================================

def test_connection():

    try:
        connection = get_connection()

        if connection.is_connected():
            print("MySQL connection successful!")

        connection.close()

    except mysql.connector.Error as error:
        print("MySQL connection failed:", error)


# ==========================================
# 3. INSERT HISTORICAL STOCK PRICES
# ==========================================

def insert_prices():

    # Read cleaned stock data
    df = pd.read_csv(
        "data/processed/cleaned_stock_prices.csv"
    )

    df["Date"] = pd.to_datetime(df["Date"])

    connection = get_connection()
    cursor = connection.cursor()

    try:

        # Get stock IDs from database
        cursor.execute(
            "SELECT stock_id, symbol FROM stocks"
        )

        stock_map = {
            symbol: stock_id
            for stock_id, symbol in cursor.fetchall()
        }

        records = []

        # Prepare records for insertion
        for row in df.itertuples(index=False):

            stock_id = stock_map.get(row.Symbol)

            if stock_id is None:
                continue

            records.append((
                stock_id,
                row.Date.date(),
                float(row.Open),
                float(row.High),
                float(row.Low),
                float(row.Close),
                int(row.Volume)
            ))

        # SQL insertion query
        query = """
            INSERT INTO daily_prices
            (
                stock_id,
                trade_date,
                open_price,
                high_price,
                low_price,
                close_price,
                volume
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)

            ON DUPLICATE KEY UPDATE
                open_price = VALUES(open_price),
                high_price = VALUES(high_price),
                low_price = VALUES(low_price),
                close_price = VALUES(close_price),
                volume = VALUES(volume)
        """

        # Insert records
        cursor.executemany(query, records)

        connection.commit()

        print("\nStock prices inserted successfully!")
        print("Records processed:", len(records))

    except Exception as error:

        connection.rollback()

        print("\nDatabase insertion failed:", error)

    finally:

        cursor.close()
        connection.close()


# ==========================================
# 4. MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    print("Testing MySQL connection...")

    test_connection()

    print("\nInserting historical stock prices...")

    insert_prices()
