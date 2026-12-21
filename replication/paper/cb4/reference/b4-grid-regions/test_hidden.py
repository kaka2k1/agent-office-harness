import pytest

from gridmap import (count_regions, enclosed_cells, largest_region, neighbors, parse_grid,
                     reachable, shortest_path_len)

G1 = [
    "..#..",
    "..#..",
    "###..",
    "..#.#",
]


def test_parse_grid_basic():
    assert parse_grid("..#  \n#..\t\n") == ["..#", "#.."]
    assert parse_grid("\n\n.#.\n...\n\n") == [".#.", "..."]
    assert parse_grid("") == []
    assert parse_grid("\n\n") == []


def test_parse_grid_ragged():
    with pytest.raises(ValueError):
        parse_grid("...\n..")
    with pytest.raises(ValueError):
        parse_grid("...\n\n...")


def test_neighbors():
    g = ["...", ".#.", "..."]
    assert sorted(neighbors(g, (0, 0))) == [(0, 1), (1, 0)]
    assert sorted(neighbors(g, (0, 0), diagonal=True)) == [(0, 1), (1, 0)]
    assert sorted(neighbors(g, (0, 1), diagonal=True)) == [(0, 0), (0, 2), (1, 0), (1, 2)]
    assert sorted(neighbors(g, (0, 1))) == [(0, 0), (0, 2)]
    assert sorted(neighbors(["...", "...", "..."], (1, 1), diagonal=True)) == [
        (0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)]
    assert len(neighbors(["...", "...", "..."], (1, 1))) == 4


def test_non_wall_characters_are_floor():
    g = ["S.D", "#.#", "..E"]
    assert count_regions(g) == 1
    assert shortest_path_len(g, (0, 0), (2, 2)) == 4


def test_reachable():
    assert reachable(G1, (0, 0)) == {(0, 0), (0, 1), (1, 0), (1, 1)}
    assert len(reachable(G1, (0, 3))) == 7
    assert reachable(G1, (0, 2)) == set()
    with pytest.raises(ValueError):
        reachable(G1, (4, 0))
    with pytest.raises(ValueError):
        reachable(G1, (0, -1))


def test_count_and_largest_regions():
    assert count_regions(G1) == 3
    assert largest_region(G1) == 7
    assert count_regions(["###", "###"]) == 0
    assert largest_region(["###"]) == 0
    assert count_regions([]) == 0


def test_diagonal_connectivity_all_directions():
    for g in (["#.", ".#"], [".#", "#."]):
        assert count_regions(g) == 2
        assert count_regions(g, diagonal=True) == 1
    g = ["..#", "#.#", "#.."]
    assert count_regions(g, diagonal=True) == 1
    assert reachable(["#..", ".#.", "..#"], (0, 1), diagonal=True) == {(0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1)}


def test_shortest_path():
    assert shortest_path_len(G1, (0, 0), (1, 1)) == 2
    assert shortest_path_len(G1, (0, 4), (3, 3)) == 4
    assert shortest_path_len(G1, (0, 0), (3, 0)) is None
    assert shortest_path_len(G1, (0, 3), (3, 3)) == 3
    assert shortest_path_len(G1, (0, 0), (0, 2)) is None


def test_shortest_path_same_cell_and_errors():
    assert shortest_path_len(G1, (0, 0), (0, 0)) == 0
    assert shortest_path_len(G1, (0, 2), (0, 2)) is None
    with pytest.raises(ValueError):
        shortest_path_len(G1, (0, 0), (9, 9))
    with pytest.raises(ValueError):
        shortest_path_len(G1, (-1, 0), (0, 0))


def test_shortest_path_diagonal_counts_one_step():
    g = ["..", ".."]
    assert shortest_path_len(g, (0, 0), (1, 1)) == 2
    assert shortest_path_len(g, (0, 0), (1, 1), diagonal=True) == 1
    g = ["....", "....", "...."]
    assert shortest_path_len(g, (0, 0), (2, 3), diagonal=True) == 3
    assert shortest_path_len(g, (0, 0), (2, 3)) == 5


def test_enclosed_cells():
    g = [
        "#####.",
        "#..#..",
        "#..#.#",
        "#####.",
    ]
    assert enclosed_cells(g) == 4
    assert enclosed_cells(["...", "...", "..."]) == 0
    assert enclosed_cells([]) == 0


def test_enclosed_cells_right_edge_and_diagonal():
    g = [
        "####",
        "#..#",
        "#.##",
        "#..#",
        "###.",
    ]
    assert enclosed_cells(g) == 5
    assert enclosed_cells(g, diagonal=True) == 0
    g2 = ["####", "#.#.", "####"]
    assert enclosed_cells(g2) == 1
    assert enclosed_cells(["#.", "#."]) == 0
    assert enclosed_cells(["###", "#.#", "###"]) == 1
