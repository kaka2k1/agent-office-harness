import pytest

from orgchart import (chain_of_command, common_manager, depth, direct_reports, headcounts,
                      levels, path_between, subtree_size, validate_chart)

CHART = {
    "ceo": None,
    "cto": "ceo",
    "cfo": "ceo",
    "dev1": "cto",
    "dev2": "cto",
    "qa": "dev1",
    "acct": "cfo",
    "solo": None,
    "intern": "solo",
}


def test_validate_ok_and_errors():
    assert validate_chart(CHART) is None
    assert validate_chart({}) is None
    with pytest.raises(ValueError):
        validate_chart({"a": "ghost"})
    with pytest.raises(ValueError):
        validate_chart({"a": "b", "b": "a"})
    with pytest.raises(ValueError):
        validate_chart({"a": "a"})
    with pytest.raises(ValueError):
        validate_chart({"boss": None, "a": "b", "b": "c", "c": "a"})


def test_chain_of_command():
    assert chain_of_command(CHART, "qa") == ["qa", "dev1", "cto", "ceo"]
    assert chain_of_command(CHART, "ceo") == ["ceo"]
    with pytest.raises(KeyError):
        chain_of_command(CHART, "nobody")


def test_depth_root_is_zero():
    assert depth(CHART, "ceo") == 0
    assert depth(CHART, "solo") == 0
    assert depth(CHART, "cto") == 1
    assert depth(CHART, "qa") == 3
    with pytest.raises(KeyError):
        depth(CHART, "nobody")


def test_direct_reports_sorted():
    assert direct_reports(CHART, "ceo") == ["cfo", "cto"]
    assert direct_reports(CHART, "cto") == ["dev1", "dev2"]
    assert direct_reports(CHART, "qa") == []
    with pytest.raises(KeyError):
        direct_reports(CHART, "nobody")


def test_subtree_size_includes_self():
    assert subtree_size(CHART, "qa") == 1
    assert subtree_size(CHART, "cto") == 4
    assert subtree_size(CHART, "ceo") == 7
    assert subtree_size(CHART, "solo") == 2


def test_headcounts_exclude_self():
    h = headcounts(CHART)
    assert h["ceo"] == 6
    assert h["cto"] == 3
    assert h["qa"] == 0
    assert h["acct"] == 0
    assert h["solo"] == 1
    assert set(h) == set(CHART)
    assert headcounts({}) == {}


def test_common_manager_siblings_and_cousins():
    assert common_manager(CHART, "dev1", "dev2") == "cto"
    assert common_manager(CHART, "qa", "dev2") == "cto"
    assert common_manager(CHART, "qa", "acct") == "ceo"


def test_common_manager_self_counts_as_ancestor():
    assert common_manager(CHART, "cto", "qa") == "cto"
    assert common_manager(CHART, "qa", "cto") == "cto"
    assert common_manager(CHART, "ceo", "qa") == "ceo"
    assert common_manager(CHART, "qa", "qa") == "qa"
    assert common_manager(CHART, "dev1", "dev1") == "dev1"


def test_common_manager_different_trees():
    assert common_manager(CHART, "qa", "intern") is None
    assert common_manager(CHART, "ceo", "solo") is None
    with pytest.raises(KeyError):
        common_manager(CHART, "qa", "ghost")


def test_path_between():
    assert path_between(CHART, "qa", "dev2") == ["qa", "dev1", "cto", "dev2"]
    assert path_between(CHART, "qa", "acct") == ["qa", "dev1", "cto", "ceo", "cfo", "acct"]
    assert path_between(CHART, "cto", "qa") == ["cto", "dev1", "qa"]
    assert path_between(CHART, "qa", "cto") == ["qa", "dev1", "cto"]
    assert path_between(CHART, "qa", "qa") == ["qa"]
    assert path_between(CHART, "qa", "intern") is None


def test_levels():
    assert levels(CHART) == [["ceo", "solo"], ["cfo", "cto", "intern"], ["acct", "dev1", "dev2"], ["qa"]]
    assert levels({}) == []
    assert levels({"x": None}) == [["x"]]
