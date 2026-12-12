import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Util.Schedule import format_remaining, next_target

NOW = datetime.datetime(2026, 12, 12, 21, 50, 0)


def test_future_target_is_kept():
    target = NOW + datetime.timedelta(hours=2)
    assert next_target(NOW, target, False) == target
    assert next_target(NOW, target, True) == target


def test_past_target_without_daily_has_no_occurrence():
    assert next_target(NOW, NOW - datetime.timedelta(seconds=1), False) is None


def test_past_target_with_daily_moves_to_tomorrow():
    target = NOW - datetime.timedelta(hours=12)
    assert next_target(NOW, target, True) == target + datetime.timedelta(days=1)


def test_daily_keeps_wall_clock_across_month_boundary():
    now = datetime.datetime(2026, 12, 31, 23, 0, 0)
    target = datetime.datetime(2026, 12, 31, 22, 30, 0)
    assert next_target(now, target, True) == datetime.datetime(2027, 1, 1, 22, 30, 0)


def test_daily_moves_several_days_when_clock_jumped():
    now = datetime.datetime(2026, 12, 20, 9, 0, 0)
    target = datetime.datetime(2026, 12, 1, 8, 0, 0)
    assert next_target(now, target, True) == datetime.datetime(2026, 12, 21, 8, 0, 0)


def test_none_target():
    assert next_target(NOW, None, True) is None


def test_format_remaining():
    assert format_remaining(0) == '00:00:00'
    assert format_remaining(-5) == '00:00:00'
    assert format_remaining(59.9) == '00:00:59'
    assert format_remaining(83) == '00:01:23'
    assert format_remaining(90061) == '1d 01:01:01'
