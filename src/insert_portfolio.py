
import pandas as pd
from src.database import get_connection


def insert_portfolio():

    # Load daily portfolio results
    df = pd.read_csv(
        "data/processed/portfolio_daily.csv"
    )

    df["Date"] = pd.to_datetime(df["Date"])

    connection = get_connection()
    cursor = connection.cursor()

    try:

        records = []

        for row in df.itertuples(index=False):

            daily_return = (
                float(row.Daily_Return)
                if pd.notna(row.Daily_Return)
                else None
            )

            cumulative_return = (
                float(row.Cumulative_Return)
                if pd.notna(row.Cumulative_Return)
                else None
            )

            records.append((
                row.Date.date(),
                float(row.Cash_Balance),
                float(row.Invested_Value),
                float(row.Portfolio_Value),
                daily_return,
                cumulative_return
            ))

        query = """
            INSERT INTO portfolio_daily
            (
                portfolio_date,
                cash_balance,
                invested_value,
                portfolio_value,
                daily_return,
                cumulative_return
            )
            VALUES (%s, %s, %s, %s, %s, %s)

            ON DUPLICATE KEY UPDATE
                cash_balance = VALUES(cash_balance),
                invested_value = VALUES(invested_value),
                portfolio_value = VALUES(portfolio_value),
                daily_return = VALUES(daily_return),
                cumulative_return = VALUES(cumulative_return)
        """

        cursor.executemany(query, records)

        connection.commit()

        print("Portfolio data inserted successfully!")
        print("Records processed:", len(records))

    except Exception as error:

        connection.rollback()

        print("Portfolio insertion failed:", error)

    finally:

        cursor.close()
        connection.close()


if __name__ == "__main__":
    insert_portfolio()
