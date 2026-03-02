# -*- coding: utf-8 -*-
# core/event_bus.py
# 中央事件总线：集中管理跨模块信号通信

import logging
from PyQt5.QtCore import QObject, pyqtSignal


class EventBus(QObject):
    """
    中央事件总线（单例）。
    所有跨模块通信通过此总线路由，替代 main.py 中的直连逻辑。

    使用方式:
        bus = EventBus.instance()
        bus.log_message.connect(my_handler)
        bus.log_message.emit("EEG", "INFO", "连接成功")
    """

    # === 范式/试验事件 ===
    stage_changed = pyqtSignal(str, int)            # (阶段名, 阶段索引)
    trial_started = pyqtSignal(str, str, float, float, float, float)  # (用户, 意图, fix, cue, imag, rest)
    trial_result = pyqtSignal(str, bool)             # (预测结果, 是否成功)

    # === 设备事件 ===
    device_send_result = pyqtSignal(bool, str)       # (发送成功, 消息)
    device_feedback = pyqtSignal(str)                 # 设备反馈文本

    # === 日志事件 ===
    log_message = pyqtSignal(str, str, str)           # (来源, 级别, 消息)

    _instance = None

    def __init__(self):
        super().__init__()

    @classmethod
    def instance(cls):
        """获取单例实例"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset(cls):
        """重置单例（用于测试）"""
        cls._instance = None
