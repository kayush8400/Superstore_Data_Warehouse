-- WARNING: running this script deletes ALL existing contents of SuperstoreDW.
-- Use only when creating or intentionally resetting the project database.
DROP DATABASE IF EXISTS SuperstoreDW;
CREATE DATABASE SuperstoreDW CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
USE SuperstoreDW;

CREATE TABLE Staging_Sales (
    stage_key INT UNSIGNED PRIMARY KEY,
    row_id TEXT NOT NULL,
    order_id TEXT NOT NULL,
    order_date TEXT NOT NULL,
    ship_date TEXT NOT NULL,
    ship_mode TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    segment TEXT NOT NULL,
    country TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    region TEXT NOT NULL,
    product_id TEXT NOT NULL,
    category TEXT NOT NULL,
    subcategory TEXT NOT NULL,
    product_name TEXT NOT NULL,
    sales TEXT NOT NULL,
    quantity TEXT NOT NULL,
    discount TEXT NOT NULL,
    profit TEXT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE Dim_Date (
    date_key INT UNSIGNED PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    day_of_month TINYINT UNSIGNED NOT NULL,
    month_number TINYINT UNSIGNED NOT NULL,
    month_name VARCHAR(9) NOT NULL,
    quarter_number TINYINT UNSIGNED NOT NULL,
    calendar_year SMALLINT UNSIGNED NOT NULL,
    day_of_week VARCHAR(9) NOT NULL,
    CHECK (day_of_month BETWEEN 1 AND 31),
    CHECK (month_number BETWEEN 1 AND 12),
    CHECK (quarter_number BETWEEN 1 AND 4),
    INDEX ix_date_calendar (calendar_year, quarter_number, month_number)
) ENGINE=InnoDB;

CREATE TABLE Dim_Customer (
    customer_key INT UNSIGNED PRIMARY KEY,
    customer_id VARCHAR(64) NOT NULL UNIQUE,
    customer_name VARCHAR(160) NOT NULL,
    segment VARCHAR(64) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE Dim_Product (
    product_key INT UNSIGNED PRIMARY KEY,
    product_id VARCHAR(64) NOT NULL,
    product_name VARCHAR(255) NOT NULL,
    category VARCHAR(64) NOT NULL,
    subcategory VARCHAR(128) NOT NULL,
    UNIQUE KEY uq_product_variant (product_id, product_name, category, subcategory),
    INDEX ix_product_category (category, subcategory)
) ENGINE=InnoDB;

CREATE TABLE Dim_Geography (
    geography_key INT UNSIGNED PRIMARY KEY,
    country VARCHAR(96) NOT NULL,
    region VARCHAR(64) NOT NULL,
    state VARCHAR(96) NOT NULL,
    city VARCHAR(128) NOT NULL,
    postal_code VARCHAR(32) NOT NULL,
    UNIQUE KEY uq_geography (country, region, state, city, postal_code),
    INDEX ix_geography_region (region, state, city)
) ENGINE=InnoDB;

CREATE TABLE Dim_Ship_Mode (
    ship_mode_key INT UNSIGNED PRIMARY KEY,
    ship_mode VARCHAR(64) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE Fact_Sales (
    row_id INT UNSIGNED PRIMARY KEY,
    order_id VARCHAR(64) NOT NULL,
    order_date_key INT UNSIGNED NOT NULL,
    ship_date_key INT UNSIGNED NOT NULL,
    customer_key INT UNSIGNED NOT NULL,
    product_key INT UNSIGNED NOT NULL,
    geography_key INT UNSIGNED NOT NULL,
    ship_mode_key INT UNSIGNED NOT NULL,
    sales DECIMAL(14,4) NOT NULL,
    quantity INT UNSIGNED NOT NULL,
    discount DECIMAL(5,4) NOT NULL,
    profit DECIMAL(14,4) NOT NULL,
    shipping_days INT UNSIGNED NOT NULL,
    CHECK (quantity > 0),
    CHECK (discount BETWEEN 0 AND 1),
    CHECK (ship_date_key >= order_date_key),
    INDEX ix_fact_order (order_id),
    CONSTRAINT fk_fact_order_date FOREIGN KEY (order_date_key) REFERENCES Dim_Date (date_key),
    CONSTRAINT fk_fact_ship_date FOREIGN KEY (ship_date_key) REFERENCES Dim_Date (date_key),
    CONSTRAINT fk_fact_customer FOREIGN KEY (customer_key) REFERENCES Dim_Customer (customer_key),
    CONSTRAINT fk_fact_product FOREIGN KEY (product_key) REFERENCES Dim_Product (product_key),
    CONSTRAINT fk_fact_geography FOREIGN KEY (geography_key) REFERENCES Dim_Geography (geography_key),
    CONSTRAINT fk_fact_ship_mode FOREIGN KEY (ship_mode_key) REFERENCES Dim_Ship_Mode (ship_mode_key)
) ENGINE=InnoDB;

CREATE OR REPLACE VIEW vw_sales_detail AS
SELECT f.row_id, f.order_id, od.full_date AS order_date, sd.full_date AS ship_date,
       m.ship_mode, c.customer_id, c.customer_name, c.segment, g.country, g.city,
       g.state, g.postal_code, g.region, p.product_id, p.category, p.subcategory,
       p.product_name, f.sales, f.quantity, f.discount, f.profit, f.shipping_days,
       f.order_date_key, f.ship_date_key, f.customer_key, f.product_key,
       f.geography_key, f.ship_mode_key, od.calendar_year AS order_year,
       od.quarter_number AS order_quarter, od.month_number AS order_month
FROM Fact_Sales AS f
JOIN Dim_Date AS od ON od.date_key = f.order_date_key
JOIN Dim_Date AS sd ON sd.date_key = f.ship_date_key
JOIN Dim_Customer AS c ON c.customer_key = f.customer_key
JOIN Dim_Product AS p ON p.product_key = f.product_key
JOIN Dim_Geography AS g ON g.geography_key = f.geography_key
JOIN Dim_Ship_Mode AS m ON m.ship_mode_key = f.ship_mode_key;

CREATE OR REPLACE VIEW vw_monthly_sales AS
SELECT order_year, order_month, COUNT(DISTINCT order_id) AS order_count,
       SUM(sales) AS sales, SUM(profit) AS profit, SUM(quantity) AS quantity
FROM vw_sales_detail
GROUP BY order_year, order_month;

CREATE OR REPLACE VIEW vw_category_performance AS
SELECT category, SUM(sales) AS sales, SUM(profit) AS profit, SUM(quantity) AS quantity,
       100 * SUM(profit) / NULLIF(SUM(sales), 0) AS margin_pct
FROM vw_sales_detail
GROUP BY category;
