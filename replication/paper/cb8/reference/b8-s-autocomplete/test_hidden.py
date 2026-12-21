import pytest

from autocomplete import Autocomplete


def build():
    ac = Autocomplete()
    for w, wt in [("car", 5), ("card", 3), ("care", 3), ("careful", 1), ("cat", 10), ("dog", 2), ("Do", 2)]:
        ac.add(w, wt)
    return ac


def test_suggest_order_weight_then_alpha():
    ac = build()
    assert ac.suggest("ca") == ["cat", "car", "card", "care", "careful"]
    assert ac.suggest("car", 2) == ["car", "card"]
    assert ac.suggest("care") == ["care", "careful"]


def test_prefix_itself_is_a_candidate_and_empty_prefix_lists_all():
    ac = build()
    assert ac.suggest("dog") == ["dog"]
    assert ac.suggest("") == ["cat", "car", "card", "care", "do"]
    assert ac.suggest("", 100) == ["cat", "car", "card", "care", "do", "dog", "careful"]
    assert ac.suggest("zzz") == []


def test_case_insensitive_and_lowercased_output():
    ac = Autocomplete()
    ac.add("Apple", 2)
    ac.add("APPLY")
    ac.add("apple")  # same word as "Apple"
    assert len(ac) == 2
    assert ac.suggest("AP") == ["apple", "apply"]
    assert "APPLE" in ac and "appl" not in ac and "" not in ac


def test_add_existing_accumulates_weight():
    ac = Autocomplete()
    ac.add("alpha", 2)
    ac.add("beta", 3)
    ac.add("alpha", 2)
    assert len(ac) == 2
    assert ac.weight("alpha") == 4
    assert ac.suggest("") == ["alpha", "beta"]
    ac.add("beta", 1)
    assert ac.suggest("") == ["alpha", "beta"]  # 4 vs 4 -> alphabetical
    ac.add("beta")
    assert ac.suggest("") == ["beta", "alpha"]


def test_k_edge_cases():
    ac = build()
    assert ac.suggest("c", 0) == []
    assert ac.suggest("c", 1) == ["cat"]
    with pytest.raises(ValueError):
        ac.suggest("c", -1)


def test_remove_keeps_longer_words_and_reports_presence():
    ac = build()
    assert ac.remove("car") is True
    assert "car" not in ac and "card" in ac
    assert len(ac) == 6
    assert ac.suggest("car") == ["card", "care", "careful"]
    assert ac.remove("car") is False
    assert ac.remove("carp") is False
    assert ac.remove("ca") is False  # a prefix that is not a word
    assert ac.remove("CAREFUL") is True
    assert ac.suggest("care") == ["care"]
    assert ac.remove("zebra") is False


def test_remove_everything_then_reuse():
    ac = Autocomplete()
    ac.add("x")
    assert ac.remove("x")
    assert len(ac) == 0 and ac.suggest("") == [] and ac.suggest("x") == []
    ac.add("x", 7)
    assert ac.suggest("x") == ["x"] and ac.weight("x") == 7


def test_record_selection_bumps_weight():
    ac = build()
    assert ac.suggest("car", 1) == ["car"]
    for _ in range(3):
        ac.record_selection("care")
    assert ac.weight("care") == 6
    assert ac.suggest("car", 2) == ["care", "car"]
    with pytest.raises(KeyError):
        ac.record_selection("ca")
    with pytest.raises(KeyError):
        ac.record_selection("nothing")
    with pytest.raises(KeyError):
        ac.weight("nothing")


def test_common_prefix():
    ac = Autocomplete()
    for w in ["interview", "internal", "internet", "intern"]:
        ac.add(w)
    assert ac.common_prefix("in") == "inter"
    assert ac.common_prefix("inter") == "inter"
    assert ac.common_prefix("intern") == "intern"   # "intern" is itself a word
    assert ac.common_prefix("interne") == "internet"
    assert ac.common_prefix("INTERV") == "interview"
    assert ac.common_prefix("x") is None
    assert ac.common_prefix("") == "inter"
    assert Autocomplete().common_prefix("") is None


@pytest.mark.parametrize("bad", ["", None, 5, b"x"])
def test_add_invalid_word(bad):
    with pytest.raises(ValueError):
        Autocomplete().add(bad)


@pytest.mark.parametrize("w", [0, -1, 1.5, "2", True, None])
def test_add_invalid_weight(w):
    ac = Autocomplete()
    with pytest.raises(ValueError):
        ac.add("word", w)
    assert len(ac) == 0
