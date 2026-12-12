import datetime
from typing import Callable, Optional

from PySide6.QtCore import QObject, Signal

from Util.Schedule import next_target


class ScheduleController(QObject):
    """判断定时启动是否到点。

    控制器本身不带定时器：由界面用 QTimer 周期性调用 `check()`，
    时间源也可以注入，因此不依赖 Qt 事件循环就能测试。
    """

    triggered = Signal()

    def __init__(self, clock: Optional[Callable[[], datetime.datetime]] = None,
                 parent: Optional[QObject] = None):
        super().__init__(parent)
        self._clock = clock or datetime.datetime.now
        self._target: Optional[datetime.datetime] = None
        self._daily = False

    @property
    def armed(self) -> bool:
        return self._target is not None

    @property
    def target(self) -> Optional[datetime.datetime]:
        return self._target

    @property
    def daily(self) -> bool:
        return self._daily

    def arm(self, target: datetime.datetime, daily: bool = False) -> bool:
        """设定定时；时间不可能触发时返回 False。"""
        occurrence = next_target(self._clock(), target, daily)
        if occurrence is None:
            self.disarm()
            return False
        self._target = occurrence
        self._daily = daily
        return True

    def disarm(self):
        self._target = None
        self._daily = False

    def remaining_seconds(self) -> int:
        if self._target is None:
            return 0
        return max(0, int((self._target - self._clock()).total_seconds()))

    def check(self) -> bool:
        """到点则发出 `triggered`，返回是否刚刚触发。

        每天执行的任务触发后立刻滚到下一次，一次性的任务则自动解除。
        """
        if self._target is None:
            return False
        now = self._clock()
        if now < self._target:
            return False
        fired_at = self._target
        self.triggered.emit()
        # 槽函数可能已经重新设定了定时，只推进刚刚触发的那一次
        if self._target == fired_at:
            self._target = next_target(now, fired_at, True) if self._daily else None
            self._daily = self._daily and self._target is not None
        return True
