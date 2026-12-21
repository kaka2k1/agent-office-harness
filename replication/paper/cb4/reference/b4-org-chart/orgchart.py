"""Org-chart helpers on a {employee: manager-or-None} mapping."""


def validate_chart(chart):
    for name, boss in chart.items():
        if boss is not None and boss not in chart:
            raise ValueError("unknown manager %r" % boss)
    for start in chart:
        seen = set()
        cur = start
        while cur is not None:
            if cur in seen:
                raise ValueError("management cycle at %r" % cur)
            seen.add(cur)
            cur = chart[cur]


def chain_of_command(chart, name):
    if name not in chart:
        raise KeyError(name)
    chain = [name]
    while chart[chain[-1]] is not None:
        chain.append(chart[chain[-1]])
    return chain


def depth(chart, name):
    return len(chain_of_command(chart, name)) - 1


def direct_reports(chart, name):
    if name not in chart:
        raise KeyError(name)
    return sorted(n for n, boss in chart.items() if boss == name)


def subtree_size(chart, name):
    return 1 + sum(subtree_size(chart, r) for r in direct_reports(chart, name))


def headcounts(chart):
    return {name: subtree_size(chart, name) - 1 for name in chart}


def common_manager(chart, a, b):
    chain_a = chain_of_command(chart, a)
    chain_b = chain_of_command(chart, b)
    ancestors_a = set(chain_a)
    for person in chain_b:
        if person in ancestors_a:
            return person
    return None


def path_between(chart, a, b):
    top = common_manager(chart, a, b)
    if top is None:
        return None
    up = chain_of_command(chart, a)
    up = up[:up.index(top) + 1]
    down = chain_of_command(chart, b)
    down = down[:down.index(top)]
    return up + list(reversed(down))


def levels(chart):
    by_depth = {}
    for name in chart:
        by_depth.setdefault(depth(chart, name), []).append(name)
    return [sorted(by_depth[d]) for d in range(len(by_depth))]
