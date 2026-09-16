from rokey_p3_manipulation.pick_permission import pick_allowed


def test_all_three_conditions_required():
    assert pick_allowed(True, True, True)
    assert not pick_allowed(False, True, True)
    assert not pick_allowed(True, False, True)
    assert not pick_allowed(True, True, False)
