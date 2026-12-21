import pytest

from masking import mask_card, mask_email, mask_full, mask_phone, mask_record, mask_records


def test_defaults_unchanged():
    assert mask_email("john.doe@example.com") == "j******e@example.com"
    assert mask_card("4111 1111 1111 1234") == "**** **** **** 1234"
    assert mask_phone("0912345678") == "*******678"
    assert mask_full("abc") == "***"


def test_mask_char_everywhere():
    assert mask_email("john.doe@example.com", "#") == "j######e@example.com"
    assert mask_email("ab@x.io", "x") == "xx@x.io"
    assert mask_card("4111-1111-1111-1234", "X") == "XXXX-XXXX-XXXX-1234"
    assert mask_phone("+84 912 345 678", mask_char="#") == "+## ### ### 678"
    assert mask_full("secret", "-") == "------"


def test_mask_char_digit_is_allowed():
    assert mask_phone("0912345678", "0") == "0000000678"


def test_mask_char_must_be_single_character():
    for bad in ("", "**", "ab"):
        with pytest.raises(ValueError):
            mask_email("john@x.com", bad)
        with pytest.raises(ValueError):
            mask_card("4111111111111111", bad)
        with pytest.raises(ValueError):
            mask_phone("0912345678", bad)
        with pytest.raises(ValueError):
            mask_full("abc", bad)
    with pytest.raises(ValueError):
        mask_full("", "##")                       # even when there is nothing to mask
    with pytest.raises(ValueError):
        mask_record({"a": "x"}, {"b": "full"}, "**")   # even when no field is masked


def test_keep_last_card_and_phone():
    assert mask_card("4111 1111 1111 1234", keep_last=6) == "**** **** **11 1234"
    assert mask_card("4111 1111 1111 1234", "#", 0) == "#### #### #### ####"
    assert mask_phone("+84 912 345 678", keep_last=5) == "+** *** *45 678"
    assert mask_phone("0912345678", "*", 0) == "**********"


def test_keep_last_at_or_above_digit_count_masks_nothing():
    assert mask_card("4111 1111 1111 1234", keep_last=16) == "4111 1111 1111 1234"
    assert mask_card("4111 1111 1111 1234", keep_last=99) == "4111 1111 1111 1234"
    assert mask_phone("+84 912", keep_last=5) == "+84 912"
    assert mask_phone("abc", keep_last=3) == "abc"


def test_keep_last_full_counts_characters():
    assert mask_full("secret", "*", 2) == "****et"
    assert mask_full("secret", keep_last=6) == "secret"
    assert mask_full("ab", "#", 10) == "ab"
    assert mask_full("secret", "*", 0) == "******"


def test_negative_keep_last_raises():
    for fn, arg in ((mask_card, "4111111111111111"), (mask_phone, "0912345678"), (mask_full, "abc")):
        with pytest.raises(ValueError):
            fn(arg, "*", -1)


def test_card_minimum_digits_still_applies_with_keep_last():
    with pytest.raises(ValueError):
        mask_card("1234567", "*", 2)
    assert mask_card("12345678", "*", 8) == "12345678"


def test_mask_record_new_params():
    rec = {"id": 7, "email": "john@x.com", "card": "4111111111111111", "phone": "0912345678",
           "note": "hello world", "pin": 1234, "none": None}
    rules = {"email": "email", "card": "card", "phone": "phone", "note": "full", "pin": "full", "none": "full"}
    out = mask_record(rec, rules, "#")
    assert out == {"id": 7, "email": "j##n@x.com", "card": "############1111", "phone": "#######678",
                   "note": "###########", "pin": "####", "none": None}
    out = mask_record(rec, rules, "*", 2)
    assert out["email"] == "j**n@x.com" and out["card"] == "**************11" and out["phone"] == "********78"
    assert out["note"] == "*********ld" and out["pin"] == "**34" and out["none"] is None
    assert rec["email"] == "john@x.com" and rec["pin"] == 1234


def test_mask_record_keep_last_none_uses_per_kind_defaults():
    rec = {"c": "4111111111111111", "p": "0912345678", "n": "abcd"}
    a = mask_record(rec, {"c": "card", "p": "phone", "n": "full"}, "*", None)
    assert a == {"c": "************1111", "p": "*******678", "n": "****"}
    z = mask_record(rec, {"c": "card", "p": "phone", "n": "full"}, "*", 0)
    assert z == {"c": "****************", "p": "**********", "n": "****"}


def test_mask_records_and_errors():
    rs = [{"p": "0912345678", "e": "ann@x.io"}, {"p": "12", "e": "bo@y.io"}]
    assert mask_records(rs, {"p": "phone", "e": "email"}, "#", 1) == [
        {"p": "#########8", "e": "a#n@x.io"}, {"p": "#2", "e": "##@y.io"}]
    with pytest.raises(ValueError):
        mask_records(rs, {"p": "phone"}, "#", -1)
    with pytest.raises(ValueError):
        mask_records(rs, {"p": "iban"}, "#")
    with pytest.raises(ValueError):
        mask_records([{"c": "123"}], {"c": "card"}, "#", 1)
