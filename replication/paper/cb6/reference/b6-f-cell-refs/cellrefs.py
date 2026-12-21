"""Tham chieu o bang tinh kieu A1: cot chu cai (A..ZZZ), hang so (>= 1); '$' danh dau tuyet doi."""
import re

MAX_COL = 18278
_REF = re.compile(r"^(\$?)([A-Z]{1,3})(\$?)([1-9][0-9]*)$")
_TOKEN = re.compile(r"(?<![A-Za-z0-9_$])(\$?[A-Z]{1,3}\$?[1-9][0-9]*)(?::(\$?[A-Z]{1,3}\$?[1-9][0-9]*))?(?![A-Za-z0-9_(])")


def col_to_index(col):
    """'A' -> 1, 'Z' -> 26, 'AA' -> 27. Khong phai 1-3 chu hoa -> ValueError."""
    if not re.fullmatch(r"[A-Z]{1,3}", col):
        raise ValueError("bad column %r" % (col,))
    n = 0
    for ch in col:
        n = n * 26 + ord(ch) - 64
    return n


def index_to_col(i):
    if not 1 <= i <= MAX_COL:
        raise ValueError("bad column index %r" % (i,))
    out = ""
    while i:
        i, r = divmod(i - 1, 26)
        out = chr(65 + r) + out
    return out


def parse_ref_abs(ref):
    """'$B12' -> (True, 'B', False, 12)."""
    m = _REF.match(ref)
    if not m:
        raise ValueError("bad ref %r" % (ref,))
    return m.group(1) == "$", m.group(2), m.group(3) == "$", int(m.group(4))


def parse_ref(ref):
    """'B12' / '$B$12' -> ('B', 12)."""
    _ca, col, _ra, row = parse_ref_abs(ref)
    return col, row


def format_ref(col, row, col_abs=False, row_abs=False):
    return "%s%s%s%d" % ("$" if col_abs else "", col, "$" if row_abs else "", row)


def shift_ref(ref, drow, dcol, max_col=None, max_row=None):
    """Dich phan tuong doi cua o theo (drow, dcol); ra ngoai bang -> '#REF!'."""
    col_abs, col, row_abs, row = parse_ref_abs(ref)
    ci = col_to_index(col) + (0 if col_abs else dcol)
    nr = row + (0 if row_abs else drow)
    if ci < 1 or ci > MAX_COL or nr < 1:
        return "#REF!"
    if (max_col is not None and ci > max_col) or (max_row is not None and nr > max_row):
        return "#REF!"
    return format_ref(index_to_col(ci), nr, col_abs, row_abs)


def expand_range(rng):
    """'A1:B2' -> ['A1', 'B1', 'A2', 'B2'] (theo hang); goc nguoc duoc chuan hoa; dau '$' bi bo."""
    a, b = rng.split(":")
    (c1, r1), (c2, r2) = parse_ref(a), parse_ref(b)
    i1, i2 = sorted((col_to_index(c1), col_to_index(c2)))
    lo, hi = sorted((r1, r2))
    return [format_ref(index_to_col(c), r) for r in range(lo, hi + 1) for c in range(i1, i2 + 1)]


def _outside_strings(formula):
    """Tach cong thuc thanh cac doan (la_chuoi, text); chuoi la \"...\" (chuoi chua dong den het cong thuc)."""
    parts = re.split(r'("[^"]*"?)', formula)
    return [(i % 2 == 1, p) for i, p in enumerate(parts)]


def shift_formula(formula, drow, dcol, max_col=None, max_row=None):
    """Dich moi tham chieu ngoai chuoi trong cong thuc; range co mot dau thanh '#REF!' thi ca range thanh '#REF!'."""
    def repl(m):
        first = shift_ref(m.group(1), drow, dcol, max_col, max_row)
        if m.group(2) is None:
            return first
        second = shift_ref(m.group(2), drow, dcol, max_col, max_row)
        return "#REF!" if "#REF!" in (first, second) else first + ":" + second
    return "".join(p if is_str else _TOKEN.sub(repl, p) for is_str, p in _outside_strings(formula))


def refs_in(formula):
    """List cac tham chieu (nguyen van, gom '$' va range) ngoai chuoi, theo thu tu xuat hien."""
    out = []
    for is_str, p in _outside_strings(formula):
        if not is_str:
            out.extend(m.group(0) for m in _TOKEN.finditer(p))
    return out


def fill_down(formula, n, max_col=None, max_row=None):
    """n cong thuc: dong i la shift_formula(formula, i, 0); n <= 0 -> []."""
    return [shift_formula(formula, i, 0, max_col, max_row) for i in range(max(n, 0))]


def fill_right(formula, n, max_col=None, max_row=None):
    """n cong thuc: cot i la shift_formula(formula, 0, i); n <= 0 -> []."""
    return [shift_formula(formula, 0, i, max_col, max_row) for i in range(max(n, 0))]
