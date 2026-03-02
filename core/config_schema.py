# -*- coding: utf-8 -*-
# core/config_schema.py
# 配置 Schema 定义 (Configuration Schema Definition)
# 职责：集中定义所有配置键的类型、默认值、有效范围与描述信息。
# 供 ConfigManager 在 get/set 时进行默认值查找和验证。

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ConfigField:
    """单个配置项的元数据描述。"""
    default: Any
    type_hint: type
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    description: str = ""


# ============================================================
# 全局配置 Schema
# 结构: { section_name: { key_name: ConfigField, ... }, ... }
# ============================================================

CONFIG_SCHEMA: dict[str, dict[str, ConfigField]] = {

    # ----------------------------------------------------------
    # EEG 模块 (eeg_module.py)
    # ----------------------------------------------------------
    "EEG": {
        "mode_idx":     ConfigField(0, int, 0, 5,
                                    "采集模式索引 (0=演示, 1=串口, 2=蓝牙, 3=TCP, 4=UDP, 5=LSL)"),
        "port":         ConfigField("COM3", str,
                                    description="串口号"),
        "baud":         ConfigField("115200", str,
                                    description="波特率"),
        "bt_addr":      ConfigField("00:11:22:33:44:55", str,
                                    description="蓝牙 MAC 地址"),
        "tcp_ip":       ConfigField("127.0.0.1", str,
                                    description="TCP/UDP IP 地址"),
        "tcp_port":     ConfigField("8712", str,
                                    description="TCP/UDP 端口号"),
        "calib_win":    ConfigField(1.0, float, 0.1, 60.0,
                                    "校准窗口时长 (秒)"),
        "calib_count":  ConfigField(10, int, 1, 9999,
                                    "校准采集次数"),
    },

    # ----------------------------------------------------------
    # Device 模块 (device_control.py)
    # ----------------------------------------------------------
    "Device": {
        "mode_idx":     ConfigField(0, int, 0, 2,
                                    "连接模式索引 (0=串口, 1=蓝牙, 2=WiFi)"),
        "baud":         ConfigField("115200", str,
                                    description="波特率"),
        "bt_addr":      ConfigField("00:11:22:33:44:55", str,
                                    description="蓝牙 MAC 地址"),
        "ip":           ConfigField("192.168.4.1", str,
                                    description="WiFi IP 地址"),
        "tcp_port":     ConfigField("8080", str,
                                    description="WiFi TCP 端口号"),
        "auto_send":    ConfigField(True, bool,
                                    description="是否自动发送指令"),
        "strict_mode":  ConfigField(True, bool,
                                    description="严格模式 (仅预测成功时发送)"),
    },

    # ----------------------------------------------------------
    # ML 模块 (ml_module.py)
    # ----------------------------------------------------------
    "ML": {
        "target":       ConfigField("label", str,
                                    description="目标列名"),
        "features":     ConfigField("", str,
                                    description="特征列 (逗号分隔，留空自动识别)"),
        "split":        ConfigField(0.2, float, 0.1, 0.9,
                                    "测试集比例"),
        "algo_idx":     ConfigField(0, int, 0, 4,
                                    "算法索引 (0=SVM-RBF, 1=SVM-Lin, 2=KNN, 3=LR, 4=RF)"),
        "grid":         ConfigField("C=0.1,1,10; gamma=scale,auto", str,
                                    description="Grid Search 参数网格 (分号分隔)"),
        "cv":           ConfigField(5, int, 2, 20,
                                    "交叉验证折数"),
        "std":          ConfigField(True, bool,
                                    description="是否进行标准化 (StandardScaler)"),
        "kbest":        ConfigField(False, bool,
                                    description="是否启用 SelectKBest 特征选择"),
        "k":            ConfigField(20, int, 1, 9999,
                                    "SelectKBest 的 k 值"),
        "pca":          ConfigField(False, bool,
                                    description="是否启用 PCA 降维"),
        "n_pca":        ConfigField(10, int, 1, 9999,
                                    "PCA 组件数"),
    },
}


def get_schema_field(section: str, key: str) -> Optional[ConfigField]:
    """
    查找指定 section/key 的 ConfigField。
    未找到时返回 None。
    """
    sec = CONFIG_SCHEMA.get(section)
    if sec is None:
        return None
    return sec.get(key)
