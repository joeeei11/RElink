# -*- coding: utf-8 -*-
"""
冒烟测试：验证核心模块可导入且基本功能正常。
不依赖 GUI，不启动 QApplication。
"""

import sys
import os
import numpy as np
import pytest

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ============================================================
# 1. 模块导入测试
# ============================================================

class TestImports:
    """验证核心模块可正常导入"""

    def test_import_dsp(self):
        from core.dsp import butter_filter, notch_filter, compute_psd

    def test_import_models(self):
        from core.models import CSP

    def test_import_config_manager(self):
        from core.config_manager import ConfigManager

    def test_import_data_manager(self):
        from core.data_manager import DataManager


# ============================================================
# 2. DSP 函数测试
# ============================================================

class TestDSP:
    """测试信号处理函数"""

    def test_butter_filter_bandpass(self):
        """带通滤波：10Hz 信号通过 8-30Hz 带通"""
        from core.dsp import butter_filter
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        # 10Hz 信号 + 60Hz 噪声
        sig = np.sin(2 * np.pi * 10 * t) + 0.5 * np.sin(2 * np.pi * 60 * t)
        filtered = butter_filter(sig, fs, f_low=8.0, f_high=30.0)
        assert filtered.shape == sig.shape
        # 滤波后 60Hz 分量应被显著衰减
        # 取稳态部分（跳过前 0.5 秒的滤波器过渡）
        steady = filtered[int(0.5 * fs):]
        assert np.max(np.abs(steady)) < 1.5  # 10Hz 幅值约 1.0

    def test_butter_filter_empty(self):
        """空数据应原样返回"""
        from core.dsp import butter_filter
        data = np.array([])
        result = butter_filter(data, 250.0, f_low=8.0, f_high=30.0)
        assert result.size == 0

    def test_butter_filter_invalid_params(self):
        """无效参数应原样返回"""
        from core.dsp import butter_filter
        data = np.random.randn(100)
        # f_low >= f_high
        result = butter_filter(data, 250.0, f_low=30.0, f_high=8.0)
        np.testing.assert_array_equal(result, data)
        # 无频率参数
        result = butter_filter(data, 250.0)
        np.testing.assert_array_equal(result, data)

    def test_notch_filter(self):
        """陷波滤波：去除 50Hz"""
        from core.dsp import notch_filter
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        sig = np.sin(2 * np.pi * 10 * t) + np.sin(2 * np.pi * 50 * t)
        filtered = notch_filter(sig, fs, freq=50.0)
        assert filtered.shape == sig.shape

    def test_notch_filter_empty(self):
        """空数据应原样返回"""
        from core.dsp import notch_filter
        result = notch_filter(np.array([]), 250.0)
        assert result.size == 0

    def test_compute_psd(self):
        """PSD 计算：结果形状和值应合理"""
        from core.dsp import compute_psd
        fs = 250.0
        t = np.arange(0, 2, 1.0 / fs)
        sig = np.sin(2 * np.pi * 10 * t)
        f, pxx = compute_psd(sig, fs, nperseg=128)
        assert len(f) == len(pxx)
        assert len(f) > 0
        assert np.all(pxx >= 0)  # PSD 非负
        # 10Hz 处应有峰值
        peak_idx = np.argmax(pxx)
        assert abs(f[peak_idx] - 10.0) < 3.0  # 允许 ±3Hz 误差

    def test_compute_psd_empty(self):
        """空数据应返回空数组"""
        from core.dsp import compute_psd
        f, pxx = compute_psd(np.array([]), 250.0)
        assert f.size == 0
        assert pxx.size == 0

    def test_compute_psd_short_data(self):
        """数据短于 nperseg 时自动调整"""
        from core.dsp import compute_psd
        sig = np.random.randn(64)
        f, pxx = compute_psd(sig, 250.0, nperseg=512)
        assert len(f) > 0


# ============================================================
# 3. CSP 模型测试
# ============================================================

class TestCSP:
    """测试 CSP 特征提取"""

    def _make_synthetic_data(self, n_trials=40, n_channels=8, n_samples=500):
        """生成合成两类数据"""
        rng = np.random.RandomState(42)
        X = rng.randn(n_trials, n_channels, n_samples).astype(np.float64)
        y = np.array([0] * (n_trials // 2) + [1] * (n_trials // 2))
        # 为两类添加不同的空间模式
        X[y == 0, 0, :] *= 3.0  # 第一类：通道0方差大
        X[y == 1, 1, :] *= 3.0  # 第二类：通道1方差大
        return X, y

    def test_csp_fit_transform_vectorized(self):
        """vectorized 后端的 fit 和 transform"""
        from core.models import CSP
        X, y = self._make_synthetic_data()
        csp = CSP(n_components=4, backend='vectorized')
        csp.fit(X, y)
        assert csp.filters_ is not None
        assert csp.filters_.shape == (4, 8)
        features = csp.transform(X)
        assert features.shape == (40, 4)
        assert np.all(np.isfinite(features))

    def test_csp_fit_transform_loop(self):
        """loop 后端的 fit 和 transform"""
        from core.models import CSP
        X, y = self._make_synthetic_data()
        csp = CSP(n_components=4, backend='loop')
        csp.fit(X, y)
        assert csp.filters_ is not None
        assert csp.filters_.shape == (4, 8)
        features = csp.transform(X)
        assert features.shape == (40, 4)

    def test_csp_single_trial_transform(self):
        """单次输入（2D）应自动扩维"""
        from core.models import CSP
        X, y = self._make_synthetic_data()
        csp = CSP(n_components=4)
        csp.fit(X, y)
        single = X[0]  # (n_channels, n_samples)
        features = csp.transform(single)
        assert features.shape == (1, 4)

    def test_csp_not_fitted_raises(self):
        """未 fit 时 transform 应抛出异常"""
        from core.models import CSP
        csp = CSP()
        with pytest.raises(RuntimeError):
            csp.transform(np.random.randn(1, 8, 500))

    def test_csp_wrong_ndim_raises(self):
        """非 3D 输入应抛出 ValueError"""
        from core.models import CSP
        csp = CSP()
        with pytest.raises(ValueError):
            csp.fit(np.random.randn(10, 8), np.zeros(10))

    def test_csp_wrong_classes_raises(self):
        """非两类输入应抛出 ValueError"""
        from core.models import CSP
        csp = CSP()
        X = np.random.randn(30, 8, 500)
        y = np.array([0] * 10 + [1] * 10 + [2] * 10)
        with pytest.raises(ValueError):
            csp.fit(X, y)


# ============================================================
# 4. ConfigManager 单例测试
# ============================================================

class TestConfigManager:
    """测试配置管理器（需要 QApplication 环境，这里仅测试单例模式）"""

    def test_singleton_pattern(self):
        """ConfigManager 应为单例"""
        from core.config_manager import ConfigManager
        a = ConfigManager()
        b = ConfigManager()
        assert a is b


# ============================================================
# 5. DataManager 测试
# ============================================================

class TestDataManager:
    """测试数据管理器（使用临时数据库）"""

    def test_create_tables(self, tmp_path):
        """测试建表功能"""
        # 重置单例以便使用临时路径
        from core.data_manager import DataManager
        DataManager._instance = None
        DataManager._initialized = False

        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        try:
            # 检查 subjects 表存在
            cursor = dm.conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='subjects'")
            assert cursor.fetchone() is not None

            # 检查 trials 表存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='trials'")
            assert cursor.fetchone() is not None
        finally:
            dm.close()
            # 清理单例
            DataManager._instance = None
            DataManager._initialized = False

    def test_get_new_eeg_file_path(self, tmp_path):
        """测试 EEG 文件路径生成"""
        from core.data_manager import DataManager
        DataManager._instance = None
        DataManager._initialized = False

        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        try:
            path = dm.get_new_eeg_file_path("张三", "20260302")
            assert "raw_eeg" in path
            assert "20260302" in path
            assert path.endswith(".csv")
            # 特殊字符应被清理
            path2 = dm.get_new_eeg_file_path("Test User!@#")
            assert "!" not in os.path.basename(path2)
        finally:
            dm.close()
            DataManager._instance = None
            DataManager._initialized = False
