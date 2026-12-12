"""定时启动用到的时间计算，不依赖 Qt，便于单独测试。"""
import datetime
from typing import Optional

ONE_DAY = datetime.timedelta(days=1)


def next_target(now: datetime.datetime,
                target: Optional[datetime.datetime],
                daily: bool) -> Optional[datetime.datetime]:
    """返回严格晚于 `now` 的第一次触发时间。

    一次性的定时任务如果时间已经过去，就没有可用的触发点，返回 `None`；
    每天执行的任务则沿用同一个「几点几分」，自然顺延到之后的那一天，
    这样即使电脑休眠或者程序晚开，也不会错过或者提前触发。
    """
    if target is None:
        return None
    if target > now:
        return target
    if not daily:
        return None
    candidate = target
    while candidate <= now:
        candidate += ONE_DAY
    return candidate


def format_remaining(seconds: float) -> str:
    """把剩余秒数格式化成 `HH:MM:SS`，超过一天时带天前缀。"""
    total = max(0, int(seconds))
    days, rest = divmod(total, 24 * 3600)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    text = '%02d:%02d:%02d' % (hours, minutes, secs)
    if days:
        text = '%dd %s' % (days, text)
    return text
