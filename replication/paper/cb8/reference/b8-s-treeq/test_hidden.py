import pytest

from treeq import Tree

#          a
#        / | \
#       b  c  d
#      /|     |
#     e f     g
#     |       |
#     h       i
EDGES = [("a", "b"), ("a", "c"), ("d", "a"), ("b", "e"), ("f", "b"), ("e", "h"), ("g", "d"), ("i", "g")]


def tree():
    return Tree(EDGES, "a")


def test_basic_structure_children_sorted():
    t = tree()
    assert t.root == "a"
    assert t.nodes() == sorted("abcdefghi")
    assert t.children("a") == ["b", "c", "d"]
    assert t.children("b") == ["e", "f"]
    assert t.children("h") == []
    assert t.parent("a") is None and t.parent("h") == "e"
    assert [t.depth(x) for x in "abcdefghi"] == [0, 1, 1, 1, 2, 2, 2, 3, 3]
    assert t.subtree_size("a") == 9 and t.subtree_size("b") == 4 and t.subtree_size("h") == 1


def test_root_choice_changes_orientation():
    t = Tree(EDGES, "h")
    assert t.root == "h"
    assert t.parent("h") is None and t.parent("e") == "h" and t.parent("a") == "b"
    assert t.depth("i") == 6
    assert t.children("b") == ["a", "f"]
    assert t.subtree_size("a") == 5


def test_lca():
    t = tree()
    assert t.lca("h", "f") == "b"
    assert t.lca("h", "i") == "a"
    assert t.lca("e", "h") == "e"       # one is an ancestor of the other
    assert t.lca("h", "e") == "e"
    assert t.lca("g", "g") == "g"
    assert t.lca("a", "i") == "a"
    assert t.lca("c", "c") == "c"


def test_distance_and_path():
    t = tree()
    assert t.distance("h", "i") == 6
    assert t.distance("e", "f") == 2
    assert t.distance("a", "a") == 0
    assert t.distance("h", "e") == 1
    assert t.path("h", "i") == ["h", "e", "b", "a", "d", "g", "i"]
    assert t.path("i", "h") == ["i", "g", "d", "a", "b", "e", "h"]
    assert t.path("e", "f") == ["e", "b", "f"]
    assert t.path("c", "c") == ["c"]
    assert t.path("a", "h") == ["a", "b", "e", "h"]
    assert t.path("h", "a") == ["h", "e", "b", "a"]


def test_kth_ancestor():
    t = tree()
    assert t.kth_ancestor("h", 0) == "h"
    assert t.kth_ancestor("h", 1) == "e"
    assert t.kth_ancestor("h", 3) == "a"
    assert t.kth_ancestor("h", 4) is None
    assert t.kth_ancestor("a", 1) is None
    assert t.kth_ancestor("a", 0) == "a"
    with pytest.raises(ValueError):
        t.kth_ancestor("h", -1)


def test_is_ancestor_node_is_its_own_ancestor():
    t = tree()
    assert t.is_ancestor("a", "h") is True
    assert t.is_ancestor("b", "b") is True
    assert t.is_ancestor("h", "a") is False
    assert t.is_ancestor("c", "e") is False
    assert t.is_ancestor("d", "i") is True


def test_diameter():
    assert tree().diameter() == 6
    assert Tree([], "solo").diameter() == 0
    assert Tree([(1, 2)], 1).diameter() == 1
    assert Tree([(0, 1), (0, 2), (0, 3)], 0).diameter() == 2
    # diameter does not depend on the root, even if the root is a leaf
    assert Tree(EDGES, "h").diameter() == 6


def test_single_node_and_int_nodes():
    t = Tree([], 7)
    assert t.nodes() == [7] and t.parent(7) is None and t.depth(7) == 0
    assert t.lca(7, 7) == 7 and t.path(7, 7) == [7] and t.subtree_size(7) == 1
    t2 = Tree([(10, 2), (2, 33)], 10)
    assert t2.path(33, 10) == [33, 2, 10]
    assert t2.nodes() == [2, 10, 33]


def test_path_graph_deep():
    n = 3000
    t = Tree([(i, i + 1) for i in range(n)], 0)
    assert t.depth(n) == n
    assert t.lca(n, n - 5) == n - 5
    assert t.distance(0, n) == n
    assert t.kth_ancestor(n, n) == 0
    assert t.subtree_size(0) == n + 1
    assert len(t.path(n, 0)) == n + 1
    assert t.diameter() == n


def test_unknown_node_raises_key_error():
    t = tree()
    for call in (lambda: t.parent("z"), lambda: t.children("z"), lambda: t.depth("z"), lambda: t.lca("a", "z"),
                 lambda: t.lca("z", "a"), lambda: t.distance("z", "a"), lambda: t.path("a", "z"),
                 lambda: t.kth_ancestor("z", 1), lambda: t.is_ancestor("z", "a"), lambda: t.subtree_size("z")):
        with pytest.raises(KeyError):
            call()


@pytest.mark.parametrize("edges,root", [
    ([("a", "b"), ("b", "c"), ("c", "a")], "a"),            # cycle
    ([("a", "b"), ("c", "d")], "a"),                         # disconnected forest
    ([("a", "b"), ("b", "a")], "a"),                         # duplicate edge (reversed)
    ([("a", "b"), ("a", "b")], "a"),                         # duplicate edge
    ([("a", "a")], "a"),                                     # self loop
    ([("a", "b"), ("b", "c")], "x"),                         # root not connected to the rest
    ([("a", "b"), ("b", "c"), ("c", "d"), ("d", "b")], "a"),  # cycle plus tail
])
def test_invalid_trees(edges, root):
    with pytest.raises(ValueError):
        Tree(edges, root)
