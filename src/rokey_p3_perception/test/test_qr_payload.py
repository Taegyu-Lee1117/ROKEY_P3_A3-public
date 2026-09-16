from rokey_p3_perception.qr_payload import parse_tag_id


def test_plain_ids_pass():
    assert parse_tag_id('order-0001') == 'order-0001'
    assert parse_tag_id('  bed_a1 ') == 'bed_a1'


def test_bad_payloads_are_none():
    assert parse_tag_id('') is None
    assert parse_tag_id(None) is None
    assert parse_tag_id('ORDER 1') is None
