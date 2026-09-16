from rokey_p3_navigation.zones import is_zone_id


def test_candidate_zone_ids():
    for ok in ('pharm', 'load', 'dock_1', 'dock_5', 'ward_a', 'station_a', 'room_a1', 'bed_a1'):
        assert is_zone_id(ok), ok


def test_rejects_unknown_ids():
    for bad in ('', 'dock_0', 'Bed_A1', 'ward_1', 'bed_a', 'elevator'):
        assert not is_zone_id(bad), bad
