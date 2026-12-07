"""Shared source contract and lossless CSV extraction for Sample Superstore."""

import codecs
import csv
import hashlib
import io


# Logical type, business role, and source meaning. Dates and numbers are parsed
# separately from the original CSV strings so postal codes retain leading zeros.
FIELDS = {
    "Row ID": ("integer", "line identifier", "Source identifier for a sales line. Candidate fact grain."),
    "Order ID": ("text", "transaction identifier", "Business order identifier shared by its lines."),
    "Order Date": ("date", "order date role", "Calendar date on which the order was placed."),
    "Ship Date": ("date", "ship date role", "Calendar date on which the order shipped."),
    "Ship Mode": ("text", "ship mode attribute", "Shipping service selected for the line."),
    "Customer ID": ("text", "customer identifier", "Business identifier supplied for a customer."),
    "Customer Name": ("text", "customer attribute", "Customer name recorded on the order."),
    "Segment": ("text", "customer attribute", "Customer market segment recorded on the order."),
    "Country": ("text", "geography attribute", "Destination country."),
    "City": ("text", "geography attribute", "Destination city."),
    "State": ("text", "geography attribute", "Destination state."),
    "Postal Code": ("text", "geography identifier", "Destination postal code. Leading zeros are significant."),
    "Region": ("text", "geography attribute", "Reporting region of the destination."),
    "Product ID": ("text", "product identifier", "Source product identifier. Check its descriptive variants."),
    "Category": ("text", "product attribute", "Broad product grouping."),
    "Sub-Category": ("text", "product attribute", "Product grouping within its category."),
    "Product Name": ("text", "product attribute", "Product description recorded on the line."),
    "Sales": ("decimal", "additive measure", "Line sales amount in source currency units."),
    "Quantity": ("integer", "additive measure", "Number of units on the line."),
    "Discount": ("decimal", "nonadditive measure", "Line discount expressed as a fraction. Averaging requires a defined weighting."),
    "Profit": ("decimal", "additive measure", "Line profit in source currency units. Losses have negative values."),
}


def read_source(path, encoding):
    raw = path.read_bytes()
    if not encoding:
        if raw.startswith((codecs.BOM_UTF32_BE, codecs.BOM_UTF32_LE)):
            encoding = "utf-32"
        elif raw.startswith((codecs.BOM_UTF16_BE, codecs.BOM_UTF16_LE)):
            encoding = "utf-16"
        else:
            try:
                raw.decode("utf-8-sig")
                encoding = "utf-8-sig"
            except UnicodeDecodeError:
                encoding = "cp1252"
    reader = csv.reader(io.StringIO(raw.decode(encoding), newline=""), strict=True)
    headers = next(reader, [])
    canonical = {normalize(h): h for h in FIELDS}
    names = [canonical.get(normalize(h), h.strip()) for h in headers]
    if any(not name for name in names) or len(set(names)) != len(names):
        raise ValueError("Blank or overlapping column names after header normalization.")
    missing = [name for name in FIELDS if name not in names]
    if missing:
        raise ValueError("Missing required CSV headers: " + ", ".join(missing))
    rows = []
    for record_number, values in enumerate(reader, 1):
        if len(values) != len(names):
            raise ValueError(f"Data record {record_number} has {len(values)} fields. Expected {len(names)}.")
        rows.append(dict(zip(names, values)))
    return rows, names, headers, encoding, hashlib.sha256(raw).hexdigest()


def normalize(value):
    return " ".join(value.strip().split()).casefold()
