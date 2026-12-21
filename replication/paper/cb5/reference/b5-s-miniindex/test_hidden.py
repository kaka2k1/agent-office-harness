import pytest

from miniindex import Index, tokenize


def make():
    ix = Index()
    ix.add("d1", "The quick brown fox jumps over the lazy dog")
    ix.add("d2", "Quick red fox; contact: e-mail me at fox@example.com")
    ix.add("d3", "Brown bears and red foxes are not dogs")
    ix.add("d4", "")
    return ix


def test_tokenize():
    assert tokenize("Hello, World-42! x_y") == ["hello", "world", "42", "x", "y"]
    assert tokenize("") == []
    assert tokenize("  ---  ") == []


def test_single_term_case_insensitive_sorted():
    ix = make()
    assert ix.search("quick") == ["d1", "d2"]
    assert ix.search("QUICK") == ["d1", "d2"]
    assert ix.search("fox") == ["d1", "d2"]      # d3 has "foxes", not "fox"
    assert ix.search("nothing") == []


def test_implicit_and():
    ix = make()
    assert ix.search("quick fox") == ["d1", "d2"]
    assert ix.search("quick brown") == ["d1"]
    assert ix.search("brown red") == ["d3"]
    assert ix.search("  quick    lazy  ") == ["d1"]


def test_or_has_lower_precedence_than_and():
    ix = make()
    assert ix.search("lazy OR bears") == ["d1", "d3"]
    assert ix.search("quick red OR bears") == ["d2", "d3"]
    assert ix.search("lazy bears OR dogs") == ["d3"]
    assert ix.search("zzz OR yyy") == []


def test_lowercase_or_is_an_ordinary_term():
    ix = Index()
    ix.add("a", "this or that")
    ix.add("b", "this that")
    assert ix.search("this or that") == ["a"]
    assert ix.search("this OR that") == ["a", "b"]
    assert ix.search("or") == ["a"]


def test_negation():
    ix = make()
    assert ix.search("quick -red") == ["d1"]
    assert ix.search("-fox") == ["d3", "d4"]        # includes the empty document
    assert ix.search("brown -fox -bears") == []
    assert ix.search("-quick OR -brown") == ["d2", "d3", "d4"]
    assert ix.search("-zzz") == ["d1", "d2", "d3", "d4"]


def test_phrases():
    ix = make()
    assert ix.search('"quick brown"') == ["d1"]
    assert ix.search('"brown quick"') == []
    assert ix.search('"red fox"') == ["d2"]
    assert ix.search('fox -"red fox"') == ["d1"]
    assert ix.search('"fox over"') == []              # not adjacent
    assert ix.search('"over the lazy dog" fox') == ["d1"]
    assert ix.search('"FOX"') == ["d1", "d2"]        # one-word phrase


def test_multi_token_word_is_a_phrase():
    ix = make()
    assert ix.search("e-mail") == ["d2"]
    assert ix.search("mail-e") == []
    assert ix.search("fox@example.com") == ["d2"]
    assert ix.search("-e-mail") == ["d1", "d3", "d4"]


def test_query_errors():
    ix = make()
    for bad in ["", "   ", "OR", "a OR", "OR a", "a OR OR b", '"abc', 'a "b', "-", "!!!", '""', "a -"]:
        with pytest.raises(ValueError):
            ix.search(bad)
    with pytest.raises(ValueError):
        ix.search(None)


def test_add_replaces_and_remove():
    ix = make()
    ix.add("d1", "completely different")
    assert ix.search("quick") == ["d2"]
    assert ix.search("different") == ["d1"]
    assert ix.count() == 4
    ix.remove("d2")
    assert ix.search("quick") == []
    assert ix.count() == 3
    with pytest.raises(KeyError):
        ix.remove("d2")
    assert ix.search("-different") == ["d3", "d4"]


def test_df_and_validation():
    ix = make()
    assert ix.df("fox") == 2
    assert ix.df("FOX") == 2
    assert ix.df("brown") == 2
    assert ix.df("none") == 0
    with pytest.raises(ValueError):
        ix.df("two words")
    with pytest.raises(ValueError):
        ix.df("")
    with pytest.raises(ValueError):
        ix.add("", "x")
    with pytest.raises(ValueError):
        ix.add("x", 5)
    with pytest.raises(ValueError):
        ix.add(3, "x")


def test_empty_index():
    ix = Index()
    assert ix.search("a") == []
    assert ix.search("-a") == []
    assert ix.count() == 0
