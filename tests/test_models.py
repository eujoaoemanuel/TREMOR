from tremor.models import EarlyWarning, Quake, TsunamiForecast, depth_text


def test_intensity_flash_has_no_location_yet(payload):
    q = Quake.from_payload(payload("quake_flash"))
    assert q.issue_type == "ScalePrompt"
    assert not q.has_location
    assert q.place is None and q.magnitude is None and q.depth is None
    assert q.max_scale == 70


def test_detailed_report_parses_numbers(payload):
    q = Quake.from_payload(payload("quake_detail"))
    assert q.has_location
    assert (q.latitude, q.longitude, q.depth, q.magnitude) == (37.5, 137.2, 16, 7.6)
    assert q.tsunami == "Warning"


def test_reports_of_one_event_share_a_key(payload):
    flash = Quake.from_payload(payload("quake_flash"))
    detail = Quake.from_payload(payload("quake_detail"))
    assert flash.event_key == detail.event_key


def test_strongest_areas_ranks_prefectures_and_folds_46(payload):
    q = Quake.from_payload(payload("quake_detail"))
    ranked = q.strongest_areas(limit=10)
    assert ranked[0] == (70, "石川県")
    assert (55, "新潟県") in ranked
    assert (45, "福井県") in ranked          # 46 ("5弱以上と推定") is shown as 5弱
    assert len({pref for _, pref in ranked}) == len(ranked)


def test_zero_depth_means_very_shallow_not_unknown(payload):
    q = Quake.from_payload(payload("quake_shallow_small"))
    assert q.depth == 0
    assert depth_text(q.depth) == "very shallow"
    assert depth_text(None) == "unknown"
    assert depth_text(40) == "40 km"


def test_legacy_string_values_still_parse():
    q = Quake.from_payload({"earthquake": {"time": "2020/01/01 00:00:00", "maxScale": 30,
                            "hypocenter": {"name": "x", "latitude": "N35.8", "longitude": "E139.7",
                                           "depth": "ごく浅い", "magnitude": "4.2"}}})
    assert (q.latitude, q.longitude, q.depth, q.magnitude) == (35.8, 139.7, 0, 4.2)


def test_half_known_coordinates_count_as_unknown():
    q = Quake.from_payload({"earthquake": {"hypocenter": {"latitude": 35.0, "longitude": -200}}})
    assert not q.has_location


def test_tsunami_highest_grade_and_grouping(payload):
    f = TsunamiForecast.from_payload(payload("tsunami"))
    assert f.highest_grade == "MajorWarning"
    groups = f.areas_by_grade()
    assert groups["MajorWarning"] == ["石川県能登（直ちに）"]
    assert len(groups["Warning"]) == 2
    assert TsunamiForecast.from_payload(payload("tsunami_cancel")).cancelled


def test_early_warning(payload):
    w = EarlyWarning.from_payload(payload("eew"))
    assert not w.test and not w.cancelled
    assert w.event_key == "eew:20240101161009"
    assert w.max_forecast == 60
    assert w.regions() == ["石川県", "新潟県", "富山県"]
    assert EarlyWarning.from_payload(payload("eew_test")).test
