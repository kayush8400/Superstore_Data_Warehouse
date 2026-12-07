-- Run in MySQL Workbench after the warehouse load. Currency amounts retain source precision.
USE SuperstoreDW;

-- Q01 Portfolio totals at line, order and unit grain
SELECT COUNT(*) AS line_count, COUNT(DISTINCT order_id) AS orders,
       SUM(sales) AS sales, SUM(profit) AS profit, SUM(quantity) AS units
FROM Fact_Sales;

-- Q02 Annual sales and profit by order date
SELECT order_year, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail
GROUP BY order_year ORDER BY order_year;

-- Q03 Quarterly sales and profit across order years
SELECT order_year, order_quarter, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail
GROUP BY order_year, order_quarter ORDER BY order_year, order_quarter;

-- Q04 Monthly sales across order years
SELECT order_year, order_month, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail
GROUP BY order_year, order_month ORDER BY order_year, order_month;

-- Q05 Year-over-year sales growth for adjacent calendar years
WITH annual AS (
    SELECT order_year, SUM(sales) AS sales FROM vw_sales_detail GROUP BY order_year
), comparison AS (
    SELECT annual.*, LAG(sales) OVER (ORDER BY order_year) AS previous_sales,
           LAG(order_year) OVER (ORDER BY order_year) AS previous_year FROM annual
)
SELECT order_year, sales, previous_year, previous_sales,
       CASE WHEN previous_year = order_year - 1
            THEN ROUND(100 * (sales - previous_sales) / NULLIF(previous_sales, 0), 4)
       END AS growth_pct
FROM comparison ORDER BY order_year;

-- Q06 Regional sales and profit
SELECT region, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY region ORDER BY sales DESC, region;

-- Q07 State sales and profit
SELECT country, state, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY country, state ORDER BY profit DESC, country, state;

-- Q08 Market rankings within each state
WITH cities AS (
    SELECT country, state, city, SUM(sales) AS sales, SUM(profit) AS profit
    FROM vw_sales_detail GROUP BY country, state, city
)
SELECT cities.*, DENSE_RANK() OVER (PARTITION BY country, state ORDER BY sales DESC) AS state_sales_rank,
       DENSE_RANK() OVER (PARTITION BY country, state ORDER BY profit DESC) AS state_profit_rank
FROM cities ORDER BY country, state, state_sales_rank, city;

-- Q09 Category sales
SELECT category, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY category ORDER BY sales DESC, category;

-- Q10 Subcategory profit
SELECT category, subcategory, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY category, subcategory ORDER BY profit DESC, category, subcategory;

-- Q11 Highest revenue product variants
SELECT product_key, product_id, product_name, category, subcategory, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY product_key, product_id, product_name, category, subcategory
ORDER BY sales DESC, product_key LIMIT 10;

-- Q12 Highest profit product variants
SELECT product_key, product_id, product_name, category, subcategory, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY product_key, product_id, product_name, category, subcategory
ORDER BY profit DESC, product_key LIMIT 10;

-- Q13 Largest net losses by product variant
SELECT product_key, product_id, product_name, category, subcategory, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY product_key, product_id, product_name, category, subcategory
HAVING SUM(profit) < 0 ORDER BY profit, product_key LIMIT 10;

-- Q14 Highest revenue customers and share of all sales
WITH customers AS (
    SELECT customer_id, customer_name, SUM(sales) AS sales
    FROM vw_sales_detail GROUP BY customer_id, customer_name
)
SELECT customer_id, customer_name, sales,
       ROUND(100 * sales / NULLIF(SUM(sales) OVER (), 0), 4) AS revenue_share_pct
FROM customers ORDER BY sales DESC, customer_id LIMIT 10;

-- Q15 Segment sales, profit, order count and order value
SELECT segment, SUM(sales) AS sales, SUM(profit) AS profit, COUNT(DISTINCT order_id) AS orders,
       ROUND(SUM(sales) / NULLIF(COUNT(DISTINCT order_id),0), 2) AS sales_per_order
FROM vw_sales_detail GROUP BY segment ORDER BY sales DESC, segment;

-- Q16 Discount bands and line profitability
WITH banded AS (
    SELECT CASE WHEN discount = 0 THEN '0%'
                WHEN discount <= 0.20 THEN '(0%, 20%]'
                WHEN discount <= 0.40 THEN '(20%, 40%]'
                WHEN discount <= 0.60 THEN '(40%, 60%]'
                ELSE 'Over 60%' END AS discount_band, discount, sales, profit
    FROM Fact_Sales
)
SELECT discount_band, MIN(discount) AS min_discount, MAX(discount) AS max_discount,
       COUNT(*) AS line_count, SUM(sales) AS sales, SUM(profit) AS profit,
       ROUND(100 * SUM(profit) / NULLIF(SUM(sales),0), 4) AS margin_pct,
       ROUND(100 * SUM(CASE WHEN profit < 0 THEN 1 ELSE 0 END) / COUNT(*), 4) AS loss_line_pct
FROM banded GROUP BY discount_band ORDER BY min_discount;

-- Q17 Shipping mode sales, profit and distinct order count
SELECT ship_mode, SUM(sales) AS sales, SUM(profit) AS profit, COUNT(DISTINCT order_id) AS orders
FROM vw_sales_detail GROUP BY ship_mode ORDER BY orders DESC, ship_mode;

-- Q18 Order-to-ship days per distinct order and shipping mode
WITH orders AS (
    SELECT order_id, MIN(ship_mode) AS ship_mode, MIN(shipping_days) AS shipping_days
    FROM vw_sales_detail GROUP BY order_id
    HAVING COUNT(DISTINCT order_date_key, ship_date_key, ship_mode_key) = 1
)
SELECT ship_mode, COUNT(*) AS orders, ROUND(AVG(shipping_days), 3) AS average_days,
       MIN(shipping_days) AS minimum_days, MAX(shipping_days) AS maximum_days
FROM orders GROUP BY ship_mode ORDER BY average_days DESC, ship_mode;

-- Q19 Regional category sales and profit
SELECT region, category, SUM(sales) AS sales, SUM(profit) AS profit
FROM vw_sales_detail GROUP BY region, category ORDER BY region, sales DESC, category;

-- Q20 Sales-weighted profit margins for each category
SELECT category, SUM(sales) AS sales, SUM(profit) AS profit,
       ROUND(100 * SUM(profit) / NULLIF(SUM(sales),0), 4) AS margin_pct
FROM vw_sales_detail GROUP BY category ORDER BY margin_pct DESC, category;

-- Q21 Repeat customer counts and contribution to sales
WITH customers AS (
    SELECT customer_id, COUNT(DISTINCT order_id) AS orders, SUM(sales) AS sales
    FROM vw_sales_detail GROUP BY customer_id
), cohorts AS (
    SELECT CASE WHEN orders >= 2 THEN 'Repeat' ELSE 'One order' END AS customer_group,
           COUNT(*) AS customers, SUM(orders) AS orders, SUM(sales) AS sales
    FROM customers GROUP BY CASE WHEN orders >= 2 THEN 'Repeat' ELSE 'One order' END
)
SELECT customer_group, customers, orders, sales,
       ROUND(100 * sales / NULLIF(SUM(sales) OVER (), 0), 4) AS revenue_share_pct
FROM cohorts ORDER BY customers DESC, customer_group;
