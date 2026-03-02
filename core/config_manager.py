# -*- coding: utf-8 -*-
# core/config_manager.py
# 全局配置管理器 (Configuration Persistence Layer)
# 职责：统一管理所有模块的持久化参数，防止重启后设置丢失。
# 架构：基于 PyQt5.QSettings 的单例封装
# 增强：集成 config_schema 进行默认值查找和类型/范围验证

from __future__ import annotations

import logging
import threading
from PyQt5.QtCore import QSettings
from typing import Any, Optional

from core.config_schema import CONFIG_SCHEMA, get_schema_field

_log = logging.getLogger("NeuroPilot.Config")


class ConfigValidationError(ValueError):
    """配置验证失败时抛出的异常。"""
    pass


class ConfigManager:
    """
    配置管理单例类。
    使用 QSettings (注册表/INI) 进行持久化存储。
    集成 CONFIG_SCHEMA 提供默认值查找和写入时类型/范围校验。

    Usage:
        cfg = ConfigManager()
        cfg.set("EEG", "port", "COM3")
        port = cfg.get("EEG", "port")          # 无需 default，自动从 schema 查找
        port = cfg.get("EEG", "port", "COM1")   # 显式 default 优先
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args: Any, **kwargs: Any) -> ConfigManager:
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super(ConfigManager, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return

        # 组织名称, 应用名称 (决定注册表路径或INI文件名)
        self.settings = QSettings("NeuroPilot", "SystemConfig")
        self._initialized = True

    # ----------------------------------------------------------
    # Validation
    # ----------------------------------------------------------

    @staticmethod
    def validate(section: str, key: str, value: Any) -> Any:
        """
        根据 CONFIG_SCHEMA 验证 value 的类型和范围。

        :param section: 模块名 (如 'EEG', 'Device', 'ML')
        :param key: 参数名
        :param value: 待验证的值
        :return: 验证通过后的 value (可能经过类型转换)
        :raises ConfigValidationError: 类型不匹配或超出范围时
        """
        field = get_schema_field(section, key)
        if field is None:
            # schema 中未定义的键，不做验证，直接通过
            return value

        # --- 类型检查 ---
        expected = field.type_hint
        if not isinstance(value, expected):
            # 尝试兼容性转换 (例如 int -> float)
            try:
                value = expected(value)
            except (TypeError, ValueError) as e:
                raise ConfigValidationError(
                    f"[{section}/{key}] 类型错误: 期望 {expected.__name__}, "
                    f"实际 {type(value).__name__} ({value!r})"
                ) from e

        # --- 范围检查 (仅对数值类型) ---
        if expected in (int, float):
            if field.min_val is not None and value < field.min_val:
                raise ConfigValidationError(
                    f"[{section}/{key}] 值 {value} 小于最小值 {field.min_val}"
                )
            if field.max_val is not None and value > field.max_val:
                raise ConfigValidationError(
                    f"[{section}/{key}] 值 {value} 大于最大值 {field.max_val}"
                )

        return value

    # ----------------------------------------------------------
    # set / get
    # ----------------------------------------------------------

    def set(self, section: str, key: str, value: Any) -> None:
        """
        保存配置项 (写入前自动验证)。
        :param section: 模块名 (如 'EEG', 'Device', 'ML')
        :param key: 参数名
        :param value: 参数值 (支持 int, float, bool, str)
        :raises ConfigValidationError: 验证失败时 (值不会被写入)
        """
        # 验证 (验证失败会抛出异常，阻止写入)
        try:
            value = self.validate(section, key, value)
        except ConfigValidationError as e:
            _log.warning("配置验证失败，拒绝写入: %s", e)
            raise

        self.settings.beginGroup(section)
        self.settings.setValue(key, value)
        self.settings.endGroup()
        # 立即同步到磁盘，防止崩溃丢失
        self.settings.sync()

    def get(self, section: str, key: str, default: Any = None, type_hint: Optional[type] = None) -> Any:
        """
        读取配置项。
        当调用方未指定 default 时，自动从 CONFIG_SCHEMA 查找默认值。
        :param section: 模块名
        :param key: 参数名
        :param default: 默认值 (当键不存在时返回)；若为 None 则查找 schema
        :param type_hint: 强制类型转换 (如 int, bool, float)；若为 None 则查找 schema
        :return: 配置值
        """
        # --- Schema 回退: 当调用方未提供 default / type_hint 时从 schema 填充 ---
        schema_field = get_schema_field(section, key)
        if default is None and schema_field is not None:
            default = schema_field.default
        if type_hint is None and schema_field is not None:
            type_hint = schema_field.type_hint

        self.settings.beginGroup(section)

        # QSettings.value() 第二个参数是默认值
        val = self.settings.value(key, default)
        self.settings.endGroup()

        if val is None:
            return default

        # 智能类型转换
        try:
            if type_hint is not None:
                if type_hint == bool:
                    # 处理布尔值的特殊情况 (QSettings 可能存为 'true'/'false')
                    if isinstance(val, str):
                        return val.lower() == 'true'
                    return bool(val)
                elif type_hint == int:
                    return int(val)
                elif type_hint == float:
                    return float(val)
                elif type_hint == str:
                    return str(val)
                else:
                    return type_hint(val)

            # 如果没有 type_hint，QSettings 通常会自动推断，但有时会返回字符串
            # 这里做一个简单的自动修正
            if isinstance(default, bool) and isinstance(val, str):
                return val.lower() == 'true'
            if isinstance(default, int) and isinstance(val, str):
                return int(val)
            if isinstance(default, float) and isinstance(val, str):
                return float(val)

        except Exception:
            # 转换失败则返回默认值
            return default

        return val

    def clear_section(self, section: str) -> None:
        """清空某个模块的所有配置"""
        self.settings.beginGroup(section)
        self.settings.remove("")
        self.settings.endGroup()


# 全局单例实例，供外部直接 import
# from core.config_manager import cfg
cfg = ConfigManager()