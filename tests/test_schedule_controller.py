import datetime
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

pytest.importorskip('PySide6.QtCore')

from Util.ScheduleController import ScheduleController

NOW = datetime.datetime(2026, 12, 12, 21, 50, 0)


class FakeClock:
    def __init__(self, now=NOW):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, **kwargs):
        self.now += datetime.timedelta(**kwargs)


def make_controller():
    clock = FakeClock()
    fired = []
    controller = ScheduleController(clock=clock)
    controller.triggered.connect(lambda: fired.append(clock.now))
    return controller, clock, fired


def test_arm_then_fire_once():
    controller, clock, fired = make_controller()
    target = NOW + datetime.timedelta(seconds=90)

    assert controller.arm(target) is True
    assert controller.armed is True
    assert controller.target == target
    assert controller.remaining_seconds() == 90

    assert controller.check() is False
    clock.advance(seconds=89)
    assert controller.check() is False
    assert fired == []

    clock.advance(seconds=1)
    assert controller.check() is True
    assert fired == [clock.now]
    assert controller.armed is False
    assert controller.target is None


def test_arm_in_the_past_without_daily_is_refused():
    controller, clock, fired = make_controller()

    assert controller.arm(NOW - datetime.timedelta(minutes=1)) is False
    assert controller.armed is False
    assert controller.check() is False
    assert fired == []


def test_daily_rolls_to_next_day_and_fires_again():
    controller, clock, fired = make_controller()
    target = datetime.datetime(2026, 12, 12, 8, 0, 0)   # 今天已经过去

    assert controller.arm(target, daily=True) is True
    assert controller.target == target + datetime.timedelta(days=1)
    assert controller.daily is True

    clock.now = target + datetime.timedelta(days=1)
    assert controller.check() is True
    assert controller.target == target + datetime.timedelta(days=2)
    assert controller.armed is True

    clock.advance(seconds=30)
    assert controller.check() is False   # 同一天内不会重复触发


def test_daily_survives_multi_day_gap():
    clock = FakeClock(datetime.datetime(2026, 12, 1, 7, 0, 0))
    controller = ScheduleController(clock=clock)
    fired = []
    controller.triggered.connect(lambda: fired.append(clock.now))

    target = datetime.datetime(2026, 12, 1, 8, 0, 0)
    assert controller.arm(target, daily=True) is True
    assert controller.target == target

    # 电脑睡了 5 天：只补触发一次，然后落在当天之后的 8:00
    clock.now = datetime.datetime(2026, 12, 6, 12, 0, 0)
    assert controller.check() is True
    assert len(fired) == 1
    assert controller.target == datetime.datetime(2026, 12, 7, 8, 0, 0)


def test_slot_may_rearm_without_being_overwritten():
    clock = FakeClock()
    controller = ScheduleController(clock=clock)
    calls = []
    controller.triggered.connect(lambda: calls.append('fired'))
    controller.arm(NOW + datetime.timedelta(seconds=1))
    replacement = NOW + datetime.timedelta(hours=5)

    def rearm():
        calls.append('rearm')
        controller.arm(replacement)

    controller.triggered.connect(rearm)
    clock.advance(seconds=1)

    assert controller.check() is True
    assert calls == ['fired', 'rearm']
    assert controller.target == replacement
    assert controller.armed is True


def test_disarm_clears_everything():
    controller, clock, fired = make_controller()
    controller.arm(NOW + datetime.timedelta(seconds=5), daily=True)
    controller.disarm()

    assert controller.armed is False
    assert controller.target is None
    assert controller.daily is False
    assert controller.remaining_seconds() == 0
    clock.advance(seconds=10)
    assert controller.check() is False
    assert fired == []
