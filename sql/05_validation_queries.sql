USE SuperstoreDW;
SELECT COUNT(*) AS source_rows, SUM(CAST(sales AS DECIMAL(14,4))) AS sales, SUM(CAST(profit AS DECIMAL(14,4))) AS profit, SUM(CAST(quantity AS UNSIGNED)) AS units FROM Staging_Sales;
SELECT COUNT(*) AS fact_rows, COUNT(DISTINCT row_id) AS unique_rows, SUM(sales) AS sales, SUM(profit) AS profit, SUM(quantity) AS units FROM Fact_Sales;
SELECT COUNT(*) AS joined_rows, SUM(sales) AS sales, SUM(profit) AS profit FROM vw_sales_detail;
SELECT COUNT(*) AS orphan_rows FROM Fact_Sales f LEFT JOIN Dim_Date od ON f.order_date_key=od.date_key LEFT JOIN Dim_Date sd ON f.ship_date_key=sd.date_key LEFT JOIN Dim_Customer c ON f.customer_key=c.customer_key LEFT JOIN Dim_Product p ON f.product_key=p.product_key LEFT JOIN Dim_Geography g ON f.geography_key=g.geography_key LEFT JOIN Dim_Ship_Mode m ON f.ship_mode_key=m.ship_mode_key WHERE od.date_key IS NULL OR sd.date_key IS NULL OR c.customer_key IS NULL OR p.product_key IS NULL OR g.geography_key IS NULL OR m.ship_mode_key IS NULL;
