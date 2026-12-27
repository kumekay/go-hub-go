"""Small reader and writer for KiCad S-expression files."""


class Q(str):
    """A quoted string. A plain str is a bare word."""


def parse(text):
    pos = 0
    n = len(text)

    def read():
        nonlocal pos
        while text[pos].isspace():
            pos += 1
        c = text[pos]
        if c == "(":
            pos += 1
            items = []
            while True:
                while text[pos].isspace():
                    pos += 1
                if text[pos] == ")":
                    pos += 1
                    return items
                items.append(read())
        if c == '"':
            pos += 1
            out = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    out.append(text[pos : pos + 2])
                    pos += 2
                else:
                    out.append(text[pos])
                    pos += 1
            pos += 1
            return Q("".join(out))
        start = pos
        while pos < n and not text[pos].isspace() and text[pos] not in "()":
            pos += 1
        return text[start:pos]

    return read()


def dump(node, depth=0):
    tab = "\t" * depth
    if not isinstance(node, list):
        return tab + atom(node)
    if all(not isinstance(x, list) for x in node):
        return tab + "(" + " ".join(atom(x) for x in node) + ")"
    head = []
    rest = list(node)
    while rest and not isinstance(rest[0], list):
        head.append(atom(rest.pop(0)))
    lines = [tab + "(" + " ".join(head)]
    for x in rest:
        lines.append(dump(x, depth + 1))
    lines.append(tab + ")")
    return "\n".join(lines)


def atom(x):
    if isinstance(x, Q):
        return '"' + x + '"'
    if isinstance(x, float):
        return ("%.4f" % x).rstrip("0").rstrip(".")
    return str(x)


def find(node, key):
    """All child lists of node that start with key."""
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def first(node, key):
    found = find(node, key)
    return found[0] if found else None
