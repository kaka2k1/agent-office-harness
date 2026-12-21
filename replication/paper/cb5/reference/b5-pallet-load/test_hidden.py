import pytest

from pallet import (boxes_per_layer, capacity, layer_count, loading_plan, pallets_needed,
                    stack_height)

PAL = {"l": 120, "w": 80, "max_height": 150, "max_weight": 1000000, "height": 15}


def box(l, w, h, weight=1000):
    return {"l": l, "w": w, "h": h, "weight": weight}


def test_boxes_per_layer_single_orientation():
    assert boxes_per_layer(box(40, 30, 10), PAL) == 8              # rotated: 4 * 2 beats 3 * 2
    assert boxes_per_layer(box(40, 40, 10), PAL) == 3 * 2          # 120/40 * 80/40


def test_boxes_per_layer_picks_better_orientation():
    # as given: (120//30)*(80//50) = 4*1 = 4 ; rotated: (120//50)*(80//30) = 2*2 = 4 -> tie
    assert boxes_per_layer(box(30, 50, 10), PAL) == 4
    # as given: (120//70)*(80//30) = 1*2 = 2 ; rotated: (120//30)*(80//70) = 4*1 = 4
    assert boxes_per_layer(box(70, 30, 10), PAL) == 4
    # as given: (120//25)*(80//60) = 4*1 = 4 ; rotated: (120//60)*(80//25) = 2*3 = 6
    assert boxes_per_layer(box(25, 60, 10), PAL) == 6


def test_boxes_per_layer_does_not_fit():
    assert boxes_per_layer(box(130, 90, 10), PAL) == 0
    assert boxes_per_layer(box(121, 10, 10), PAL) == 0
    assert boxes_per_layer(box(200, 200, 10), PAL) == 0


def test_layer_count_includes_base_height():
    assert layer_count(box(40, 40, 10), PAL) == 13                 # (150 - 15) // 10
    assert layer_count(box(40, 40, 45), PAL) == 3                  # 135 // 45
    assert layer_count(box(40, 40, 136), PAL) == 0
    assert layer_count(box(40, 40, 10), {**PAL, "height": 0}) == 15
    nobase = {k: v for k, v in PAL.items() if k != "height"}
    assert layer_count(box(40, 40, 10), nobase) == 15


def test_capacity_by_space_and_by_weight():
    b = box(40, 40, 10)
    assert capacity(b, PAL) == 6 * 13
    assert capacity(box(40, 40, 10, weight=20000), {**PAL, "max_weight": 1000000}) == 50   # weight-bound: 1000000 // 20000
    assert capacity(box(40, 40, 10, weight=999), {**PAL, "max_weight": 1000}) == 1
    assert capacity(box(40, 40, 10, weight=1001), {**PAL, "max_weight": 1000}) == 0


def test_capacity_zero_when_box_too_big():
    assert capacity(box(130, 90, 10), PAL) == 0
    assert capacity(box(40, 40, 200), PAL) == 0


def test_pallets_needed_exact_multiple_does_not_add_a_pallet():
    b = box(40, 40, 45)               # 6 per layer * 3 layers = 18
    assert capacity(b, PAL) == 18
    assert pallets_needed(18, b, PAL) == 1
    assert pallets_needed(36, b, PAL) == 2
    assert pallets_needed(19, b, PAL) == 2
    assert pallets_needed(1, b, PAL) == 1
    assert pallets_needed(0, b, PAL) == 0


def test_pallets_needed_errors():
    with pytest.raises(ValueError):
        pallets_needed(5, box(130, 90, 10), PAL)
    with pytest.raises(ValueError):
        pallets_needed(-1, box(40, 40, 45), PAL)
    assert pallets_needed(0, box(130, 90, 10), PAL) == 0


def test_loading_plan():
    b = box(40, 40, 45)
    assert loading_plan(40, b, PAL) == [18, 18, 4]
    assert loading_plan(36, b, PAL) == [18, 18]
    assert loading_plan(5, b, PAL) == [5]
    assert loading_plan(0, b, PAL) == []


def test_stack_height():
    b = box(40, 40, 45)               # 6 per layer
    assert stack_height(0, b, PAL) == 15
    assert stack_height(1, b, PAL) == 15 + 45
    assert stack_height(6, b, PAL) == 15 + 45
    assert stack_height(7, b, PAL) == 15 + 90
    assert stack_height(18, b, PAL) == 15 + 135
    with pytest.raises(ValueError):
        stack_height(19, b, PAL)
    with pytest.raises(ValueError):
        stack_height(-1, b, PAL)


def test_input_validation():
    with pytest.raises(ValueError):
        capacity(box(0, 10, 10), PAL)
    with pytest.raises(ValueError):
        capacity(box(10, 10, 10, weight=0), PAL)
    with pytest.raises(ValueError):
        capacity(box(10, 10, 10), {**PAL, "max_weight": 0})
    with pytest.raises(ValueError):
        capacity(box(10, 10, 10), {**PAL, "height": -1})
