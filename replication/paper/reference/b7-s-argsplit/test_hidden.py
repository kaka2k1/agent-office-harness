import pytest

from argsplit import join_args, quote_arg, split_args


def test_plain_split_on_blanks():
    assert split_args("ls -la  /tmp") == ["ls", "-la", "/tmp"]
    assert split_args("  a\tb \n c  ") == ["a", "b", "c"]
    assert split_args("") == []
    assert split_args("   \t ") == []


def test_double_quotes_keep_spaces():
    assert split_args('echo "hello world" x') == ["echo", "hello world", "x"]
    assert split_args('"a  b"') == ["a  b"]


def test_single_quotes_are_literal():
    assert split_args(r"echo 'a\nb  c' x") == ["echo", r"a\nb  c", "x"]
    assert split_args("'say \"hi\"'") == ['say "hi"']


def test_adjacent_pieces_join_into_one_token():
    assert split_args('a"b c"d') == ["ab cd"]
    assert split_args("pre'fix 1'\"post fix\"") == ["prefix 1post fix"]
    assert split_args("x=\"1 2\"") == ["x=1 2"]


def test_empty_quotes_make_empty_token():
    assert split_args("''") == [""]
    assert split_args('a "" b') == ["a", "", "b"]
    assert split_args("a '' \"\"") == ["a", "", ""]
    assert split_args("a''b") == ["ab"]


def test_double_quote_escapes_only_quote_and_backslash():
    assert split_args(r'"a\"b"') == ['a"b']
    assert split_args(r'"a\\b"') == ["a\\b"]
    assert split_args(r'"a\nb"') == ["a\\nb"]
    assert split_args(r'"a\ b"') == ["a\\ b"]
    assert split_args(r'"\\"') == ["\\"]


def test_backslash_outside_quotes_escapes_any_char():
    assert split_args(r"a\ b c") == ["a b", "c"]
    assert split_args(r"\"x\"") == ['"x"']
    assert split_args(r"a\\b") == ["a\\b"]
    assert split_args("a\\\nb") == ["a\nb"]


def test_hash_comment_only_at_token_start():
    assert split_args("a b # rest of line") == ["a", "b"]
    assert split_args("a#b c") == ["a#b", "c"]
    assert split_args("# whole line") == []
    assert split_args("a # c1\nb # c2\n#c3\nc") == ["a", "b", "c"]
    assert split_args('a "#b" \\#c') == ["a", "#b", "#c"]
    assert split_args("a '' #x") == ["a", ""]


def test_newline_is_whitespace_outside_quotes_but_literal_inside():
    assert split_args("a\nb") == ["a", "b"]
    assert split_args('"a\nb"') == ["a\nb"]


@pytest.mark.parametrize("bad", ['"abc', "'abc", "a\\", '"a\\', "x 'y", 'x "y \'z\''])
def test_errors(bad):
    with pytest.raises(ValueError):
        split_args(bad)


def test_non_str_raises():
    with pytest.raises(ValueError):
        split_args(None)
    with pytest.raises(ValueError):
        split_args(["a"])


def test_quote_arg():
    assert quote_arg("abc") == "abc"
    assert quote_arg("a-b_c.d/e:f,g=h+i@j%k") == "a-b_c.d/e:f,g=h+i@j%k"
    assert quote_arg("") == "''"
    assert quote_arg("a b") == "'a b'"
    assert quote_arg("it's") == "'it'\"'\"'s'"
    assert quote_arg("#x") == "'#x'"
    assert quote_arg("a\\b") == "'a\\b'"
    assert quote_arg("$HOME") == "'$HOME'"


def test_join_args_and_roundtrip():
    assert join_args([]) == ""
    assert join_args(["echo", "a b", ""]) == "echo 'a b' ''"
    for args in (["a", "b c", "", "it's", '"q"', "#h", "\\", "tab\there", "nl\nx", "é ü", "''"], [""], ["#"], ["'"]):
        assert split_args(join_args(args)) == args
