"""RFC 3986 reference resolution and light normalisation."""
import re

_URL = re.compile(r"^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?", re.S)
_DEFAULT_PORTS = {"http": ":80", "https": ":443"}


def split_url(url):
    m = _URL.match(url)
    return (m.group(2), m.group(4), m.group(5), m.group(7), m.group(9))


def recompose(scheme, authority, path, query, fragment):
    out = ""
    if scheme is not None:
        out += scheme + ":"
    if authority is not None:
        out += "//" + authority
    out += path
    if query is not None:
        out += "?" + query
    if fragment is not None:
        out += "#" + fragment
    return out


def remove_dot_segments(path):
    out = []
    rest = path
    while rest:
        if rest.startswith("../"):
            rest = rest[3:]
        elif rest.startswith("./"):
            rest = rest[2:]
        elif rest.startswith("/./"):
            rest = rest[2:]
        elif rest == "/.":
            rest = "/"
        elif rest.startswith("/../"):
            rest = rest[3:]
            if out:
                out.pop()
        elif rest == "/..":
            rest = "/"
            if out:
                out.pop()
        elif rest in (".", ".."):
            rest = ""
        else:
            start = 1 if rest[0] == "/" else 0
            end = rest.find("/", start)
            if end == -1:
                end = len(rest)
            out.append(rest[:end])
            rest = rest[end:]
    return "".join(out)


def _merge(base_authority, base_path, ref_path):
    if base_authority is not None and base_path == "":
        return "/" + ref_path
    return base_path[:base_path.rfind("/") + 1] + ref_path


def resolve(base, ref):
    b_scheme, b_auth, b_path, b_query, _ = split_url(base)
    r_scheme, r_auth, r_path, r_query, r_frag = split_url(ref)
    if r_scheme is not None:
        return recompose(r_scheme, r_auth, remove_dot_segments(r_path), r_query, r_frag)
    if r_auth is not None:
        return recompose(b_scheme, r_auth, remove_dot_segments(r_path), r_query, r_frag)
    if r_path == "":
        query = r_query if r_query is not None else b_query
        return recompose(b_scheme, b_auth, b_path, query, r_frag)
    if r_path.startswith("/"):
        path = remove_dot_segments(r_path)
    else:
        path = remove_dot_segments(_merge(b_auth, b_path, r_path))
    return recompose(b_scheme, b_auth, path, r_query, r_frag)


def normalize(url):
    scheme, auth, path, query, frag = split_url(url)
    if scheme is not None:
        scheme = scheme.lower()
    if auth is not None:
        auth = auth.lower()
        suffix = _DEFAULT_PORTS.get(scheme)
        if suffix and auth.endswith(suffix):
            auth = auth[:-len(suffix)]
    path = remove_dot_segments(path)
    if auth is not None and path == "":
        path = "/"
    return recompose(scheme, auth, path, query, frag)
