# Sample Superstore source profile

Superstore.csv contains **9,994 records and 21 columns**. The brief expects 9,994 records and 21 columns. The observed shape matches that expectation.

SHA-256 `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`. Decoding used `cp1252`. CSV fields were read as text before analytical type checks. The data dictionary lists the original headers, logical and observed types, descriptions, completeness, cardinalities and examples. `structure.txt` displays the pandas DataFrame structure and the first five records.

## Coverage and grain

- **Order Date** spans 2014-01-03 through 2017-12-30 across 9,994 parsed rows. Among slash-formatted values, 5,952 uniquely support month-first and 0 uniquely support day-first parsing.
- **Ship Date** spans 2014-01-07 through 2018-01-05 across 9,994 parsed rows. Among slash-formatted values, 6,096 uniquely support month-first and 0 uniquely support day-first parsing.
- The parser used %m/%d/%Y, %Y-%m-%d. Day/month reversal would produce a different valid date for 3,683 order dates and 3,554 ship dates.
- Among 9,994 parsed date pairs, elapsed time ranges from 0 to 7 days. 0 ship dates precede their order date.
- Each parsed Row ID identifies one source sales line. The input contains 5,009 distinct nonblank order IDs. There are 8 order/product pairs occurring on multiple records.
- 2,538 orders have one line and 2,471 have multiple lines. Median lines per order: 1.0. Largest order: 14 lines.
- All fields match an earlier record on 0 records. Excluding Row ID yields 1 matching additional record(s). Identical business values may recur on legitimate order lines. Reconcile Row IDs before deduplication.

## Source quality and dimension candidates

- Blank or whitespace-only cells total 0. Fields with blanks: none. Potential missing literals flagged: 0.
- Detected 0 nonblank numeric parse failures, 0 nonblank date parse failures and 0 numeric values outside the expected business ranges.
- 0 sets of text values agree after case and whitespace normalization. 241 fields contain outer whitespace or nonbreaking spaces. Review the individual observations in `issues.csv`.
- **Customer ID** has 793 distinct nonblank keys. 0 map to multiple combinations of Customer Name, Segment.
- **Product ID** has 1,862 distinct nonblank keys. 32 map to multiple combinations of Product Name, Category, Sub-Category.
- **Sub-Category** has 17 distinct nonblank keys. 0 map to multiple combinations of Category.
- **Order ID** has 5,009 distinct nonblank keys. 0 map to multiple combinations of Order Date, Customer ID.
- Product ID, product name, category and subcategory together identify 1,894 distinct source variants. Retain the description associated with each line when assigning product keys.
- The five geography fields form 632 distinct raw combinations. 11 nonblank postal tokens begin with zero. 438 nonblank U.S. postal codes warrant format review.

## Measures and potential outliers

| Measure | Parsed rows | Minimum | Median | Maximum | Negative rows | Outside IQR fences |
|---|---:|---:|---:|---:|---:|---:|
| Sales | 9994 | 0.444 | 54.490 | 22638.48 | 0 | 1167 |
| Quantity | 9994 | 1 | 3.0 | 14 | 0 | 170 |
| Discount | 9994 | 0 | 0.20 | 0.8 | 0 | 856 |
| Profit | 9994 | -6599.978 | 8.6665 | 8399.976 | 1871 | 1881 |

Totals across valid numeric cells: Sales = 2297200.8603, Quantity = 37873, Profit = 286397.0217. Sales and profit are in source currency units. Quantity counts units. Discount is a line-level fraction.

Maximum observed decimal places: Sales = 4, Quantity = 0, Discount = 2, Profit = 4. Select staging and fact types that retain this precision.

The outlier screen uses linear-interpolated quartiles and strict 1.5-IQR fences. Extreme sales or negative profit can describe real transactions. The profile retains all records. `numeric_statistics.csv` includes means, sample standard deviations and the exact fences.

## Categorical distributions

| Attribute | Distinct nonblank labels |
|---|---:|
| Ship Mode | 4 |
| Segment | 3 |
| Country | 1 |
| City | 531 |
| State | 49 |
| Region | 4 |
| Category | 3 |
| Sub-Category | 17 |

`categorical_frequencies.csv` gives counts and percentages of all input records for each nonblank label. Data-record numbers in `issues.csv` start at one after the header. A record can appear in multiple checks.
