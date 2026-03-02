# -*- coding: utf-8 -*-
"""
测试 core.config_manager.ConfigManager 模块。
ConfigManager 依赖 QSettings，因此需要 QApplication 实例。
这里创建一个最小化的 QCoreApplication 来满足要求。
"""

import sys
import os

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# QSettings 需要 QCoreApplication (不需要完整的 QApplication)
from PyQt5.QtCore import QCoreApplication

# 确保有一个 QCoreApplication 实例
_app = QCoreApplication.instance()
if _app is None:
    _app = QCoreApplication(sys.argv)

from core.config_manager import ConfigManager, ConfigValidationError


@pytest.fixture(autouse=True)
def reset_config_manager():
    """每个测试前后重置 ConfigManager 单例"""
    ConfigManager._instance = None
    ConfigManager._initialized = False

    yield

    # 测试后清理：清除测试写入的配置
    if ConfigManager._instance is not None:
        try:
            cm = ConfigManager._instance
            cm.clear_section("_TestSection")
            cm.clear_section("_TestBool")
            cm.clear_section("_TestInt")
            cm.clear_section("_TestFloat")
            cm.clear_section("_TestDefault")
            cm.clear_section("EEG")
        except Exception:
            pass
    ConfigManager._instance = None
    ConfigManager._initialized = False


class TestConfigManager:
    """ConfigManager 配置管理器测试套件"""

    def test_set_get_string(self):
        """字符串值的存取往返"""
        cm = ConfigManager()
        cm.set("_TestSection", "name", "NeuroPilot")
        result = cm.get("_TestSection", "name")
        assert result == "NeuroPilot"

    def test_set_get_int(self):
        """整数值的存取往返"""
        cm = ConfigManager()
        cm.set("_TestInt", "sample_rate", 250)
        result = cm.get("_TestInt", "sample_rate", type_hint=int)
        assert result == 250
        assert isinstance(result, int)

    def test_set_get_float(self):
        """浮点值的存取往返"""
        cm = ConfigManager()
        cm.set("_TestFloat", "threshold", 0.75)
        result = cm.get("_TestFloat", "threshold", type_hint=float)
        assert abs(result - 0.75) < 1e-6
        assert isinstance(result, float)

    def test_set_get_bool(self):
        """布尔值的存取往返 (包含 QSettings 的字符串 'true'/'false' 兼容)"""
        cm = ConfigManager()

        # 直接设置 True
        cm.set("_TestBool", "flag_true", True)
        result_true = cm.get("_TestBool", "flag_true", type_hint=bool)
        assert result_true is True

        # 直接设置 False
        cm.set("_TestBool", "flag_false", False)
        result_false = cm.get("_TestBool", "flag_false", type_hint=bool)
        assert result_false is False

    def test_get_default_value(self):
        """当键不存在时应返回显式指定的默认值"""
        cm = ConfigManager()
        result = cm.get("_TestDefault", "nonexistent_key", default="fallback")
        assert result == "fallback"

        result_int = cm.get("_TestDefault", "missing_int", default=42, type_hint=int)
        assert result_int == 42

    def test_get_schema_default(self):
        """当未提供显式 default 时，应从 CONFIG_SCHEMA 查找默认值"""
        cm = ConfigManager()
        # 清除 EEG/mode_idx 以确保走 schema 默认值路径
        cm.clear_section("EEG")

        # EEG.mode_idx 在 schema 中默认值为 0
        result = cm.get("EEG", "mode_idx")
        # schema 默认值是 0 (int)
        assert result is not None
        assert int(result) == 0

        # EEG.calib_win 在 schema 中默认值为 1.0
        result_float = cm.get("EEG", "calib_win")
        assert result_float is not None
        assert abs(float(result_float) - 1.0) < 1e-6

    def test_clear_section(self):
        """clear_section 应清除指定 section 的所有键"""
        cm = ConfigManager()
        cm.set("_TestSection", "key1", "val1")
        cm.set("_TestSection", "key2", "val2")

        # 确认已设置
        assert cm.get("_TestSection", "key1") == "val1"

        # 清除
        cm.clear_section("_TestSection")

        # 清除后应返回 default
        assert cm.get("_TestSection", "key1", default="gone") == "gone"
        assert cm.get("_TestSection", "key2", default="gone") == "gone"

    def test_validate_range(self):
        """超出范围的值应引发 ConfigValidationError"""
        cm = ConfigManager()

        # EEG.mode_idx 范围: 0 ~ 5
        # 超出上限
        with pytest.raises(ConfigValidationError):
            cm.set("EEG", "mode_idx", 10)

        # 超出下限
        with pytest.raises(ConfigValidationError):
            cm.set("EEG", "mode_idx", -1)

        # EEG.calib_win 范围: 0.1 ~ 60.0
        with pytest.raises(ConfigValidationError):
            cm.set("EEG", "calib_win", 0.01)

        with pytest.raises(ConfigValidationError):
            cm.set("EEG", "calib_win", 100.0)

        # 合法值不应抛异常
        cm.set("EEG", "mode_idx", 3)
        assert cm.get("EEG", "mode_idx", type_hint=int) == 3
