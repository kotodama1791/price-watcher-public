from detector import detect_large_drop, has_recovered


def test_detects_price_at_or_beyond_threshold():
    anomaly = detect_large_drop(6_500, 10_000, 30)

    assert anomaly is not None
    assert anomaly.reference_price == 10_000
    assert anomaly.current_price == 6_500
    assert anomaly.drop_percent == 35.0


def test_does_not_detect_small_drop():
    assert detect_large_drop(7_100, 10_000, 30) is None


def test_recovery_requires_price_to_leave_anomaly_range():
    assert not has_recovered(6_000, 10_000, 30)
    assert has_recovered(7_001, 10_000, 30)
