"""Export lists of dicts as CSV text/files."""
import os


def quote(value):
    """CSV-quote one cell; None becomes an empty cell."""
    if value is None:
        return ""
    text = str(value)
    if any(ch in text for ch in ',"\n\r'):
        return '"' + text.replace('"', '""') + '"'
    return text


def columns_of(rows, columns=None):
    """Original keys that will be exported."""
    if columns is None:
        cols = []
        for row in rows:
            for key in row:
                if key not in cols:
                    cols.append(key)
        return cols
    columns = list(columns)
    if not columns:
        raise ValueError("columns must not be empty")
    if len(set(columns)) != len(columns):
        raise ValueError("duplicate columns")
    if rows:
        present = set()
        for row in rows:
            present.update(row)
        for c in columns:
            if c not in present:
                raise ValueError("unknown column: %r" % (c,))
    return columns


def _labels(cols, rename):
    rename = rename or {}
    labels = [rename.get(c, c) for c in cols]
    if len(set(labels)) != len(labels):
        raise ValueError("duplicate header labels")
    return labels


def to_csv(rows, columns=None, rename=None):
    if not rows and columns is None:
        return ""
    cols = columns_of(rows, columns)
    labels = _labels(cols, rename)
    lines = [",".join(quote(l) for l in labels)]
    for row in rows:
        lines.append(",".join(quote(row.get(c)) for c in cols))
    return "\n".join(lines) + "\n"


def write_csv(rows, path, columns=None, rename=None):
    """Write rows to path; returns the number of data rows."""
    text = to_csv(rows, columns, rename)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return len(rows)


def export_many(datasets, directory, columns=None, rename=None):
    """Write {name: rows} to directory/<name>.csv; returns paths sorted by name."""
    os.makedirs(directory, exist_ok=True)
    paths = []
    for name in sorted(datasets):
        path = os.path.join(directory, name + ".csv")
        write_csv(datasets[name], path,
                  (columns or {}).get(name), (rename or {}).get(name))
        paths.append(path)
    return paths
