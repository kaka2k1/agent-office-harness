import json


def encode(record):
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def line_size(record):
    return len(encode(record).encode("utf-8")) + 1


def make_batches(records, max_bytes, max_records=None):
    if max_bytes < 1:
        raise ValueError("max_bytes must be >= 1")
    if max_records is not None and max_records < 1:
        raise ValueError("max_records must be >= 1")
    batches = []
    cur = []
    cur_size = 0
    for i, rec in enumerate(records):
        size = line_size(rec)
        if size > max_bytes:
            raise ValueError("record %d too large: %d > %d" % (i, size, max_bytes))
        full = cur_size + size > max_bytes
        if max_records is not None and len(cur) >= max_records:
            full = True
        if cur and full:
            batches.append(cur)
            cur = []
            cur_size = 0
        cur.append(rec)
        cur_size += size
    if cur:
        batches.append(cur)
    return batches


def to_body(batch):
    return "".join(encode(r) + "\n" for r in batch).encode("utf-8")


def split_body(body):
    out = []
    for line in body.decode("utf-8").split("\n"):
        if line.strip():
            out.append(json.loads(line))
    return out
