USE SuperstoreDW;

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
