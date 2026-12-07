-- Each example uses order date to assign a sale to a period.
USE SuperstoreDW;

-- O01 Roll-up from subcategory to category to the entire portfolio
SELECT category, subcategory, GROUPING(category) AS all_categories,
       GROUPING(subcategory) AS all_subcategories, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY category, subcategory WITH ROLLUP;

-- O02 Drill from the 2017 annual total into quarters and months
SELECT order_year, order_quarter, order_month, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail WHERE order_year = 2017
GROUP BY order_year, order_quarter, order_month ORDER BY order_quarter, order_month;

-- O03 Slice the warehouse on one region
SELECT category, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail WHERE region = 'West'
GROUP BY category ORDER BY sales DESC, category;

-- O04 Dice on year, two regions and two categories
SELECT region, category, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail WHERE order_year = 2017
  AND region IN ('West','East') AND category IN ('Technology','Office Supplies')
GROUP BY region, category ORDER BY region, category;

-- O05 Pivot geographic region into columns
SELECT category,
       SUM(CASE WHEN region='Central' THEN sales ELSE 0 END) AS central_sales,
       SUM(CASE WHEN region='East' THEN sales ELSE 0 END) AS east_sales,
       SUM(CASE WHEN region='South' THEN sales ELSE 0 END) AS south_sales,
       SUM(CASE WHEN region='West' THEN sales ELSE 0 END) AS west_sales,
       SUM(sales) AS total_sales
FROM vw_sales_detail GROUP BY category ORDER BY category;

-- O06 Aggregate line measures and count orders across the portfolio
SELECT COUNT(*) AS line_count, COUNT(DISTINCT order_id) AS orders,
       SUM(quantity) AS units, SUM(sales) AS sales, SUM(profit) AS profit
FROM Fact_Sales;

-- O07 Multidimensional profitability across segment, category and region
SELECT segment, category, region, COUNT(*) AS line_count, SUM(sales) AS sales, SUM(profit) AS profit,
       ROUND(100 * SUM(profit) / NULLIF(SUM(sales),0), 4) AS margin_pct
FROM vw_sales_detail GROUP BY segment, category, region
ORDER BY profit DESC, segment, category, region;
