# Design and Implementation of a Sales Data Warehouse

Ayushkumar Kachhadiya · Kennesaw State University · CS 7050 Data Warehousing and Data Mining · Section 01

## Roadmap and Phase 1

The [ten-phase implementation roadmap](documentation/Implementation_Roadmap.md) maps the work from source exploration through the final submission. The [proposal alignment review](documentation/Proposal_Alignment.md) maps the approved commitments to verification steps. The [business questions](documentation/Business_Questions.md) define 21 analyses and the decisions they support.

The initial milestone includes a byte-preserved [raw CSV](data/raw/Superstore.csv), the [approved proposal](documentation/CS7050_Project_Proposal_Ayushkumar_Kachhadiya_Completed.pdf), the [Python profiler](python/01_data_exploration.py), the [measured findings](results/phase1/findings.md), and the source-field portion of the [Excel dictionary](documentation/Data_Dictionary.xlsx). The instructor-facing report, presentation, and database validation belong to the later milestones.

## Reproduce the profile on Windows

From the project root, run the following in PowerShell with Python 3.10 or newer. The virtual environment can be created once. This phase reads the CSV from disk and writes the results locally.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe python\01_data_exploration.py
Get-Content results\phase1\findings.md
```

The pipeline reads all fields as text first. It uses pandas for a structural inspection and product-variant counts, NumPy for order-line distributions, and Python decimals for exact financial controls. The supplied file decodes as Windows-1252. Both date columns have unambiguous month-first examples, and every value parses using the U.S. convention.

To inspect a different input, specify a separate results directory so the original run can be compared with the new one.

```powershell
.\.venv\Scripts\python.exe python\01_data_exploration.py --input "C:\path\to\another\Superstore.csv" --output-dir results\alternate_profile
```

| Output under `results/phase1/` | What it establishes |
|---|---|
| [findings.md](results/phase1/findings.md) | Human-readable findings about the fact grain, date coverage, source quality, categorical variables, and outliers. |
| [structure.txt](results/phase1/structure.txt) | DataFrame shape, columns, raw storage types, and a five-record preview. |
| [data_dictionary.csv](results/phase1/data_dictionary.csv) | Every source header, analytical type, meaning, role, example, and completeness/distinct-value count. |
| [numeric_statistics.csv](results/phase1/numeric_statistics.csv) | Counts, extrema, means, medians, quartiles, standard deviations, outlier fences, and additive totals. |
| [categorical_frequencies.csv](results/phase1/categorical_frequencies.csv) | Counts and shares of lines by label, including states and cities. |
| [issues.csv](results/phase1/issues.csv) | Individual observations for review, including product-ID conflicts, matching business fields, postal formatting, and potential outliers. A row can occur in several checks. |
| [profile.json](results/phase1/profile.json) | Portable source checksum, date checks, candidate keys, measured grain, package versions, and control totals. |

## Verify this source

The attached CSV is the project input. Its name and size agree with the listing for the source named in the proposal. [Kaggle dataset](https://www.kaggle.com/datasets/binib1997/superstore)

```powershell
(Get-FileHash -Algorithm SHA256 data\raw\Superstore.csv).Hash
```

The expected SHA-256 for the attached file is `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`. A run against this file should produce the following controls before any staging or transformation.

| Control | Measured value |
|---|---:|
| Source rows / columns | 9,994 / 21 |
| Distinct Row IDs / Order IDs | 9,994 / 5,009 |
| Blank or whitespace-only cells / exact full-row duplicates | 0 / 0 |
| Total sales, source currency units | 2,297,200.8603 |
| Total profit, source currency units | 286,397.0217 |
| Total quantity, units | 37,873 |

## Decisions for cleaning and modeling

- Keep the fact grain at one row per source Row ID. Row IDs 3406 and 3407 match on all 20 other fields. Both carry distinct source identities. Preserve both unless additional evidence establishes a duplicate.
- The file has 1,862 Product IDs and 1,894 observed combinations of ID, name, category, and subcategory. For example, `FUR-CH-10001146` appears on both a gray manager's chair and a black task chair. Resolve each fact to one observed combination and retain the source Product ID for roll-up. Validate that the product join preserves the row count and both financial totals.
- Store postal codes as text. There are 438 four-digit U.S. postal entries. Preserve their raw tokens in staging and document any five-character ZIP normalization in the cleaned copy. For example, Fairfield, Connecticut is encoded as `6824`; its five-character representation is `06824`.
- Build the date dimension across both roles. Orders run from January 3, 2014 through December 30, 2017. Shipments run from January 7, 2014 through January 5, 2018. Use order date for sales trends and elapsed calendar days for order-to-ship analysis.
- Keep the four fractional digits observed in Sales and Profit for reconciliation. Retain all 1,871 negative-profit lines. The IQR flags identify unusual values for investigation and supply no evidence by themselves to remove a line.

## Evidence and troubleshooting

For the Phase 1 report evidence, capture the profiler completion message and the coverage section in the generated findings. Capture the two product-name variants for the example ID and a source row with a short ZIP code as evidence for the modeling choices. The roadmap describes the Workbench screenshots for later phases.

If a file path fails, run from the repository root or pass an explicit `--input`. If an import fails, use the same virtual-environment interpreter for installation and execution. A required-header or field-count error includes the failing header or record. Check the source export before editing any data. For another dataset version, record its checksum and inspect its date and encoding conventions before using the optional `--date-format` or `--encoding` overrides.

## Complete implementation: run locally

The cleaned dataset, dimensional transformation, offline validation and charts have been generated. MySQL server execution is not verified in the supplied build. In MySQL Workbench, open and run `sql/01_create_database.sql` (WARNING: resets SuperstoreDW), then `sql/02_analytical_views.sql`. From the project root in PowerShell:

```powershell
$env:MYSQL_HOST='127.0.0.1'
$env:MYSQL_PORT='3306'
$env:MYSQL_USER='root'
$env:MYSQL_PASSWORD='YOUR_LOCAL_PASSWORD'
.\.venv\Scripts\python.exe python\02_data_cleaning.py
.\.venv\Scripts\python.exe python\03_etl_pipeline.py
.\.venv\Scripts\python.exe python\05_validation.py
.\.venv\Scripts\python.exe python\06_export_queries.py
.\.venv\Scripts\python.exe python\04_data_visualization.py
```

The ETL replaces project table contents in a transaction. Run only against the dedicated project database. Review `results/mysql_validation.csv` and `results/mysql_queries/` after execution. Existing charts and offline validation were produced from the supplied CSV and transformed table records, not a live MySQL server. Capture Workbench screenshots after successful execution. No query speed claim is made.

## Web interface

Install Python and Node.js (18+). On Windows run `start.bat` from the project folder, then open http://127.0.0.1:5000. Offline mode works without MySQL. For live mode, first create the schema using `sql/01_create_database.sql` (destructive reset), set MYSQL_HOST, MYSQL_PORT, MYSQL_USER and MYSQL_PASSWORD in the terminal, then launch the app from that terminal. Use the ETL page to load the existing dataset. Business queries require live MySQL. The OLAP builder uses pandas aggregation over the selected source, including live warehouse rows; the original SQL OLAP scripts remain available for SQL demonstrations. CSV export is available for tabular results. The application is local-only and has no authentication; do not expose it publicly. The ETL button replaces existing project table rows. The web interface does not include arbitrary SQL execution, CSV uploads or PDF export.
