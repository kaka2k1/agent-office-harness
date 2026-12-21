import pytest

from masking import mask_card, mask_email, mask_full, mask_phone, mask_record, mask_records


def test_mask_email():
    assert mask_email("john.doe@example.com") == "j******e@example.com"
    assert mask_email("ab@x.io") == "**@x.io"
    assert mask_email("a@x.io") == "*@x.io"
    with pytest.raises(ValueError):
        mask_email("nobody")


def test_mask_card_and_phone():
    assert mask_card("4111 1111 1111 1234") == "**** **** **** 1234"
    assert mask_card("4111-1111-1111-1234") == "****-****-****-1234"
    assert mask_phone("+84 912 345 678") == "+** *** *** 678"
    with pytest.raises(ValueError):
        mask_card("1234567")


def test_mask_full_and_record():
    assert mask_full("secret") == "******"
    rec = {"id": 7, "email": "john@x.com", "card": "4111111111111111", "note": None, "pin": 1234}
    out = mask_record(rec, {"email": "email", "card": "card", "note": "full", "pin": "full", "absent": "phone"})
    assert out == {"id": 7, "email": "j**n@x.com", "card": "************1111", "note": None, "pin": "****"}
    assert rec["email"] == "john@x.com"
    with pytest.raises(ValueError):
        mask_record(rec, {"email": "iban"})


def test_mask_records():
    rs = [{"p": "0912345678"}, {"p": "123"}]
    assert mask_records(rs, {"p": "phone"}) == [{"p": "*******678"}, {"p": "123"}]
