# Business questions for SuperstoreDW

These questions define the first milestone in the proposal. The IDs will connect each question to its SQL, result table, and business interpretation in Phase 6. Sales and profit refer to amounts recorded on each source line. Use order date for sales periods and count each verified Order ID once for order-level metrics.

| ID | Question and metric | Business relevance | Decision supported |
|---|---|---|---|
| Q01 | What are total sales, profit, units, and distinct orders across the file? | Separates commercial value, volume, and transaction count. These totals also anchor later comparisons. | Set the reporting baseline and investigate any dashboard that disagrees with it. |
| Q02 | How do annual sales and profit change over the observed order years? | Sales and earnings can move at different rates. | Select years for a closer review of product mix or discounting. |
| Q03 | Which calendar quarters have the highest sales, and how much profit do those quarters earn? | Seasonal peaks can raise fulfillment demand without delivering proportional profit. | Plan inventory and staffing around quarters that account for substantial volume. |
| Q04 | Which year-months show recurring sales peaks or unusually low sales? | A chronological monthly series helps distinguish recurring demand from isolated large orders. | Time replenishment and review the orders behind exceptional months. |
| Q05 | What is year-over-year sales growth for each year with a comparable prior year? | Percentage change puts changes in sales on a comparable scale. | Assess whether the latest observed growth supports revising a sales target. |
| Q06 | Which regions produce the most sales and profit? | Regional rankings identify where revenue converts into earnings. | Prioritize regional sales or margin reviews. |
| Q07 | Which states produce the largest profits and net losses? | A positive regional total can conceal loss-making states. | Investigate discount policies and the product mix in the states with the largest losses. |
| Q08 | Which cities within each state generate the most sales and profit? | City and state together distinguish identically named cities. | Select local markets for account development or a pricing review. |
| Q09 | How much sales revenue does each product category contribute? | Category revenue measures the scale of each line of business. | Choose categories that warrant more detailed assortment analysis. |
| Q10 | Which product subcategories produce the largest gains or losses? | Subcategory results can expose weaknesses hidden in a profitable category. | Prioritize subcategories for supplier, pricing, or assortment review. |
| Q11 | Which ten products generate the most sales? | Revenue concentration highlights items that may materially affect demand planning. | Prioritize availability reviews for high-revenue products. |
| Q12 | Which ten products generate the most profit? | Profit identifies products that make a material contribution after recorded costs. | Select products for a promotion or placement trial. |
| Q13 | Which products with negative total profit generate the largest net losses? | A net loss across all sales of a product is a different issue from one unprofitable line. | Review discounts and transaction mix before changing a product's price or assortment status. |
| Q14 | Who are the ten highest-revenue customers, and what share of all sales does each contribute? | Customer concentration measures dependence on individual accounts. | Assign account coverage and review exposure to the largest customers. |
| Q15 | How do sales, profit, order count, and sales per order vary by customer segment? | Order size helps explain segment differences that revenue alone can obscure. | Tailor account coverage or offers to the purchasing pattern of each segment. |
| Q16 | How do profit margin and the share of loss-making lines vary across discount bands? | Comparing bands identifies pricing patterns for investigation. Product mix can influence the relationship. | Select bands and categories for a controlled pricing review. |
| Q17 | How do sales, profit, and distinct order counts vary by shipping method? | Volume and order value show which services handle the most business. | Prioritize carrier or service reviews by observed use. |
| Q18 | What is the mean order-to-ship time in calendar days for each shipping method? | Dispatch lead time describes the part of fulfillment that the two source dates measure. | Review dispatch processes for modes with longer or more variable lead times. |
| Q19 | Which category and region combinations drive sales and profit? | National totals can mask geographic differences in the assortment. | Choose region-specific product mixes for further assessment. |
| Q20 | How do aggregate profit margins compare across categories? | A comparable percentage reveals the earnings generated per unit of sales. | Identify categories whose pricing or cost structure needs investigation. |
| Q21 | How many customers place repeat orders, and how much revenue comes from those customers? | Repeat purchasing describes account behavior over the observed four order years. | Prioritize retention analysis for segments with recurring customers. |

## Measurement conventions

- Retain full source precision for sales and profit. Calculate profit margin as summed profit divided by summed sales. Report it as a percentage and leave the ratio undefined if summed sales is zero.
- For Q05, calculate the change relative to the previous calendar year's sales and disclose the source date boundaries. For Q14, divide customer sales by sales across all customers, including customers outside the top ten.
- Rank products by the agreed product variant key and customers by Customer ID. Break ranking ties consistently using the underlying key. Keep location labels qualified by state and country.
- For Q16, define disjoint bands before querying and show the number of lines in each band. Count a loss-making line once when its profit is below zero. An observed association alone cannot establish the effect of changing discounts.
- For Q18, collapse order lines to one record per order after checking that its lines agree on the order date, ship date, and shipping mode. There is no delivery timestamp or service promise in the CSV.
- For Q21, define a repeat customer as a Customer ID with two or more distinct Order IDs in this file. Use all lines from those customers when measuring their revenue contribution.
