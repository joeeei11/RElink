# -*- coding: utf-8 -*-
"""
共享 pytest fixtures，供所有测试模块使用。
"""

import sys
import os

import numpy as np
import pytest

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


@pytest.fixture
def sample_eeg_data():
    """
    生成合成 EEG 数据。
    返回 np.ndarray, shape (250, 8)，相当于 1 秒 @ 250Hz、8 通道。
    包含 10Hz alpha 节律 + 微弱高斯白噪声。
    """
    rng = np.random.RandomState(42)
    fs = 250.0
    n_samples = 250
    n_channels = 8
    t = np.arange(n_samples) / fs

    data = np.zeros((n_samples, n_channels), dtype=np.float64)
    for ch in range(n_channels):
        # 每个通道略微不同的频率和相位
        freq = 10.0 + ch * 0.5
        phase = rng.uniform(0, 2 * np.pi)
        data[:, ch] = np.sin(2 * np.pi * freq * t + phase) + rng.randn(n_samples) * 0.1

    return data


@pytest.fixture
def temp_db(tmp_path):
    """
    创建一个基于临时目录的 DataManager 实例，使用独立的 SQLite 数据库。
    测试结束后自动清理单例状态。
    """
    from core.data_manager import DataManager

    # 重置单例
    DataManager._instance = None
    DataManager._initialized = False

    dm = DataManager(db_dir=str(tmp_path), db_name="test.db")

    yield dm

    # 清理
    dm.close()
    DataManager._instance = None
    DataManager._initialized = False


@pytest.fixture
def sample_csp_data():
    """
    生成适合 CSP fit/transform 的带标签 EEG 试次数据。
    返回 (X, y)：
      X: shape (40, 8, 500) — 40 trials, 8 channels, 500 samples
      y: shape (40,) — 前 20 为类 0，后 20 为类 1
    两类在不同通道上有显著方差差异，确保 CSP 可以学到有意义的滤波器。
    """
    rng = np.random.RandomState(42)
    n_trials = 40
    n_channels = 8
    n_samples = 500

    X = rng.randn(n_trials, n_channels, n_samples).astype(np.float64)
    y = np.array([0] * (n_trials // 2) + [1] * (n_trials // 2))

    # 为两类注入不同的空间模式
    X[y == 0, 0, :] *= 3.0  # 类 0：通道 0 方差显著增大
    X[y == 0, 1, :] *= 0.5  # 类 0：通道 1 方差减小
    X[y == 1, 1, :] *= 3.0  # 类 1：通道 1 方差显著增大
    X[y == 1, 0, :] *= 0.5  # 类 1：通道 0 方差减小

    return X, y
