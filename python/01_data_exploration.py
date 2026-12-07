"""Profile a Sample Superstore CSV without modifying it. Requires Python 3.10+."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import stdev

import numpy as np
import pandas as pd

from source_io import FIELDS, normalize, read_source


ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ("Ship Mode", "Segment", "Country", "City", "State", "Region", "Category", "Sub-Category")
LOOKUPS = (
    ("Row ID", tuple(name for name in FIELDS if name != "Row ID")),
    ("Customer ID", ("Customer Name", "Segment")),
    ("Product ID", ("Product Name", "Category", "Sub-Category")),
    ("Order ID", ("Order Date", "Customer ID")),
    ("Sub-Category", ("Category",)),
)
MEASURES = ("Sales", "Quantity", "Discount", "Profit")
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)
OUTPUTS = ("profile.json", "data_dictionary.csv", "numeric_statistics.csv",
           "categorical_frequencies.csv", "issues.csv", "findings.md", "structure.txt")


def as_number(value):
    if not NUMBER.fullmatch(value.strip()):
        return None
    try:
        result = Decimal(value.strip())
        return result if result.is_finite() else None
    except InvalidOperation:
        return None


def as_date(value, formats):
    for fmt in formats:
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def quantile(ordered, fraction):
    position = Decimal(len(ordered) - 1) * Decimal(fraction)
    left = int(position)
    right = min(left + 1, len(ordered) - 1)
    return ordered[left] + (position - left) * (ordered[right] - ordered[left])


def csv_output(folder, name, fields, rows):
    with (folder / name).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def profile(path, folder, encoding, date_format):
    rows, names, headers, encoding, digest = read_source(path, encoding)
    if any((folder / name).resolve() == path.resolve() for name in OUTPUTS):
        raise ValueError("Choose an output folder that will preserve the input file.")
    n = len(rows)
    formats = [date_format] if date_format else ["%m/%d/%Y", "%Y-%m-%d"]
    issues = []

    def flag(check, field, value, detail, record=None):
        issues.append({"check": check, "field": field, "data_record": record,
                       "value": value, "detail": detail})

    dictionary = []
    frequencies = []
    numeric = {}
    dates = {}
    blank_counts = {}
    categorical_levels = {}
    date_evidence = {}
    for index, name in enumerate(names):
        logical_type, role, description = FIELDS.get(name, ("text", "extra source column", "Unspecified in project brief."))
        values = [r[name] for r in rows]
        counts = Counter(v for v in values if v.strip())
        blanks = n - sum(counts.values())
        blank_counts[name] = blanks
        parsed = sum(counts.values())
        observations = []
        for i, value in enumerate(values, 1):
            if not value.strip():
                flag("missing_blank", name, value, "Empty or whitespace-only field.", i)
            elif value.strip().casefold() in {"null", "none", "nan", "n/a", "na", "unknown", "?"}:
                flag("possible_missing_marker", name, value, "Review meaning before treating this literal as missing.", i)
            if value and (value != value.strip() or "\u00a0" in value):
                flag("whitespace", name, value, "Outer whitespace or nonbreaking space.", i)
        if logical_type in {"integer", "decimal"}:
            numeric[name] = []
            for i, value in enumerate(values, 1):
                number = as_number(value)
                if number is not None and (logical_type != "integer" or number == number.to_integral_value()):
                    numeric[name].append((i, number))
                elif value.strip():
                    flag("invalid_number", name, value, f"Expected a finite {logical_type}.", i)
            parsed = len(numeric[name])
            observations.append(f"{parsed} valid {logical_type} values")
        elif logical_type == "date":
            dates[name] = [as_date(v, formats) for v in values]
            parsed = sum(x is not None for x in dates[name])
            evidence = Counter()
            for i, (original, parsed_date) in enumerate(zip(values, dates[name]), 1):
                if original.strip() and parsed_date is None:
                    flag("invalid_date", name, original, "Value did not match the configured date format.", i)
                if "/" in original:
                    us, international = as_date(original, ["%m/%d/%Y"]), as_date(original, ["%d/%m/%Y"])
                    if us is not None and international is None:
                        evidence["month_first_only_rows"] += 1
                    elif international is not None and us is None:
                        evidence["day_first_only_rows"] += 1
                    elif us is not None and international is not None and us != international:
                        evidence["ambiguous_day_month_rows"] += 1
            date_evidence[name] = {key: evidence[key] for key in
                                   ("month_first_only_rows", "day_first_only_rows", "ambiguous_day_month_rows")}
            observations.append(f"{parsed} valid dates")
        if name in CATEGORIES:
            categorical_levels[name] = len(counts)
            frequencies.extend({"field": name, "value": v, "rows": c, "percent_of_all_rows": round(100*c/n, 4)}
                               for v, c in sorted(counts.items(), key=lambda p: (-p[1], p[0])))
        if logical_type == "text":
            variants = defaultdict(set)
            for v in counts:
                variants[normalize(v)].add(v)
            for key, labels in variants.items():
                if len(labels) > 1:
                    flag("spelling_variant", name, key, json.dumps(sorted(labels), ensure_ascii=False))
        if not counts:
            observed = "empty"
        elif logical_type == "text":
            observed = "text (lexical)"
        elif parsed == sum(counts.values()):
            observed = logical_type
        else:
            observed = f"{logical_type} with unparsed values" if parsed else "unparsed text"
        dictionary.append({"source_header": headers[index], "field": name, "logical_type": logical_type,
                           "observed_type": observed, "role": role, "description": description,
                           "rows": n, "blank_rows": blanks, "nonblank_rows": n - blanks,
                           "distinct_nonblank_raw_values": len(counts), "valid_nonblank_rows": parsed,
                           "example_raw_value": next(iter(counts), ""), "notes": ", ".join(observations)})

    stats = []
    totals = {}
    for name in MEASURES:
        numbered = numeric[name]
        ordered = sorted(value for _, value in numbered)
        record = {"field": name, "valid_rows": len(ordered)}
        if ordered:
            q1, q3 = quantile(ordered, ".25"), quantile(ordered, ".75")
            width = Decimal("1.5") * (q3 - q1)
            lower, upper = q1 - width, q3 + width
            outliers = [(i, v) for i, v in numbered if v < lower or v > upper]
            total = sum(ordered)
            if name != "Discount":
                totals[name] = str(total)
            record.update(minimum=ordered[0], q1=q1, median=quantile(ordered, ".5"), q3=q3, maximum=ordered[-1],
                          mean=total / len(ordered), sample_sd=stdev(ordered) if len(ordered) > 1 else "",
                          total=totals.get(name, ""), lower_fence=lower, upper_fence=upper,
                          max_decimal_places=max(max(0, -v.as_tuple().exponent) for v in ordered),
                          potential_outlier_rows=len(outliers), negative_rows=sum(v < 0 for v in ordered))
            for i, v in outliers:
                flag("iqr_outlier", name, str(v), "Outside the 1.5-IQR fences. Review without automatic exclusion.", i)
        stats.append(record)

    for name in ("Quantity", "Discount", "Sales", "Row ID"):
        for i, number in numeric[name]:
            if ((name in {"Row ID", "Quantity"} and number <= 0) or (name == "Discount" and not 0 <= number <= 1)
                    or (name == "Sales" and number < 0)):
                flag("domain_review", name, str(number), "Outside the expected business range. Investigate.", i)

    date_ranges = {}
    for name, values in dates.items():
        valid = [v for v in values if v is not None]
        date_ranges[name] = {"min": str(min(valid)) if valid else None, "max": str(max(valid)) if valid else None,
                             "valid_rows": len(valid), **date_evidence[name]}
    days = []
    for i, (order, ship) in enumerate(zip(dates["Order Date"], dates["Ship Date"]), 1):
        if order is not None and ship is not None:
            duration = (ship - order).days
            days.append(duration)
            if duration < 0:
                flag("ship_before_order", "Ship Date", str(ship), f"Order date {order}.", i)

    distinct = {}
    # Values in a source row are raw decoded fields. Exact duplicate comparisons
    # include any additional columns and preserve differences in whitespace.
    dimension_keys = {
        "all_fields": tuple(names), "all_except_row_id": tuple(x for x in names if x != "Row ID"),
        "order_product": ("Order ID", "Product ID"), "geography": ("Country", "Region", "State", "City", "Postal Code"),
    }
    for label, columns in dimension_keys.items():
        seen = {}
        repeated_keys = set()
        for i, row in enumerate(rows, 1):
            key = tuple(row[col] for col in columns)
            if key in seen:
                repeated_keys.add(key)
                if label in {"all_fields", "all_except_row_id"}:
                    flag("exact_duplicate" if label == "all_fields" else "matching_non_id_fields", "Row ID",
                         row["Row ID"], f"Matches data record {seen[key]} across the selected fields.", i)
            else:
                seen[key] = i
        distinct[label] = {"distinct_tuples": len(seen), "repeated_tuples": len(repeated_keys),
                           "extra_occurrences": n - len(seen)}

    lookups = {}
    for key_name, attrs in LOOKUPS:
        groups = defaultdict(set)
        counts = Counter()
        for row in rows:
            key = row[key_name].strip()
            if key_name == "Row ID":
                value = as_number(key)
                if value is not None and value == value.to_integral_value():
                    key = str(int(value))
            if not key:
                continue
            counts[key] += 1
            groups[key].add(tuple(row[a] for a in attrs))
        conflicts = {k: labels for k, labels in groups.items() if len(labels) > 1}
        for k, labels in conflicts.items():
            flag("identifier_variants", key_name, k, json.dumps({"attributes": attrs, "variants": sorted(labels)}, ensure_ascii=False))
        lookups[key_name] = {"attributes_tested": attrs, "distinct_nonblank_keys": len(counts),
                             "repeated_keys": sum(c > 1 for c in counts.values()),
                             "keys_with_multiple_attribute_sets": len(conflicts)}

    postals = [r["Postal Code"].strip() for r in rows if r["Postal Code"].strip()]
    for i, row in enumerate(rows, 1):
        code = row["Postal Code"].strip()
        if normalize(row["Country"]) in {"united states", "usa", "us", "united states of america"} and code and not re.fullmatch(r"[0-9]{5}(-[0-9]{4})?", code):
            flag("us_postal_format", "Postal Code", code, "Expected five digits or ZIP+4. Keep the original token.", i)
    row_id_valid = len(numeric["Row ID"]) == n
    frame = pd.DataFrame.from_records(rows, columns=names).astype("string")
    order_ids = frame["Order ID"].str.strip()
    line_counts = order_ids[order_ids.ne("")].value_counts().to_numpy(dtype=np.int64)
    order_sizes = {"single_line_orders": int(np.count_nonzero(line_counts == 1)),
                   "multi_line_orders": int(np.count_nonzero(line_counts > 1)),
                   "median_lines_per_order": float(np.median(line_counts)) if len(line_counts) else None,
                   "max_lines_per_order": int(np.max(line_counts)) if len(line_counts) else None}
    product_fields = ["Product ID", "Product Name", "Category", "Sub-Category"]
    lookups["Product ID"]["distinct_raw_product_tuples"] = len(frame[product_fields].drop_duplicates())
    summary = {
        "source": path.name, "sha256": digest, "decoding_used": encoding, "date_formats_used": formats,
        "rows": n, "columns": len(names), "expected_shape_from_brief": [9994, 21],
        "libraries": {"pandas": pd.__version__, "numpy": np.__version__},
        "matches_expected_shape": n == 9994 and len(names) == 21, "headers_in_file_order": headers,
        "extra_headers": [h for h in names if h not in FIELDS], "blank_counts": blank_counts,
        "date_ranges": date_ranges, "duration_days": {"valid_pairs": len(days), "min": min(days, default=None),
                                                       "max": max(days, default=None), "negative_pairs": sum(d < 0 for d in days)},
        "categorical_levels": categorical_levels, "natural_key_checks": lookups, "tuple_checks": distinct,
        "order_line_distribution": order_sizes,
        "max_decimal_places": {row["field"]: row.get("max_decimal_places") for row in stats},
        "row_id_confirms_candidate_grain": bool(n and row_id_valid and lookups["Row ID"]["distinct_nonblank_keys"] == n),
        "postal_nonblank_length_frequencies": dict(sorted(Counter(map(len, postals)).items())),
        "postal_values_starting_with_zero_rows": sum(v.startswith("0") for v in postals),
        "additive_totals_over_valid_values": totals, "issue_counts": dict(sorted(Counter(i["check"] for i in issues).items())),
    }
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "structure.txt").open("w", encoding="utf-8") as stream:
        stream.write("Decoded CSV structure, preserving source tokens as pandas strings.\n\n")
        frame.info(buf=stream, verbose=True, show_counts=True, memory_usage="deep")
        stream.write("\nFirst five records\n\n")
        stream.write(frame.head().to_string(index=False) + "\n")
    (folder / "profile.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    csv_output(folder, "data_dictionary.csv", dictionary[0].keys(), dictionary)
    csv_output(folder, "numeric_statistics.csv", ("field", "valid_rows", "minimum", "q1", "median", "q3", "maximum",
               "mean", "sample_sd", "total", "max_decimal_places", "lower_fence", "upper_fence", "potential_outlier_rows", "negative_rows"), stats)
    csv_output(folder, "categorical_frequencies.csv", ("field", "value", "rows", "percent_of_all_rows"), frequencies)
    csv_output(folder, "issues.csv", ("check", "field", "data_record", "value", "detail"), issues)
    (folder / "findings.md").write_text(report(summary, stats), encoding="utf-8")
    return summary


def report(p, stats):
    tuples = p["tuple_checks"]
    keys = p["natural_key_checks"]
    checks = p["issue_counts"]
    missing = ", ".join(f"{name} ({count:,})" for name, count in p["blank_counts"].items() if count)
    ranges = p["date_ranges"]
    duration = p["duration_days"]
    order_sizes = p["order_line_distribution"]
    grain = ("Each parsed Row ID identifies one source sales line." if p["row_id_confirms_candidate_grain"] else
             "Row ID alone has insufficient evidence to identify one source sales line. Review its quality before loading.")
    lines = [
        "# Sample Superstore source profile", "",
        f"{p['source']} contains **{p['rows']:,} records and {p['columns']} columns**. "
        f"The brief expects 9,994 records and 21 columns. "
        f"The observed shape {'matches' if p['matches_expected_shape'] else 'differs from'} that expectation.", "",
        f"SHA-256 `{p['sha256']}`. Decoding used `{p['decoding_used']}`. "
        "CSV fields were read as text before analytical type checks. The data dictionary lists the original headers, "
        "logical and observed types, descriptions, completeness, cardinalities and examples. "
        "`structure.txt` displays the pandas DataFrame structure and the first five records.", "",
        "## Coverage and grain", "",
    ]
    for name, span in ranges.items():
        lines.append(f"- **{name}** spans {span['min']} through {span['max']} across {span['valid_rows']:,} parsed rows. "
                     f"Among slash-formatted values, {span['month_first_only_rows']:,} uniquely support month-first "
                     f"and {span['day_first_only_rows']:,} uniquely support day-first parsing.")
    lines += [
        f"- The parser used {', '.join(p['date_formats_used'])}. Day/month reversal would produce a different "
        f"valid date for {ranges['Order Date']['ambiguous_day_month_rows']:,} order dates and "
        f"{ranges['Ship Date']['ambiguous_day_month_rows']:,} ship dates.",
        f"- Among {duration['valid_pairs']:,} parsed date pairs, elapsed time ranges from {duration['min']} "
        f"to {duration['max']} days. {duration['negative_pairs']:,} ship dates precede their order date.",
        f"- {grain} The input contains {keys['Order ID']['distinct_nonblank_keys']:,} distinct nonblank order IDs. "
        f"There are {tuples['order_product']['repeated_tuples']:,} order/product pairs occurring on multiple records.",
        f"- {order_sizes['single_line_orders']:,} orders have one line and {order_sizes['multi_line_orders']:,} have multiple "
        f"lines. Median lines per order: {order_sizes['median_lines_per_order']}. Largest order: {order_sizes['max_lines_per_order']} lines.",
        f"- All fields match an earlier record on {tuples['all_fields']['extra_occurrences']:,} records. "
        f"Excluding Row ID yields {tuples['all_except_row_id']['extra_occurrences']:,} matching additional record(s). "
        "Identical business values may recur on legitimate order lines. Reconcile Row IDs before deduplication.",
        "", "## Source quality and dimension candidates", "",
        f"- Blank or whitespace-only cells total {sum(p['blank_counts'].values()):,}. "
        f"Fields with blanks: {missing or 'none'}. Potential missing literals flagged: {checks.get('possible_missing_marker', 0):,}.",
        f"- Detected {checks.get('invalid_number', 0):,} nonblank numeric parse failures, "
        f"{checks.get('invalid_date', 0):,} nonblank date parse failures and "
        f"{checks.get('domain_review', 0):,} numeric values outside the expected business ranges.",
        f"- {checks.get('spelling_variant', 0):,} sets of text values agree after case and whitespace normalization. "
        f"{checks.get('whitespace', 0):,} fields contain outer whitespace or nonbreaking spaces. Review the individual observations in `issues.csv`.",
    ]
    for name in ("Customer ID", "Product ID", "Sub-Category", "Order ID"):
        k = keys[name]
        lines.append(f"- **{name}** has {k['distinct_nonblank_keys']:,} distinct nonblank keys. "
                     f"{k['keys_with_multiple_attribute_sets']:,} map to multiple combinations of "
                     f"{', '.join(k['attributes_tested'])}.")
    lines.extend([
        f"- Product ID, product name, category and subcategory together identify "
        f"{keys['Product ID']['distinct_raw_product_tuples']:,} distinct source variants. "
        "Retain the description associated with each line when assigning product keys.",
        f"- The five geography fields form {tuples['geography']['distinct_tuples']:,} distinct raw combinations. "
        f"{p['postal_values_starting_with_zero_rows']:,} nonblank postal tokens begin with zero. "
        f"{checks.get('us_postal_format', 0):,} nonblank U.S. postal codes warrant format review.",
        "", "## Measures and potential outliers", "",
        "| Measure | Parsed rows | Minimum | Median | Maximum | Negative rows | Outside IQR fences |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for row in stats:
        lines.append("| " + " | ".join(str(row.get(name, "")) for name in
                     ("field", "valid_rows", "minimum", "median", "maximum", "negative_rows", "potential_outlier_rows")) + " |")
    totals = p["additive_totals_over_valid_values"]
    lines += [
        "", "Totals across valid numeric cells: " + ", ".join(f"{key} = {value}" for key, value in totals.items()) + ". "
        "Sales and profit are in source currency units. Quantity counts units. Discount is a line-level fraction.",
        "", "Maximum observed decimal places: " + ", ".join(f"{k} = {v}" for k, v in p["max_decimal_places"].items())
        + ". Select staging and fact types that retain this precision.",
        "", "The outlier screen uses linear-interpolated quartiles and strict 1.5-IQR fences. "
        "Extreme sales or negative profit can describe real transactions. The profile retains all records. "
        "`numeric_statistics.csv` includes means, sample standard deviations and the exact fences.", "",
        "## Categorical distributions", "",
        "| Attribute | Distinct nonblank labels |", "|---|---:|",
    ]
    lines.extend(f"| {name} | {c:,} |" for name, c in p["categorical_levels"].items())
    lines += ["", "`categorical_frequencies.csv` gives counts and percentages of all input records for each nonblank "
              "label. Data-record numbers in `issues.csv` start at one after the header. A record can appear in multiple checks.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/raw/Superstore.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results/phase1")
    parser.add_argument("--encoding", help="Explicit Python codec. Default: inspect BOM, try UTF-8, then Windows-1252.")
    parser.add_argument("--date-format", help="Explicit strptime format, e.g. %%d/%%m/%%Y. Default: US M/D/YYYY or ISO YYYY-MM-DD.")
    args = parser.parse_args()
    try:
        result = profile(args.input, args.output_dir, args.encoding, args.date_format)
    except (OSError, ValueError, LookupError, csv.Error, InvalidOperation) as exc:
        parser.exit(1, f"Profiling failed: {exc}\n")
    print(f"Profiled {result['rows']:,} rows and {result['columns']} columns. Results: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
