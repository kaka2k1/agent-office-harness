_SAFE = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@%+=:,./-")


def split_args(line):
    if not isinstance(line, str):
        raise ValueError("line must be str")
    tokens = []
    cur = []
    in_token = False
    i, n = 0, len(line)
    while i < n:
        c = line[i]
        if c in " \t\n":
            if in_token:
                tokens.append("".join(cur))
                cur, in_token = [], False
            i += 1
        elif c == "#" and not in_token:
            while i < n and line[i] != "\n":
                i += 1
        elif c == "\\":
            if i + 1 >= n:
                raise ValueError("trailing backslash")
            cur.append(line[i + 1])
            in_token = True
            i += 2
        elif c == "'":
            j = line.find("'", i + 1)
            if j < 0:
                raise ValueError("unterminated single quote")
            cur.append(line[i + 1:j])
            in_token = True
            i = j + 1
        elif c == '"':
            i += 1
            while True:
                if i >= n:
                    raise ValueError("unterminated double quote")
                d = line[i]
                if d == '"':
                    i += 1
                    break
                if d == "\\" and i + 1 < n and line[i + 1] in '"\\':
                    cur.append(line[i + 1])
                    i += 2
                else:
                    cur.append(d)
                    i += 1
            in_token = True
        else:
            cur.append(c)
            in_token = True
            i += 1
    if in_token:
        tokens.append("".join(cur))
    return tokens


def quote_arg(arg):
    if arg == "":
        return "''"
    if all(c in _SAFE for c in arg):
        return arg
    return "'" + arg.replace("'", "'\"'\"'") + "'"


def join_args(args):
    return " ".join(quote_arg(a) for a in args)
