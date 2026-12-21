import pytest

from mstforest import is_unique_mst, min_spanning_forest


def test_basic_triangle_plus_tail():
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b", 1), ("b", "c", 2), ("a", "c", 3), ("c", "d", 4)]
    r = min_spanning_forest(nodes, edges)
    assert r == {"edges": [("a", "b", 1), ("b", "c", 2), ("c", "d", 4)], "total": 7, "components": 1}


def test_edge_endpoints_normalised_and_sorted():
    r = min_spanning_forest(["a", "b", "c"], [("c", "b", 5), ("b", "a", 2)])
    assert r["edges"] == [("a", "b", 2), ("b", "c", 5)]
    assert r["total"] == 7


def test_tie_break_by_smaller_endpoints():
    # a triangle with all weights equal: pick (a,b) and (a,c)
    r = min_spanning_forest(["a", "b", "c"], [("b", "c", 1), ("a", "c", 1), ("a", "b", 1)])
    assert r["edges"] == [("a", "b", 1), ("a", "c", 1)]
    # equal weights, different endpoints: smaller min endpoint first, then smaller max endpoint
    r = min_spanning_forest([1, 2, 3, 4], [(3, 4, 7), (1, 4, 7), (2, 3, 7), (1, 2, 7)])
    assert r["edges"] == [(1, 2, 7), (1, 4, 7), (2, 3, 7)]


def test_forest_when_disconnected():
    nodes = ["a", "b", "c", "d", "e"]
    edges = [("a", "b", 3), ("c", "d", 1)]
    r = min_spanning_forest(nodes, edges)
    assert r["edges"] == [("c", "d", 1), ("a", "b", 3)]  # ordered by (weight, a, b)
    assert r["total"] == 4
    assert r["components"] == 3  # {a,b} {c,d} {e}


def test_isolated_nodes_and_no_edges():
    assert min_spanning_forest([], []) == {"edges": [], "total": 0, "components": 0}
    assert min_spanning_forest(["x", "y"], []) == {"edges": [], "total": 0, "components": 2}
    assert min_spanning_forest(["x", "x", "y"], []) == {"edges": [], "total": 0, "components": 2}


def test_self_loops_ignored_parallel_edges_lightest_wins():
    r = min_spanning_forest(["a", "b"], [("a", "a", -100), ("a", "b", 5), ("b", "a", 2), ("a", "b", 9)])
    assert r == {"edges": [("a", "b", 2)], "total": 2, "components": 1}


def test_negative_and_float_weights():
    r = min_spanning_forest(["a", "b", "c"], [("a", "b", -3), ("b", "c", 0.5), ("a", "c", -1.5)])
    assert r["edges"] == [("a", "b", -3), ("a", "c", -1.5)]
    assert r["total"] == pytest.approx(-4.5)


def test_unknown_node_raises_even_for_self_loop():
    with pytest.raises(ValueError):
        min_spanning_forest(["a", "b"], [("a", "z", 1)])
    with pytest.raises(ValueError):
        min_spanning_forest(["a", "b"], [("z", "z", 1)])


def test_larger_grid_total():
    n = 6
    nodes = [(r, c) for r in range(n) for c in range(n)]
    edges = []
    for r in range(n):
        for c in range(n):
            if c + 1 < n:
                edges.append(((r, c), (r, c + 1), 1 + (r + c) % 3))
            if r + 1 < n:
                edges.append(((r, c), (r + 1, c), 2 + (r * c) % 2))
    res = min_spanning_forest(nodes, edges)
    assert len(res["edges"]) == n * n - 1
    assert res["components"] == 1
    assert res["total"] == sum(w for _, _, w in res["edges"])
    assert res["total"] == 60


def test_unique_mst_true_cases():
    assert is_unique_mst(["a", "b", "c"], [("a", "b", 1), ("b", "c", 2), ("a", "c", 3)]) is True
    assert is_unique_mst(["a", "b"], []) is True
    assert is_unique_mst([], []) is True
    assert is_unique_mst(["a", "b"], [("a", "b", 4)]) is True


def test_unique_mst_false_on_equal_triangle():
    assert is_unique_mst(["a", "b", "c"], [("a", "b", 1), ("b", "c", 1), ("a", "c", 1)]) is False
    assert is_unique_mst(["a", "b", "c"], [("a", "b", 1), ("b", "c", 2), ("a", "c", 2)]) is False


def test_unique_mst_non_tree_edge_equal_to_path_max_not_path_end():
    # a-b 1, b-c 5, c-d 1 ; extra a-d 5 ties with the heaviest edge on the path a-b-c-d
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b", 1), ("b", "c", 5), ("c", "d", 1), ("a", "d", 5)]
    assert is_unique_mst(nodes, edges) is False
    # same but extra edge a-d 6 is strictly heavier than every path edge
    assert is_unique_mst(nodes, [("a", "b", 1), ("b", "c", 5), ("c", "d", 1), ("a", "d", 6)]) is True
    # a-d 3 is lighter than the path maximum 5: then the MST changes (still unique, with edge a-d instead of b-c)
    assert is_unique_mst(nodes, [("a", "b", 1), ("b", "c", 5), ("c", "d", 1), ("a", "d", 3)]) is True


def test_unique_mst_forest_and_loops():
    nodes = ["a", "b", "c", "d", "e"]
    # two components, each has a unique tree; the self loop never matters
    edges = [("a", "b", 1), ("c", "d", 2), ("c", "c", 2), ("e", "e", 0)]
    assert is_unique_mst(nodes, edges) is True
    # a duplicated parallel edge of equal weight gives two different trees
    assert is_unique_mst(nodes, edges + [("d", "c", 2)]) is False
    # parallel edge with larger weight is fine
    assert is_unique_mst(nodes, edges + [("d", "c", 3)]) is True
