"""端到端验证「定时启动」的界面接线。

这里把 pyWinhook / win32api 等录制相关模块替换成空壳，
只关心界面到 ScheduleController 的那条路径，因此不需要真实的键鼠钩子。
"""
import datetime
import os
import sys
import tempfile
import types

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

pytest.importorskip('PySide6.QtWidgets')

pytestmark = pytest.mark.skipif(
    os.name != 'nt', reason='Recorder stubs only cover the Windows code path')

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


def _install_platform_stubs():
    """在导入 Recorder/Event 之前装上录制相关的空壳模块。"""
    if 'pyWinhook' in sys.modules:
        return

    class _HookManager:
        KeyAll = None

        def HookKeyboard(self):
            pass

    pywinhook = types.ModuleType('pyWinhook')
    pywinhook.cpyHook = types.SimpleNamespace(cSetHook=lambda *a, **kw: None)
    pywinhook.HookConstants = types.SimpleNamespace(WH_MOUSE_LL=14)
    pywinhook.HookManager = _HookManager
    hooks = types.ModuleType('pyWinhook.HookManager')
    hooks.KeyboardEvent = type('KeyboardEvent', (), {})
    pywinhook.HookManager = _HookManager
    sys.modules['pyWinhook'] = pywinhook
    sys.modules['pyWinhook.HookManager'] = hooks

    win32api = types.ModuleType('win32api')
    win32api.GetCursorPos = lambda: (0, 0)
    win32api.GetSystemMetrics = lambda index: 1920
    sys.modules.setdefault('win32api', win32api)

    win32con = types.ModuleType('win32con')

    def _any_constant(name):
        return 0

    win32con.__getattr__ = _any_constant  # PEP 562：未定义的常量一律当作 0
    sys.modules.setdefault('win32con', win32con)

    pyperclip = types.ModuleType('pyperclip')
    pyperclip.copy = lambda text: None
    pyperclip.paste = lambda: ''
    sys.modules.setdefault('pyperclip', pyperclip)


_install_platform_stubs()

# 让 config.ini / scripts / logs 落在临时目录，不要污染仓库
_TMP_HOME = tempfile.mkdtemp(prefix='keymousego-schedule-test-')
sys.argv[0] = os.path.join(_TMP_HOME, 'KeymouseGo.py')
os.chdir(REPO)

from PySide6.QtCore import QDateTime, QCoreApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import UIFunc as UIFuncModule
from Util.Global import State


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope='module')
def ui(app):
    window = UIFuncModule.UIFunc(app)
    window.show()
    yield window
    window.schedule_tick.stop()
    window.close()


@pytest.fixture
def window(ui):
    """每个用例都从「未启用、空闲」的状态开始。"""
    ui._set_schedule_checked(False)
    ui.disarm_schedule()
    ui.state = State.IDLE
    ui.schedule_daily.setChecked(False)
    ui.schedule_status.setText('')
    yield ui
    ui._set_schedule_checked(False)
    ui.disarm_schedule()
    ui.state = State.IDLE


def _set_time(ui, when: datetime.datetime):
    ui.schedule_datetime.setDateTime(QDateTime(when))


def _now_truncated():
    return datetime.datetime.now().replace(microsecond=0)


def _spy_start(ui):
    calls = []
    ui.OnBtrunButton = lambda: calls.append(datetime.datetime.now())
    return calls


def test_schedule_widgets_exist(window):
    assert window.choice_schedule.text()
    assert window.schedule_daily.text()
    assert window.choice_schedule.isChecked() is False
    assert window.schedule_datetime.displayFormat() == 'yyyy-MM-dd HH:mm:ss'
    assert window.schedule_status is not None


def test_one_off_fires_and_disarms(window):
    calls = _spy_start(window)
    _set_time(window, _now_truncated() + datetime.timedelta(seconds=1))

    window.choice_schedule.setChecked(True)
    assert window.schedule.armed is True
    assert '00:00:0' in window.schedule_status.text()

    QTest.qWait(2500)

    assert len(calls) == 1
    assert window.schedule.armed is False
    assert window.choice_schedule.isChecked() is False


def test_daily_rearms_for_next_day(window):
    calls = _spy_start(window)
    window.schedule_daily.setChecked(True)
    target = _now_truncated() + datetime.timedelta(seconds=1)
    _set_time(window, target)

    window.choice_schedule.setChecked(True)
    QTest.qWait(2500)

    assert len(calls) == 1
    assert window.schedule.armed is True
    assert window.choice_schedule.isChecked() is True
    assert window.schedule.target >= target + datetime.timedelta(days=1)
    assert window.schedule_daily.isChecked() is True


def test_busy_window_skips_and_keeps_one_off_cancelled(window):
    calls = _spy_start(window)
    window.state = State.RUNNING
    _set_time(window, _now_truncated() + datetime.timedelta(seconds=1))

    window.choice_schedule.setChecked(True)
    QTest.qWait(2500)

    assert calls == []
    assert window.schedule.armed is False
    assert window.choice_schedule.isChecked() is False
    assert window.schedule_status.text()


def test_past_time_is_rejected_with_message(window):
    _set_time(window, _now_truncated() - datetime.timedelta(minutes=5))

    window.choice_schedule.setChecked(True)

    assert window.schedule.armed is False
    assert window.schedule_status.text()
    assert '00:00' not in window.schedule_status.text()


def test_unchecking_disarms(window):
    _set_time(window, _now_truncated() + datetime.timedelta(minutes=5))
    window.choice_schedule.setChecked(True)
    assert window.schedule.armed is True

    window.choice_schedule.setChecked(False)
    assert window.schedule.armed is False
    assert window.schedule_status.text()
