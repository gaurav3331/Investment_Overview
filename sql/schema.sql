
CREATE DATABASE IF NOT EXISTS stock_portfolio_db;

USE stock_portfolio_db;

CREATE TABLE IF NOT EXISTS stocks (
    stock_id INT AUTO_INCREMENT PRIMARY KEY,
    symbol VARCHAR(30) NOT NULL UNIQUE,
    sector VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS daily_prices (
    price_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    trade_date DATE NOT NULL,
    open_price DECIMAL(15,4),
    high_price DECIMAL(15,4),
    low_price DECIMAL(15,4),
    close_price DECIMAL(15,4),
    volume BIGINT,
    UNIQUE(stock_id, trade_date),
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

CREATE TABLE IF NOT EXISTS indicators (
    indicator_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    trade_date DATE NOT NULL,
    ma_20 DECIMAL(15,4),
    ma_50 DECIMAL(15,4),
    rsi_14 DECIMAL(10,4),
    atr_14 DECIMAL(15,4),
    UNIQUE(stock_id, trade_date),
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

CREATE TABLE IF NOT EXISTS signals (
    signal_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    signal_date DATE NOT NULL,
    signal_type VARCHAR(10) NOT NULL,
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

CREATE TABLE IF NOT EXISTS trades (
    trade_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    entry_date DATE NOT NULL,
    exit_date DATE,
    entry_price DECIMAL(15,4),
    exit_price DECIMAL(15,4),
    quantity INT,
    gross_pnl DECIMAL(15,2),
    net_pnl DECIMAL(15,2),
    trade_status VARCHAR(15),
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

CREATE TABLE IF NOT EXISTS portfolio_daily (
    portfolio_date DATE PRIMARY KEY,
    cash_balance DECIMAL(18,2),
    invested_value DECIMAL(18,2),
    portfolio_value DECIMAL(18,2),
    daily_return DECIMAL(12,6),
    cumulative_return DECIMAL(12,6)
);

INSERT IGNORE INTO stocks (symbol, sector)
VALUES
('RELIANCE.NS', 'Energy'),
('HDFCBANK.NS', 'Banking'),
('ICICIBANK.NS', 'Banking'),
('INFY.NS', 'IT'),
('TCS.NS', 'IT'),
('ITC.NS', 'FMCG'),
('SBIN.NS', 'Banking'),
('LT.NS', 'Infrastructure'),
('TATAMOTORS.NS', 'Automobile'),
('SUNPHARMA.NS', 'Pharma');
