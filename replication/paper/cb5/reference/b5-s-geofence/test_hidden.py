import math

import pytest

from geofence import (bbox, classify, first_entry, haversine_km, point_in_polygon,
                      polygon_area, transitions)

SQ = [(0, 0), (10, 0), (10, 10), (0, 10)]
L = [(0, 0), (6, 0), (6, 2), (2, 2), (2, 6), (0, 6)]  # concave L shape


def test_haversine_known_values():
    assert haversine_km(0, 0, 0, 0) == 0.0
    # one degree of longitude on the equator
    assert haversine_km(0, 0, 0, 1) == pytest.approx(111.195, abs=0.01)
    # pole to pole
    assert haversine_km(90, 0, -90, 0) == pytest.approx(math.pi * 6371.0088, rel=1e-9)
    # Hanoi - Ho Chi Minh City roughly 1137 km
    d = haversine_km(21.0285, 105.8542, 10.8231, 106.6297)
    assert 1130 < d < 1145
    assert haversine_km(10, 20, 30, 40) == pytest.approx(haversine_km(30, 40, 10, 20))


def test_inside_outside_simple():
    assert point_in_polygon((5, 5), SQ) is True
    assert point_in_polygon((11, 5), SQ) is False
    assert point_in_polygon((-1, -1), SQ) is False
    assert point_in_polygon((5, 10.5), SQ) is False


def test_boundary_and_vertices_are_inside():
    for p in [(0, 0), (10, 10), (10, 0), (0, 10), (5, 0), (10, 5), (0, 7), (3, 10)]:
        assert point_in_polygon(p, SQ) is True, p
    # slanted edge
    tri = [(0, 0), (4, 0), (0, 4)]
    assert point_in_polygon((2, 2), tri) is True
    assert point_in_polygon((3, 2), tri) is False


def test_concave_polygon():
    assert point_in_polygon((1, 5), L) is True
    assert point_in_polygon((5, 1), L) is True
    assert point_in_polygon((4, 4), L) is False
    assert point_in_polygon((2, 2), L) is True   # reflex vertex
    assert point_in_polygon((3, 2), L) is True   # on the inner edge
    assert point_in_polygon((3, 3), L) is False


def test_ray_through_vertex_not_double_counted():
    diamond = [(5, 0), (10, 5), (5, 10), (0, 5)]
    assert point_in_polygon((2, 5), diamond) is True    # ray hits vertex (10,5) region
    assert point_in_polygon((-3, 5), diamond) is False
    assert point_in_polygon((12, 5), diamond) is False
    assert point_in_polygon((5, 5), diamond) is True


def test_closing_vertex_ignored_and_validation():
    closed = SQ + [(0, 0)]
    assert point_in_polygon((5, 5), closed) is True
    assert polygon_area(closed) == 100.0
    with pytest.raises(ValueError):
        point_in_polygon((0, 0), [(0, 0), (1, 1)])
    with pytest.raises(ValueError):
        polygon_area([(0, 0), (1, 1), (0, 0)])
    with pytest.raises(ValueError):
        bbox([(1, 1), (1, 1), (1, 1)])


def test_area_and_bbox():
    assert polygon_area(SQ) == 100.0
    assert polygon_area(list(reversed(SQ))) == 100.0
    assert polygon_area(L) == 20.0
    assert polygon_area([(0, 0), (4, 0), (0, 3)]) == 6.0
    assert bbox(L) == (0, 0, 6, 6)
    assert bbox([(-2, 3), (5, -1), (1, 9)]) == (-2, -1, 5, 9)


def test_classify_zones_in_order():
    zones = [
        {"name": "yard", "type": "polygon", "points": SQ},
        {"name": "gate", "type": "circle", "center": (10, 5), "radius": 3},
        {"name": "far", "type": "circle", "center": (100, 100), "radius": 1},
    ]
    assert classify((5, 5), zones) == ["yard"]
    assert classify((12, 5), zones) == ["gate"]
    assert classify((9, 5), zones) == ["yard", "gate"]
    assert classify((13, 5), zones) == ["gate"]       # circle boundary inclusive
    assert classify((50, 50), zones) == []
    assert classify((5, 5), []) == []


def test_zone_errors():
    with pytest.raises(ValueError):
        classify((0, 0), [{"name": "x", "type": "ellipse"}])
    with pytest.raises(ValueError):
        classify((0, 0), [{"name": "x", "type": "circle", "center": (0, 0), "radius": -1}])
    assert classify((0, 0), [{"name": "dot", "type": "circle", "center": (0, 0), "radius": 0}]) == ["dot"]


def test_first_entry():
    zone = {"name": "yard", "type": "polygon", "points": SQ}
    track = [(-5, 5), (-1, 5), (0, 5), (5, 5)]
    assert first_entry(track, zone) == 2   # boundary counts
    assert first_entry([(20, 20)], zone) is None
    assert first_entry([], zone) is None


def test_transitions():
    zone = {"name": "yard", "type": "polygon", "points": SQ}
    track = [(5, 5), (6, 6), (11, 6), (12, 6), (9, 9), (10, 10), (10, 11)]
    assert transitions(track, zone) == [(0, "enter"), (2, "exit"), (4, "enter"), (6, "exit")]
    assert transitions([(20, 20), (30, 30)], zone) == []
    assert transitions([(1, 1), (2, 2)], zone) == [(0, "enter")]
    assert transitions([], zone) == []
