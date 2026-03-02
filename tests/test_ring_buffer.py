# -*- coding: utf-8 -*-
"""
测试 core.eeg_worker.RingBuffer 模块。
RingBuffer 是纯 Python/NumPy 类，无需 QApplication。
"""

import sys
import os

import numpy as np
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# RingBuffer 定义在 eeg_worker.py 中，但它本身不依赖 Qt
# 需要隔离导入以避免 PyQt5 顶层 import 的副作用
# 我们使用 importlib 来选择性导入 RingBuffer 类
import importlib
import types


def _import_ring_buffer():
    """
    从 eeg_worker.py 中仅导入 RingBuffer 类，
    避免触发 QObject/QThread 等 Qt 依赖。
    """
    import numpy as _np

    # 直接读取 RingBuffer 的源码并在隔离环境中执行
    rb_path = os.path.join(PROJECT_ROOT, "core", "eeg_worker.py")
    with open(rb_path, "r", encoding="utf-8") as f:
        source = f.read()

    # 提取 RingBuffer 类定义 (从 "class RingBuffer" 到下一个顶层 class)
    lines = source.split("\n")
    start = None
    end = None
    for i, line in enumerate(lines):
        if line.startswith("class RingBuffer"):
            start = i
        elif start is not None and (line.startswith("class ") and "RingBuffer" not in line):
            end = i
            break
    if start is not None:
        if end is None:
            end = len(lines)
        rb_source = "\n".join(lines[start:end])
        # 创建隔离的命名空间执行
        ns = {"np": _np, "Optional": None, "__builtins__": __builtins__}
        # 添加 typing
        from typing import Optional
        ns["Optional"] = Optional
        exec(rb_source, ns)
        return ns["RingBuffer"]

    raise ImportError("无法从 eeg_worker.py 中提取 RingBuffer 类")


RingBuffer = _import_ring_buffer()


class TestRingBuffer:
    """RingBuffer 环形缓冲区测试套件"""

    def test_init_zeros(self):
        """新创建的 buffer 应全为零"""
        rb = RingBuffer(n_channels=4, maxlen=100)
        assert rb.buf.shape == (100, 4)
        assert np.all(rb.buf == 0.0)
        assert rb.idx == 0
        assert rb.full is False

    def test_append_single_row(self):
        """追加单行数据 (1D array)"""
        rb = RingBuffer(n_channels=3, maxlen=10)
        row = np.array([1.0, 2.0, 3.0], dtype=np.float32)
        rb.append(row)

        assert rb.idx == 1
        np.testing.assert_array_almost_equal(rb.buf[0], [1.0, 2.0, 3.0])

    def test_append_multiple_rows(self):
        """追加多行数据 (2D batch)"""
        rb = RingBuffer(n_channels=2, maxlen=10)
        batch = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]], dtype=np.float32)
        rb.append(batch)

        assert rb.idx == 3
        result = rb.get_last(3)
        assert result is not None
        np.testing.assert_array_almost_equal(result, batch)

    def test_get_last_not_enough_data(self):
        """请求的数据量超过已有数据时应返回 None"""
        rb = RingBuffer(n_channels=4, maxlen=100)
        # 只追加 5 行
        rb.append(np.ones((5, 4), dtype=np.float32))

        # 请求 10 行 — 不够
        result = rb.get_last(10)
        assert result is None

    def test_get_last_exact(self):
        """请求恰好等于已有数据量时应返回正确数据"""
        rb = RingBuffer(n_channels=2, maxlen=100)
        data = np.arange(20, dtype=np.float32).reshape(10, 2)
        rb.append(data)

        result = rb.get_last(10)
        assert result is not None
        np.testing.assert_array_almost_equal(result, data)

    def test_wrap_around(self):
        """缓冲区满后应正确环绕"""
        rb = RingBuffer(n_channels=1, maxlen=5)

        # 先填满 5 个
        for i in range(5):
            rb.append(np.array([[float(i)]]))

        assert rb.idx == 5 or (rb.idx == 0 and rb.full)

        # 再追加 2 个 (应环绕覆盖位置 0 和 1)
        rb.append(np.array([[10.0]]))
        rb.append(np.array([[11.0]]))

        assert rb.full is True
        # get_last(5) 应返回: [2, 3, 4, 10, 11]
        result = rb.get_last(5)
        assert result is not None
        expected = np.array([[2.0], [3.0], [4.0], [10.0], [11.0]])
        np.testing.assert_array_almost_equal(result, expected)

    def test_overwrite(self):
        """追加数据超过 maxlen 时应只保留最后 maxlen 条"""
        rb = RingBuffer(n_channels=1, maxlen=5)

        # 一次性追加 8 行数据 (超过 maxlen=5)
        data = np.arange(8, dtype=np.float32).reshape(8, 1)
        rb.append(data)

        assert rb.full is True
        result = rb.get_last(5)
        assert result is not None
        # 应该保留最后 5 条: [3, 4, 5, 6, 7]
        expected = np.array([[3.0], [4.0], [5.0], [6.0], [7.0]])
        np.testing.assert_array_almost_equal(result, expected)

    def test_get_last_after_wrap(self):
        """环绕后 get_last 应正确拼接首尾数据"""
        rb = RingBuffer(n_channels=2, maxlen=6)

        # 写入 4 行
        batch1 = np.array([[1, 2], [3, 4], [5, 6], [7, 8]], dtype=np.float32)
        rb.append(batch1)

        # 再写入 4 行 (总共 8 行，maxlen=6，会环绕)
        batch2 = np.array([[9, 10], [11, 12], [13, 14], [15, 16]], dtype=np.float32)
        rb.append(batch2)

        assert rb.full is True

        # 请求最后 6 行: 应该是 [5,6], [7,8], [9,10], [11,12], [13,14], [15,16]
        result = rb.get_last(6)
        assert result is not None
        expected = np.array([
            [5, 6], [7, 8], [9, 10], [11, 12], [13, 14], [15, 16]
        ], dtype=np.float32)
        np.testing.assert_array_almost_equal(result, expected)

        # 请求最后 3 行
        result3 = rb.get_last(3)
        assert result3 is not None
        expected3 = np.array([[11, 12], [13, 14], [15, 16]], dtype=np.float32)
        np.testing.assert_array_almost_equal(result3, expected3)
