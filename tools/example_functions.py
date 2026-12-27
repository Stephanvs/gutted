def functions(gut):
    """Print all function addresses and names as TSV."""
    import csv
    import sys

    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["address", "name"])
    cursor = None
    seen = set()
    while True:
        page = gut.list("functions", limit=10, after=cursor)["Table"]["table"]
        next_cursor = page["more"]
        if next_cursor in seen:
            raise RuntimeError(f"Function listing repeated a cursor: {next_cursor!r}")
        for row in page["rows"]:
            address, name = row["cells"]
            writer.writerow([address["text"], name["text"]])
        if next_cursor is None:
            break
        seen.add(next_cursor)
        cursor = next_cursor
