# -*- coding: utf-8 -*-
"""
测试 core.dsp 模块：butter_filter, notch_filter, compute_psd。
"""

import sys
import os

import numpy as np
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.dsp import butter_filter, notch_filter, compute_psd


class TestButterFilter:
    """Butterworth 滤波器测试"""

    def test_butter_filter_lowpass(self):
        """低通滤波：仅设置 f_high，f_low=None，应衰减高频分量"""
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        # 5Hz 低频信号 + 80Hz 高频信号
        sig = np.sin(2 * np.pi * 5 * t) + np.sin(2 * np.pi * 80 * t)

        filtered = butter_filter(sig, fs, f_low=None, f_high=30.0)

        assert filtered.shape == sig.shape
        # 跳过滤波器暂态 (前 0.5 秒)
        steady = filtered[int(0.5 * fs):]
        # 低通后 80Hz 分量应被强烈衰减，信号幅度接近 5Hz 分量 (~1.0)
        assert np.max(np.abs(steady)) < 1.5

    def test_butter_filter_highpass(self):
        """高通滤波：仅设置 f_low，f_high=None，应衰减低频分量"""
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        # 2Hz 低频基线漂移 + 30Hz 正常信号
        sig = 5.0 * np.sin(2 * np.pi * 2 * t) + np.sin(2 * np.pi * 30 * t)

        filtered = butter_filter(sig, fs, f_low=8.0, f_high=None)

        assert filtered.shape == sig.shape
        # 跳过暂态
        steady = filtered[int(0.5 * fs):]
        # 高通后 2Hz 的大幅度分量 (5.0) 应被去除，剩余幅度约 1.0
        assert np.max(np.abs(steady)) < 2.5

    def test_butter_filter_bandpass_removes_noise(self):
        """带通 5-15Hz：10Hz 信号应通过，高低频噪声应被去除"""
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        # 纯 10Hz 信号
        pure_10hz = np.sin(2 * np.pi * 10 * t)
        # 加上 2Hz 漂移 + 60Hz 工频噪声
        sig = pure_10hz + 2.0 * np.sin(2 * np.pi * 2 * t) + np.sin(2 * np.pi * 60 * t)

        filtered = butter_filter(sig, fs, f_low=5.0, f_high=15.0)

        # 取稳态段
        steady_start = int(0.5 * fs)
        steady_filtered = filtered[steady_start:]
        steady_pure = pure_10hz[steady_start:]

        # 带通滤波后应接近纯 10Hz 信号
        # 计算相关系数
        corr = np.corrcoef(steady_filtered, steady_pure)[0, 1]
        assert corr > 0.95, f"相关系数 {corr:.3f} 过低，10Hz 信号未被良好保留"

    def test_butter_filter_various_orders(self):
        """测试不同阶数 (2, 4, 6) 均能正常运行且输出合理"""
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        sig = np.sin(2 * np.pi * 10 * t) + 0.5 * np.sin(2 * np.pi * 60 * t)

        for order in [2, 4, 6]:
            filtered = butter_filter(sig, fs, f_low=5.0, f_high=30.0, order=order)
            assert filtered.shape == sig.shape
            assert np.all(np.isfinite(filtered)), f"order={order} 产生了非有限值"
            # 滤波后信号应合理 (不会爆炸)
            assert np.max(np.abs(filtered)) < 5.0, f"order={order} 幅值异常"


class TestNotchFilter:
    """陷波滤波器测试"""

    def test_notch_filter_removes_50hz(self):
        """注入 50Hz 噪声后，陷波应将其显著衰减"""
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        noise_50 = np.sin(2 * np.pi * 50 * t)
        sig = np.sin(2 * np.pi * 10 * t) + noise_50

        filtered = notch_filter(sig, fs, freq=50.0)

        # 利用 PSD 验证 50Hz 分量的衰减
        from scipy.signal import welch
        _, pxx_before = welch(sig, fs=fs, nperseg=128)
        f_after, pxx_after = welch(filtered, fs=fs, nperseg=128)

        # 找到 50Hz 对应的频率 bin
        idx_50 = np.argmin(np.abs(f_after - 50.0))
        # 50Hz 处的功率应被大幅衰减 (至少 10 倍 / 10dB)
        assert pxx_after[idx_50] < pxx_before[idx_50] * 0.1, \
            "50Hz 处功率未被充分衰减"

    def test_notch_filter_preserves_other_freqs(self):
        """10Hz 纯信号经 50Hz 陷波后应基本不受影响"""
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        sig = np.sin(2 * np.pi * 10 * t)

        filtered = notch_filter(sig, fs, freq=50.0)

        # 跳过暂态
        steady_start = int(0.2 * fs)
        steady_orig = sig[steady_start:]
        steady_filt = filtered[steady_start:]

        # 相关系数应接近 1.0
        corr = np.corrcoef(steady_orig, steady_filt)[0, 1]
        assert corr > 0.99, f"10Hz 信号被陷波改变过多，相关系数 {corr:.4f}"


class TestComputePSD:
    """PSD 计算测试"""

    def test_compute_psd_peak_frequency(self):
        """验证 PSD 峰值出现在注入频率处"""
        fs = 250.0
        t = np.arange(0, 4, 1.0 / fs)  # 4 秒数据，提高频率分辨率
        target_freq = 20.0
        sig = np.sin(2 * np.pi * target_freq * t)

        f, pxx = compute_psd(sig, fs, nperseg=256)

        peak_idx = np.argmax(pxx)
        detected_freq = f[peak_idx]
        assert abs(detected_freq - target_freq) < 2.0, \
            f"PSD 峰值频率 {detected_freq:.1f}Hz 偏离目标 {target_freq}Hz 过远"

    def test_compute_psd_output_shape(self, sample_eeg_data):
        """验证多通道输入的 PSD 输出形状"""
        fs = 250.0
        nperseg = 128

        # 单通道
        f1, pxx1 = compute_psd(sample_eeg_data[:, 0], fs, nperseg=nperseg)
        assert f1.ndim == 1
        assert pxx1.ndim == 1
        assert len(f1) == len(pxx1)
        # Welch 方法输出长度 = nperseg // 2 + 1
        expected_len = nperseg // 2 + 1
        assert len(f1) == expected_len

        # 多通道 (n_samples, n_channels) — 沿 axis=0
        f2, pxx2 = compute_psd(sample_eeg_data, fs, nperseg=nperseg, axis=0)
        assert f2.ndim == 1
        assert len(f2) == expected_len
        # pxx2 应为 (n_freq, n_channels)
        assert pxx2.shape == (expected_len, sample_eeg_data.shape[1])

    def test_compute_psd_different_nperseg(self):
        """不同 nperseg 值应产生不同的频率分辨率"""
        fs = 250.0
        t = np.arange(0, 4, 1.0 / fs)
        sig = np.sin(2 * np.pi * 10 * t)

        results = {}
        for nperseg in [64, 128, 256]:
            f, pxx = compute_psd(sig, fs, nperseg=nperseg)
            results[nperseg] = (f, pxx)
            assert len(f) == nperseg // 2 + 1
            assert np.all(pxx >= 0), f"nperseg={nperseg} 产生了负 PSD 值"

        # nperseg 越大，频率分辨率越高 (频率间隔越小)
        df_64 = results[64][0][1] - results[64][0][0]
        df_256 = results[256][0][1] - results[256][0][0]
        assert df_256 < df_64, "更大的 nperseg 应产生更高的频率分辨率"
