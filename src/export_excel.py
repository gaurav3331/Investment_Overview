
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import LineChart, Reference, BarChart
from openpyxl.utils import get_column_letter
from pathlib import Path


def export_excel():

    output_file = "reports/portfolio_dashboard.xlsx"

    Path("reports").mkdir(exist_ok=True)

    # Load data
    portfolio = pd.read_csv(
        "data/processed/portfolio_daily.csv"
    )

    trades = pd.read_csv(
        "data/processed/backtest_trades.csv"
    )

    stock_analysis = pd.read_csv(
        "reports/stock_wise_analysis.csv"
    )

    monthly = pd.read_csv(
        "reports/monthly_returns.csv"
    )

    # Prepare portfolio dates
    portfolio["Date"] = pd.to_datetime(portfolio["Date"])
    portfolio = portfolio.sort_values("Date")

    portfolio["Peak"] = portfolio["Portfolio_Value"].cummax()

    portfolio["Drawdown"] = (
        portfolio["Portfolio_Value"] / portfolio["Peak"] - 1
    ) * 100

    # Calculate performance metrics
    initial_capital = 1_000_000

    final_value = portfolio["Portfolio_Value"].iloc[-1]

    total_return = (
        final_value / initial_capital - 1
    ) * 100

    years = (
        portfolio["Date"].iloc[-1] -
        portfolio["Date"].iloc[0]
    ).days / 365.25

    cagr = (
        (final_value / initial_capital) ** (1 / years) - 1
    ) * 100 if years > 0 and final_value > 0 else None

    max_drawdown = portfolio["Drawdown"].min()

    closed_trades = trades[
        trades["Trade_Status"].astype(str).str.upper() == "CLOSED"
    ]

    win_rate = (
        (closed_trades["Net_PnL"] > 0).mean() * 100
        if not closed_trades.empty else 0
    )

    # Create workbook
    wb = Workbook()

    summary = wb.active
    summary.title = "Dashboard"

    # Dashboard title
    summary["A1"] = "NSE STOCK PORTFOLIO ANALYTICS"
    summary["A1"].font = Font(
        size=18, bold=True, color="FFFFFF"
    )
    summary["A1"].fill = PatternFill(
        "solid", fgColor="17365D"
    )
    summary.merge_cells("A1:D1")

    # KPI section
    summary.append([])
    summary.append(["Performance Metric", "Value"])

    kpis = [
        ["Initial Capital", initial_capital],
        ["Final Portfolio Value", final_value],
        ["Total Return (%)", total_return],
        ["CAGR (%)", cagr],
        ["Maximum Drawdown (%)", max_drawdown],
        ["Win Rate (%)", win_rate],
        ["Closed Trades", len(closed_trades)]
    ]

    for row in kpis:
        summary.append(row)

    # Format summary
    for cell in summary[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            "solid", fgColor="4472C4"
        )

    for row in summary.iter_rows(min_row=4, max_row=10):
        row[0].font = Font(bold=True)

    for row in range(4, 11):
        summary.cell(row, 2).number_format = '#,##0.00'

    # Create portfolio sheet
    ws = wb.create_sheet("Portfolio History")

    portfolio_export = portfolio[
        ["Date", "Cash_Balance", "Invested_Value",
         "Portfolio_Value", "Daily_Return", "Cumulative_Return",
         "Drawdown"]
    ]

    for row in [list(portfolio_export.columns)] + portfolio_export.values.tolist():
        ws.append(row)

    # Equity curve
    chart = LineChart()
    chart.title = "Portfolio Equity Curve"
    chart.y_axis.title = "Portfolio Value (INR)"
    chart.x_axis.title = "Date"

    data = Reference(
        ws,
        min_col=4,
        min_row=1,
        max_row=ws.max_row
    )

    dates = Reference(
        ws,
        min_col=1,
        min_row=2,
        max_row=ws.max_row
    )

    chart.add_data(data, titles_from_data=True)
    chart.set_categories(dates)
    chart.height = 9
    chart.width = 18

    summary.add_chart(chart, "D3")

    # Drawdown sheet
    dd_sheet = wb.create_sheet("Drawdown")

    dd_sheet.append(["Date", "Drawdown (%)"])

    for date, drawdown in zip(
        portfolio["Date"], portfolio["Drawdown"]
    ):
        dd_sheet.append([date.to_pydatetime(), drawdown])

    dd_chart = LineChart()
    dd_chart.title = "Portfolio Drawdown"
    dd_chart.y_axis.title = "Drawdown (%)"
    dd_chart.x_axis.title = "Date"

    dd_data = Reference(
        dd_sheet,
        min_col=2,
        min_row=1,
        max_row=dd_sheet.max_row
    )

    dd_dates = Reference(
        dd_sheet,
        min_col=1,
        min_row=2,
        max_row=dd_sheet.max_row
    )

    dd_chart.add_data(dd_data, titles_from_data=True)
    dd_chart.set_categories(dd_dates)

    dd_sheet.add_chart(dd_chart, "D2")

    # Stock-wise analysis
    stock_sheet = wb.create_sheet("Stock Analysis")

    for row in [list(stock_analysis.columns)] + stock_analysis.values.tolist():
        stock_sheet.append(row)

    # Monthly returns
    monthly_sheet = wb.create_sheet("Monthly Returns")

    for row in [list(monthly.columns)] + monthly.values.tolist():
        monthly_sheet.append(row)

    # Trade details
    trade_sheet = wb.create_sheet("Trade History")

    for row in [list(trades.columns)] + trades.values.tolist():
        trade_sheet.append(row)

    # Format all worksheets
    for sheet in wb.worksheets:

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

        for cell in sheet[1]:
            cell.font = Font(
                bold=True,
                color="FFFFFF"
            )
            cell.fill = PatternFill(
                "solid",
                fgColor="17365D"
            )

        for column in sheet.columns:
            max_length = 0
            column_letter = get_column_letter(
                column[0].column
            )

            for cell in column:
                if cell.value is not None:
                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )

            sheet.column_dimensions[column_letter].width = min(
                max_length + 3, 30
            )

    wb.save(output_file)

    print("Excel dashboard generated successfully!")
    print("File location:", output_file)


if __name__ == "__main__":
    export_excel()
