"""
export_excel.py
===============
Regenerates reports/portfolio_dashboard.xlsx so that it ALWAYS looks like the
dashboard you designed in Excel.

How it works
------------
openpyxl cannot draw Excel shapes / text boxes / designed charts, so a workbook
built purely in Python can never match a hand-designed dashboard.  Instead:

    templates/portfolio_dashboard_template.xlsx   <- your designed dashboard
                                                     (commit this to GitHub)
    reports/portfolio_dashboard.xlsx              <- OUTPUT, rebuilt every run

The script opens the template as a zip file and only refreshes the DATA:
data sheets, the Metrics values, the KPI card text, the chart ranges and the
sector labels. Layout, colours, shapes, charts and the Calc sheet come from
the template, so the dashboard is identical on every machine and every run.

Only pandas is required (openpyxl is no longer needed by this script).
"""

import re
import zipfile
import posixpath
from pathlib import Path
from xml.sax.saxutils import escape, unescape

import pandas as pd

# --------------------------------------------------------------------------
# Paths  (relative to the project root, so it works from any folder)
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_FILE = ROOT / "templates" / "portfolio_dashboard_template.xlsx"
OUTPUT_FILE = ROOT / "reports" / "portfolio_dashboard.xlsx"

PORTFOLIO_CSV = ROOT / "data" / "processed" / "portfolio_daily.csv"
TRADES_CSV = ROOT / "data" / "processed" / "backtest_trades.csv"
STOCK_CSV = ROOT / "reports" / "stock_wise_analysis.csv"
MONTHLY_CSV = ROOT / "reports" / "monthly_returns.csv"

INITIAL_CAPITAL = 1_000_000

# --------------------------------------------------------------------------
# Template settings (must match the template workbook)
# --------------------------------------------------------------------------
# The Calc sheet in the template has one row per stock (rows 4-12 = 9 stocks),
# followed by a "Total" row (row 13) and the Trade Outcome table (N12:O15).
# The number of stock rows is READ from the template (see template_stock_rows),
# so nothing has to be edited here if you redesign the template.
CALC_FIRST_ROW = 4

# Sector labels used by the "Capital Deployed by Sector" chart (Calc!N4:N9).
# Must match the sector names typed in the template's Calc sheet.
CHART_SECTORS = [
    "Energy",
    "Financial Services",
    "IT",
    "Pharma",
    "FMCG",
    "Infrastructure",
]

# Sector of every stock.  Looked up BY SYMBOL, so it stays correct even if the
# order of stock_wise_analysis.csv changes between runs.
SECTORS = {
    "RELIANCE.NS": "Energy",
    "HDFCBANK.NS": "Financial Services",
    "ICICIBANK.NS": "Financial Services",
    "SBIN.NS": "Financial Services",
    "INFY.NS": "IT",
    "TCS.NS": "IT",
    "SUNPHARMA.NS": "Pharma",
    "ITC.NS": "FMCG",
    "LT.NS": "Infrastructure",
    "TMPV.NS": "Automobile",
}

# Sheet names inside the template
S_METRICS = "Metrics"
S_HISTORY = "Portfolio History"
S_DRAWDOWN = "Drawdown"
S_STOCKS = "Stock Analysis"
S_MONTHLY = "Monthly Returns"
S_TRADES = "Trade History"
S_CALC = "Calc"
S_DASHBOARD = "Sheet1"          # the sheet that holds the designed dashboard

# KPI cards on the dashboard: shape name in the template -> what it shows
KPI_SHAPES = {
    "TextBox 16": "final_value",     # Current Value
    "TextBox 23": "initial",         # Initial Capital
    "TextBox 34": "gain",            # Total Returns (rupees)
    "TextBox 33": "total_return",    # Growth (%)
    "TextBox 24": "cagr",            # CAGR
    "TextBox 35": "closed_trades",   # Close Trade
}


# ==========================================================================
# 1. Load data and calculate KPIs
# ==========================================================================
def load_data():
    portfolio = pd.read_csv(PORTFOLIO_CSV)
    trades = pd.read_csv(TRADES_CSV)
    stocks = pd.read_csv(STOCK_CSV)
    monthly = pd.read_csv(MONTHLY_CSV)

    portfolio["Date"] = pd.to_datetime(portfolio["Date"])
    portfolio = portfolio.sort_values("Date").reset_index(drop=True)
    portfolio["Peak"] = portfolio["Portfolio_Value"].cummax()
    portfolio["Drawdown"] = (portfolio["Portfolio_Value"] / portfolio["Peak"] - 1) * 100

    final_value = float(portfolio["Portfolio_Value"].iloc[-1])
    total_return = (final_value / INITIAL_CAPITAL - 1) * 100
    years = (portfolio["Date"].iloc[-1] - portfolio["Date"].iloc[0]).days / 365.25
    cagr = ((final_value / INITIAL_CAPITAL) ** (1 / years) - 1) * 100 \
        if years > 0 and final_value > 0 else None
    max_drawdown = float(portfolio["Drawdown"].min())

    closed = trades[trades["Trade_Status"].astype(str).str.upper() == "CLOSED"]
    win_rate = float((closed["Net_PnL"] > 0).mean() * 100) if not closed.empty else 0.0

    kpis = {
        "initial": INITIAL_CAPITAL,
        "final_value": final_value,
        "gain": final_value - INITIAL_CAPITAL,
        "total_return": total_return,
        "cagr": cagr,
        "max_drawdown": max_drawdown,
        "win_rate": win_rate,
        "closed_trades": len(closed),
    }
    return portfolio, trades, stocks, monthly, kpis


def check_data(stocks, template_rows):
    if len(stocks) != template_rows:
        raise ValueError(
            f"stock_wise_analysis.csv has {len(stocks)} stocks but the template's Calc "
            f"sheet has {template_rows} stock rows (Calc!A4:A{3 + template_rows}).\n"
            "Add/remove the matching rows in the template (and the Stock Analysis sheet) "
            "so they agree, then run again."
        )
    for sym in stocks["Symbol"]:
        if sym not in SECTORS:
            raise ValueError(f"No sector defined for {sym}. Add it to SECTORS in export_excel.py.")
        if SECTORS[sym] not in CHART_SECTORS:
            raise ValueError(
                f"Sector '{SECTORS[sym]}' is not in the template's sector chart "
                f"(Calc!N4:N{3 + len(CHART_SECTORS)}). Add it to the template and to CHART_SECTORS."
            )


def template_stock_rows(calc_xml):
    """Count the stock rows in the template's Calc sheet (A4, A5, ... = 'Stock Analysis'!A2...)."""
    n, row = 0, CALC_FIRST_ROW
    while re.search(rf"<c r=\"A{row}\"[^>]*><f>'?Stock Analysis'?!A\d+</f>", calc_xml):
        n += 1
        row += 1
    return n


# ==========================================================================
# 2. Small XML helpers
# ==========================================================================
def excel_serial(ts):
    return (pd.Timestamp(ts) - pd.Timestamp("1899-12-30")).days


def _is_blank(v):
    return v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NaT


def c_num(ref, v, s=None):
    """Numeric cell (skipped entirely if the value is NaN/None)."""
    if _is_blank(v):
        return ""
    sa = f' s="{s}"' if s else ""
    return f'<c r="{ref}"{sa}><v>{repr(float(v)) if not float(v).is_integer() else int(v)}</v></c>'


def c_str(ref, v, s=None):
    """Text cell stored inline (skipped if blank)."""
    if _is_blank(v) or str(v) == "":
        return ""
    sa = f' s="{s}"' if s else ""
    return f'<c r="{ref}"{sa} t="inlineStr"><is><t>{escape(str(v))}</t></is></c>'


def c_formula(ref, formula, cached, s=None, text=False):
    sa = f' s="{s}"' if s else ""
    ta = ' t="str"' if text else ""
    return f'<c r="{ref}"{sa}{ta}><f>{escape(formula)}</f><v>{escape(str(cached))}</v></c>'


def template_styles(sheet_xml, row=2):
    """Read the style ids the template uses in `row`, per column letter."""
    m = re.search(rf'<row r="{row}"[^>]*>(.*?)</row>', sheet_xml, re.S)
    styles = {}
    if m:
        for cm in re.finditer(rf'<c r="([A-Z]+){row}"([^>]*?)/?>', m.group(1)):
            sm = re.search(r'\bs="(\d+)"', cm.group(2))
            if sm:
                styles[cm.group(1)] = sm.group(1)
    return styles


def replace_data_rows(sheet_xml, rows):
    """Keep the template's header row (row 1); replace every other row."""
    header = re.search(r'<row r="1"[^>]*>.*?</row>', sheet_xml, re.S).group(0)
    body = "".join(f'<row r="{i}">{"".join(cells)}</row>' for i, cells in rows)
    return re.sub(r"<sheetData>.*</sheetData>",
                  lambda m: f"<sheetData>{header}{body}</sheetData>", sheet_xml, flags=re.S)


def set_last_row(xml, last_row):
    """Resize dimension / autoFilter / table refs like A1:H2472 to the new last row."""
    xml = re.sub(r'(<dimension ref="[A-Z]+1:[A-Z]+)\d+', rf"\g<1>{last_row}", xml)
    xml = re.sub(r'(<autoFilter ref="[A-Z]+1:[A-Z]+)\d+', rf"\g<1>{last_row}", xml)
    return xml


def set_table_last_row(xml, last_row):
    return re.sub(r'(\bref="[A-Z]+1:[A-Z]+)\d+"', rf'\g<1>{last_row}"', xml)


def retarget_ranges(text, sheet_names, last_row):
    """Point ranges such as 'Portfolio History'!$D$2:$D$2472 at the new last row."""
    names = "|".join(re.escape(n) if " " not in n else f"'{re.escape(n)}'" for n in sheet_names)
    return re.sub(rf"((?:{names})!\$[A-Z]+\$\d+:\$[A-Z]+\$)\d+", rf"\g<1>{last_row}", text)


def replace_cell(xml, ref, new_cell_xml):
    pattern = re.compile(rf'<c r="{ref}"(?:[^>]*?/>|[^>]*?>.*?</c>)', re.S)
    if not pattern.search(xml):
        raise KeyError(f"Cell {ref} not found in template sheet")
    return pattern.sub(lambda m: new_cell_xml, xml, count=1)


def cell_style(xml, ref):
    m = re.search(rf'<c r="{ref}"([^>]*?)/?>', xml)
    sm = re.search(r'\bs="(\d+)"', m.group(1)) if m else None
    return sm.group(1) if sm else None


def strip_formula_values(xml):
    """Remove cached results of formulas so no stale number is ever shown."""
    return re.sub(r"(</f>|<f\b[^>]*/>)<v>[^<]*</v>", r"\1", xml)


def inr_short(x):
    """Same display style as the dashboard: ₹ 24.18 L / ₹ 1.20 Cr."""
    sign = "-" if x < 0 else ""
    a = abs(x)
    if a >= 1e7:
        body = f"{a / 1e7:.2f} Cr"
    elif a >= 1e5:
        body = f"{a / 1e5:.2f} L"
    else:
        body = f"{a:,.0f}"
    return f"{sign}\u20b9 {body}"


def set_shape_text(drawing_xml, shape_name, text):
    """Replace the first text run of the shape called `shape_name`."""
    found = False

    def fix(m):
        nonlocal found
        block = m.group(0)
        if f'name="{shape_name}"' not in block:
            return block
        found = True
        return re.sub(r"<a:t>[^<]*</a:t>", lambda _: f"<a:t>{escape(text)}</a:t>", block, count=1)

    new = re.sub(r"<xdr:twoCellAnchor\b.*?</xdr:twoCellAnchor>", fix, drawing_xml, flags=re.S)
    if not found:
        raise KeyError(f"Shape '{shape_name}' not found in the dashboard template")
    return new


# ==========================================================================
# 3. Find sheets / tables / drawings inside the template zip
# ==========================================================================
def _rels_of(zf, part):
    rels_path = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if rels_path not in zf.namelist():
        return []
    xml = zf.read(rels_path).decode("utf-8")
    out = []
    for m in re.finditer(r"<Relationship\b[^>]*>", xml):
        tag = m.group(0)
        typ = re.search(r'\bType="([^"]+)"', tag).group(1)
        tgt = re.search(r'\bTarget="([^"]+)"', tag).group(1)
        full = tgt.lstrip("/") if tgt.startswith("/") else posixpath.normpath(
            posixpath.join(posixpath.dirname(part), tgt))
        out.append((typ.rsplit("/", 1)[-1], full))
    return out


def sheet_paths(zf):
    wb = zf.read("xl/workbook.xml").decode("utf-8")
    rid_to_part = {}
    rels_xml = zf.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    for m in re.finditer(r"<Relationship\b[^>]*>", rels_xml):
        tag = m.group(0)
        rid = re.search(r'\bId="([^"]+)"', tag).group(1)
        tgt = re.search(r'\bTarget="([^"]+)"', tag).group(1)
        rid_to_part[rid] = tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt
    paths = {}
    for m in re.finditer(r"<sheet\b[^>]*>", wb):
        tag = m.group(0)
        name = unescape(re.search(r'\bname="([^"]+)"', tag).group(1))
        rid = re.search(r'\br:id="([^"]+)"', tag).group(1)
        paths[name] = rid_to_part[rid]
    return paths


# ==========================================================================
# 4. Build the output workbook
# ==========================================================================
def build_workbook(portfolio, trades, stocks, monthly, kpis):
    if not TEMPLATE_FILE.exists():
        raise FileNotFoundError(
            f"Dashboard template not found: {TEMPLATE_FILE}\n"
            "Copy your designed dashboard there "
            "(templates/portfolio_dashboard_template.xlsx) and commit it to Git."
        )

    zin = zipfile.ZipFile(TEMPLATE_FILE)
    parts = {name: zin.read(name) for name in zin.namelist()}
    sp = sheet_paths(zin)

    def get(path):
        return parts[path].decode("utf-8")

    def put(path, text):
        parts[path] = text.encode("utf-8")

    n_port = len(portfolio)
    n_trades = len(trades)
    last_port = n_port + 1
    last_trade = n_trades + 1

    # ---- Portfolio History -------------------------------------------------
    xml = get(sp[S_HISTORY])
    st = template_styles(xml)
    rows = []
    for i, r in enumerate(portfolio.itertuples(index=False), start=2):
        cells = [c_num(f"A{i}", excel_serial(r.Date), st.get("A"))]
        for col, val in zip("BCDEFG", [r.Cash_Balance, r.Invested_Value, r.Portfolio_Value,
                                       r.Daily_Return, r.Cumulative_Return, r.Drawdown]):
            cells.append(c_num(f"{col}{i}", val, st.get(col)))
        cells.append(c_formula(f"H{i}", f"YEAR(A{i})", r.Date.year, st.get("H")))
        rows.append((i, cells))
    xml = set_last_row(replace_data_rows(xml, rows), last_port)
    put(sp[S_HISTORY], xml)
    for typ, path in _rels_of(zin, sp[S_HISTORY]):
        if typ == "table":
            put(path, set_table_last_row(get(path), last_port))

    # ---- Drawdown ----------------------------------------------------------
    xml = get(sp[S_DRAWDOWN])
    st = template_styles(xml)
    rows = [(i, [c_num(f"A{i}", excel_serial(r.Date), st.get("A")),
                 c_num(f"B{i}", r.Drawdown, st.get("B"))])
            for i, r in enumerate(portfolio.itertuples(index=False), start=2)]
    put(sp[S_DRAWDOWN], set_last_row(replace_data_rows(xml, rows), last_port))

    # ---- Stock Analysis ----------------------------------------------------
    xml = get(sp[S_STOCKS])
    st = template_styles(xml)
    rows = []
    for i, r in enumerate(stocks.itertuples(index=False), start=2):
        rows.append((i, [
            c_str(f"A{i}", r.Symbol, st.get("A")),
            c_num(f"B{i}", r.Total_Trades, st.get("B")),
            c_num(f"C{i}", r.Total_PnL, st.get("C")),
            c_num(f"D{i}", r.Average_PnL, st.get("D")),
            c_num(f"E{i}", r.Winning_Trades, st.get("E")),
            c_num(f"F{i}", r.Win_Rate, st.get("F")),
        ]))
    put(sp[S_STOCKS], set_last_row(replace_data_rows(xml, rows), len(stocks) + 1))

    # ---- Monthly Returns ---------------------------------------------------
    xml = get(sp[S_MONTHLY])
    st = template_styles(xml)
    rows = []
    for i, r in enumerate(monthly.itertuples(index=False), start=2):
        month = str(r.Month)[:10]
        rows.append((i, [
            c_str(f"A{i}", month, st.get("A")),
            c_num(f"B{i}", r.Monthly_Return, st.get("B")),
            c_formula(f"C{i}", f"VALUE(LEFT(A{i},4))", int(month[:4]), st.get("C")),
        ]))
    put(sp[S_MONTHLY], set_last_row(replace_data_rows(xml, rows), len(monthly) + 1))
    for typ, path in _rels_of(zin, sp[S_MONTHLY]):
        if typ == "table":
            put(path, set_table_last_row(get(path), len(monthly) + 1))

    # ---- Trade History -----------------------------------------------------
    xml = get(sp[S_TRADES])
    st = template_styles(xml)
    rows = []
    for i, r in enumerate(trades.itertuples(index=False), start=2):
        exit_date = "" if _is_blank(r.Exit_Date) else str(r.Exit_Date)[:10]
        rows.append((i, [
            c_str(f"A{i}", r.Symbol, st.get("A")),
            c_str(f"B{i}", str(r.Entry_Date)[:10], st.get("B")),
            c_str(f"C{i}", exit_date, st.get("C")),
            c_num(f"D{i}", r.Entry_Price, st.get("D")),
            c_num(f"E{i}", r.Exit_Price, st.get("E")),
            c_num(f"F{i}", r.Quantity, st.get("F")),
            c_num(f"G{i}", r.Gross_PnL, st.get("G")),
            c_num(f"H{i}", r.Net_PnL, st.get("H")),
            c_str(f"I{i}", r.Trade_Status, st.get("I")),
            c_formula(f"J{i}", f"LEFT(C{i},4)", exit_date[:4], st.get("J"), text=True),
        ]))
    put(sp[S_TRADES], set_last_row(replace_data_rows(xml, rows), last_trade))
    for typ, path in _rels_of(zin, sp[S_TRADES]):
        if typ == "table":
            put(path, set_table_last_row(get(path), last_trade))

    # ---- Metrics (values the dashboard reads) -----------------------------
    xml = get(sp[S_METRICS])
    metric_cells = {
        "B4": kpis["initial"], "B5": kpis["final_value"], "B6": kpis["total_return"],
        "B7": kpis["cagr"], "B8": kpis["max_drawdown"], "B9": kpis["win_rate"],
        "B10": kpis["closed_trades"],
    }
    for ref, val in metric_cells.items():
        xml = replace_cell(xml, ref, c_num(ref, val, cell_style(xml, ref)) or
                           f'<c r="{ref}"/>')
    put(sp[S_METRICS], xml)

    # ---- Calc sheet: extend rows, sectors, trade ranges, clean-up ----------
    xml = get(sp[S_CALC])
    for i, sym in enumerate(stocks["Symbol"], start=CALC_FIRST_ROW):
        xml = replace_cell(xml, f"C{i}", c_str(f"C{i}", SECTORS[sym], cell_style(xml, f"C{i}")))
    for idx, sec in enumerate(CHART_SECTORS, start=4):
        if f'<c r="N{idx}"' in xml:
            xml = replace_cell(xml, f"N{idx}", c_str(f"N{idx}", sec, cell_style(xml, f"N{idx}")))
    # ranges like 'Trade History'!$A$2:$A$161 -> real last trade row
    xml = re.sub(r"('Trade History'!\$[A-Z]\$2:\$[A-Z]\$)\d+", rf"\g<1>{last_trade}", xml)
    # drop orphan formulas that point to a deleted dropdown (#REF!)
    for m in list(re.finditer(r'<c r="([A-Z]+\d+)"[^>/]*>(?:(?!</c>).)*#REF!(?:(?!</c>).)*</c>', xml, re.S)):
        ref = m.group(1)
        xml = replace_cell(xml, ref, f'<c r="{ref}"' + (f' s="{cell_style(xml, ref)}"' if cell_style(xml, ref) else "") + "/>")
    put(sp[S_CALC], strip_formula_values(xml))

    # ---- Dashboard sheet: stale cached values + KPI card text --------------
    put(sp[S_DASHBOARD], strip_formula_values(get(sp[S_DASHBOARD])))
    drawing = next(p for t, p in _rels_of(zin, sp[S_DASHBOARD]) if t == "drawing")
    dxml = get(drawing)
    texts = {
        "final_value": inr_short(kpis["final_value"]),
        "initial": inr_short(kpis["initial"]),
        "gain": inr_short(kpis["gain"]),
        "total_return": f"{kpis['total_return']:.0f}",
        "cagr": "n/a" if kpis["cagr"] is None else f"{kpis['cagr']:.0f}%",
        "closed_trades": str(kpis["closed_trades"]),
    }
    for shape, key in KPI_SHAPES.items():
        dxml = set_shape_text(dxml, shape, texts[key])
    put(drawing, dxml)

    # ---- Charts: follow new row counts, drop stale cached points ----------
    for name in list(parts):
        if re.fullmatch(r"xl/charts/chart\d+\.xml", name):
            cx = retarget_ranges(get(name), [S_HISTORY, S_DRAWDOWN], last_port)
            cx = re.sub(r"<c:(numCache|strCache)>.*?</c:\1>", "", cx, flags=re.S)
            put(name, cx)

    # ---- Workbook: recalc on open, hidden filter names, no calcChain -------
    wb = get("xl/workbook.xml")
    wb = retarget_ranges(wb, [S_HISTORY, S_DRAWDOWN], last_port)
    if "fullCalcOnLoad" not in wb:
        wb = re.sub(r"<calcPr\b", '<calcPr fullCalcOnLoad="1"', wb, count=1)
    put("xl/workbook.xml", wb)

    if "xl/calcChain.xml" in parts:
        del parts["xl/calcChain.xml"]
        put("[Content_Types].xml", re.sub(r'<Override PartName="/xl/calcChain.xml"[^>]*/>', "",
                                          get("[Content_Types].xml")))
        put("xl/_rels/workbook.xml.rels",
            re.sub(r'<Relationship\b[^>]*calcChain[^>]*/>', "", get("xl/_rels/workbook.xml.rels")))

    # ---- Write the file ----------------------------------------------------
    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    try:
        with zipfile.ZipFile(OUTPUT_FILE, "w", zipfile.ZIP_DEFLATED) as zout:
            for name in zin.namelist():                      # keep original part order
                if name in parts:
                    zout.writestr(name, parts[name])
    except PermissionError:
        raise SystemExit(f"Cannot write {OUTPUT_FILE}. Close it in Excel and run again.")


def export_excel():
    portfolio, trades, stocks, monthly, kpis = load_data()
    if not TEMPLATE_FILE.exists():
        raise FileNotFoundError(
            f"Dashboard template not found: {TEMPLATE_FILE}\n"
            "Copy your designed dashboard there "
            "(templates/portfolio_dashboard_template.xlsx) and commit it to Git."
        )
    with zipfile.ZipFile(TEMPLATE_FILE) as z:
        calc_xml = z.read(sheet_paths(z)[S_CALC]).decode("utf-8")
    check_data(stocks, template_stock_rows(calc_xml))
    build_workbook(portfolio, trades, stocks, monthly, kpis)

    cagr = "n/a" if kpis["cagr"] is None else f"{kpis['cagr']:.2f}%"
    print("Excel dashboard generated successfully!")
    print("File location:", OUTPUT_FILE)
    print(f"Final value: Rs {kpis['final_value']:,.0f} | "
          f"Total return: {kpis['total_return']:.1f}% | CAGR: {cagr} | "
          f"Closed trades: {kpis['closed_trades']}")


if __name__ == "__main__":
    export_excel()