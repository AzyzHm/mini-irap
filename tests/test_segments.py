from core.segments import build_segments


def photos(*metres):
    """Photos on a straight road going north, at these distances from the start."""
    return [{"id": str(i), "lat": 36.8 + m / 111_195, "lon": 10.18, "time": i}
            for i, m in enumerate(metres)]


def test_segments_are_about_100_metres():
    segments, gaps = build_segments(photos(0, 50, 100, 150, 200), "test")
    assert [s["pk_debut"] for s in segments] == [0, 100]
    assert gaps == []


def test_gap_is_reported():
    segments, gaps = build_segments(photos(0, 100, 400), "test")
    assert len(segments) == 1
    assert gaps == [(100, 300)]