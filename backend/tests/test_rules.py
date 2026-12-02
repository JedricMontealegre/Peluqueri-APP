from datetime import time

import pytest

from app.rules import (
    SelectionError, add_minutes, overlaps, validate_selection,
    total_price, total_minutes, free_slots,
)


def test_validate_selection_ok():
    validate_selection(["CORTE", "BARBA", "COLOR"])


def test_validate_selection_empty():
    with pytest.raises(SelectionError):
        validate_selection([])


def test_validate_selection_duplicate_category():
    with pytest.raises(SelectionError):
        validate_selection(["CORTE", "BARBA", "CORTE"])


def test_totals():
    assert total_price([25000, 15000]) == 40000
    assert total_minutes([30, 20]) == 50


def test_overlaps():
    assert overlaps(time(9), time(10), time(9, 30), time(10, 30))
    assert not overlaps(time(9), time(10), time(10), time(11))


def test_add_minutes():
    assert add_minutes(time(9, 40), 50) == time(10, 30)


def test_free_slots_with_combined_duration():
    slots = free_slots(time(8), time(10), 50, 30, [])
    assert slots == [
        (time(8, 0), time(8, 50)),
        (time(8, 30), time(9, 20)),
        (time(9, 0), time(9, 50)),
    ]


def test_free_slots_skips_busy():
    slots = free_slots(time(8), time(10), 30, 30, [(time(8, 30), time(9, 0))])
    assert [s[0] for s in slots] == [time(8, 0), time(9, 0), time(9, 30)]


def test_free_slots_does_not_pass_shift_end():
    assert free_slots(time(8), time(8, 20), 30, 30, []) == []


def test_detect_image_extension():
    from app.rules import detect_image_extension

    assert detect_image_extension(b"\xff\xd8\xff\xe0abc") == ".jpg"
    assert detect_image_extension(b"\x89PNG\r\n\x1a\nabc") == ".png"
    assert detect_image_extension(b"RIFF1234WEBPabc") == ".webp"
    assert detect_image_extension(b"GIF89a") is None
    assert detect_image_extension(b"") is None


def test_is_past():
    from datetime import date, datetime
    from app.rules import is_past

    now = datetime(2026, 12, 1, 10, 0)
    assert is_past(date(2026, 11, 30), time(15), now)
    assert is_past(date(2026, 12, 1), time(10), now)
    assert not is_past(date(2026, 12, 1), time(10, 30), now)
