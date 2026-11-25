--1. Total number of stocks
SELECT COUNT(*) AS total_stocks
FROM stocks;

--2. Total historical price records
SELECT COUNT(*) AS total_price_records
FROM daily_prices;

--3. Stock-wise historical data coverage
SELECT
    s.symbol,
    COUNT(*) AS trading_days,
    MIN(d.trade_date) AS first_date,
    MAX(d.trade_date) AS last_date
FROM daily_prices d
JOIN stocks s
    ON d.stock_id = s.stock_id
GROUP BY s.symbol
ORDER BY trading_days DESC;

--4. Stock-wise trading performance
SELECT
    s.symbol,
    COUNT(*) AS total_trades,
    SUM(CASE WHEN t.net_pnl > 0 THEN 1 ELSE 0 END) AS winning_trades,
    SUM(CASE WHEN t.net_pnl < 0 THEN 1 ELSE 0 END) AS losing_trades,
    ROUND(SUM(t.net_pnl), 2) AS total_net_profit,
    ROUND(AVG(t.net_pnl), 2) AS average_profit
FROM trades t
JOIN stocks s
    ON t.stock_id = s.stock_id
WHERE t.trade_status = 'CLOSED'
GROUP BY s.symbol
ORDER BY total_net_profit DESC;

--5. Overall win rate
SELECT
    COUNT(*) AS total_trades,
    SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) AS winning_trades,
    ROUND(
        100.0 * SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS win_rate_percentage
FROM trades
WHERE trade_status = 'CLOSED';


--6. Monthly portfolio returns
SELECT
    YEAR(portfolio_date) AS year,
    MONTH(portfolio_date) AS month,
    ROUND(
        (MAX(portfolio_value) /
        NULLIF(MIN(portfolio_value), 0) - 1) * 100,
        2
    ) AS approximate_monthly_return
FROM portfolio_daily
GROUP BY YEAR(portfolio_date), MONTH(portfolio_date)
ORDER BY year, month;

--7. Highest and lowest portfolio value
SELECT
    MAX(portfolio_value) AS highest_value,
    MIN(portfolio_value) AS lowest_value
FROM portfolio_daily;

--8. Buy and sell signal counts
SELECT
    signal_type,
    COUNT(*) AS total_signals
FROM signals
GROUP BY signal_type;

--1. Sector-wise performance
SELECT
    s.sector,
    COUNT(t.trade_id) AS total_trades,
    ROUND(SUM(t.net_pnl), 2) AS total_profit,
    ROUND(AVG(t.net_pnl), 2) AS average_profit
FROM trades t
JOIN stocks s
    ON t.stock_id = s.stock_id
WHERE t.trade_status = 'CLOSED'
GROUP BY s.sector
ORDER BY total_profit DESC;


--2. Profit factor
SELECT
    ROUND(
        SUM(CASE WHEN net_pnl > 0 THEN net_pnl ELSE 0 END)
        /
        NULLIF(
            ABS(SUM(CASE WHEN net_pnl < 0 THEN net_pnl ELSE 0 END)),
            0
        ),
        2
    ) AS profit_factor
FROM trades
WHERE trade_status = 'CLOSED';

--3. Average winning and losing trade
SELECT
    ROUND(AVG(CASE
        WHEN net_pnl > 0 THEN net_pnl
    END), 2) AS average_winning_trade,

    ROUND(AVG(CASE
        WHEN net_pnl < 0 THEN net_pnl
    END), 2) AS average_losing_trade
FROM trades
WHERE trade_status = 'CLOSED';


--4. Best and worst trades

SELECT
    s.symbol,
    t.entry_date,
    t.exit_date,
    t.net_pnl
FROM trades t
JOIN stocks s
    ON t.stock_id = s.stock_id
WHERE t.trade_status = 'CLOSED'
ORDER BY t.net_pnl DESC
LIMIT 5;


--5. Maximum portfolio drawdown
WITH portfolio_peaks AS (
    SELECT
        portfolio_date,
        portfolio_value,
        MAX(portfolio_value) OVER (
            ORDER BY portfolio_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS peak_value
    FROM portfolio_daily
)
SELECT
    ROUND(
        MIN(
            (portfolio_value / NULLIF(peak_value, 0) - 1) * 100
        ),
        2
    ) AS maximum_drawdown_percentage
FROM portfolio_peaks;


--6. Longest-held trades]
SELECT
    s.symbol,
    t.entry_date,
    t.exit_date,
    DATEDIFF(t.exit_date, t.entry_date) AS holding_days,
    t.net_pnl
FROM trades t
JOIN stocks s
    ON t.stock_id = s.stock_id
WHERE t.trade_status = 'CLOSED'
ORDER BY holding_days DESC
LIMIT 10;