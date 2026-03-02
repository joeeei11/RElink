# -*- coding: utf-8 -*-
"""
测试 core.models.CSP 模块。
"""

import sys
import os

import numpy as np
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.models import CSP


class TestCSP:
    """CSP (Common Spatial Pattern) 特征提取测试"""

    def test_csp_fit_two_classes(self, sample_csp_data):
        """基本 fit/transform 流程：2 类数据应正常训练和提取特征"""
        X, y = sample_csp_data
        csp = CSP(n_components=4, backend='vectorized')
        csp.fit(X, y)

        assert csp.filters_ is not None
        assert csp.filters_.shape == (4, 8)  # (n_components, n_channels)

        features = csp.transform(X)
        assert features.shape == (40, 4)  # (n_trials, n_components)
        assert np.all(np.isfinite(features))

    def test_csp_components_orthogonal(self, sample_csp_data):
        """验证 CSP 空间滤波器的行向量之间近似正交"""
        X, y = sample_csp_data
        csp = CSP(n_components=4, backend='vectorized')
        csp.fit(X, y)

        W = csp.filters_  # (4, 8)
        # 计算滤波器之间的内积矩阵
        gram = W @ W.T  # (4, 4)

        # 对角线元素不为零 (滤波器有非零范数)
        for i in range(4):
            assert abs(gram[i, i]) > 1e-10, f"滤波器 {i} 范数为零"

        # 非对角线元素应远小于对角线元素 (近似正交)
        for i in range(4):
            for j in range(i + 1, 4):
                off_diag = abs(gram[i, j])
                diag_geom_mean = np.sqrt(abs(gram[i, i] * gram[j, j]))
                # 归一化后的内积 (cosine similarity) 应较小
                if diag_geom_mean > 1e-10:
                    cos_sim = off_diag / diag_geom_mean
                    assert cos_sim < 0.5, \
                        f"滤波器 {i} 和 {j} 的余弦相似度 {cos_sim:.3f} 过高"

    def test_csp_transform_output_shape(self, sample_csp_data):
        """验证输出形状为 (n_trials, n_components)"""
        X, y = sample_csp_data
        for n_comp in [2, 4, 6]:
            csp = CSP(n_components=n_comp)
            csp.fit(X, y)
            features = csp.transform(X)
            assert features.shape == (X.shape[0], n_comp), \
                f"n_components={n_comp} 时输出形状不正确: {features.shape}"

    def test_csp_transform_single_trial(self, sample_csp_data):
        """单次试次 (2D 输入) 应自动扩展维度并返回 (1, n_components)"""
        X, y = sample_csp_data
        csp = CSP(n_components=4)
        csp.fit(X, y)

        single_trial = X[0]  # shape: (8, 500)
        features = csp.transform(single_trial)
        assert features.shape == (1, 4)
        assert np.all(np.isfinite(features))

    def test_csp_different_n_components(self, sample_csp_data):
        """测试不同 n_components (2, 4, 6) 均能正常工作"""
        X, y = sample_csp_data
        for n_comp in [2, 4, 6]:
            csp = CSP(n_components=n_comp)
            csp.fit(X, y)

            assert csp.filters_.shape[0] == n_comp
            assert csp.filters_.shape[1] == X.shape[1]  # n_channels

            features = csp.transform(X)
            assert features.shape == (X.shape[0], n_comp)
            # 特征值应是 log-variance，通常为负值但应有限
            assert np.all(np.isfinite(features))

    def test_csp_fit_requires_2_classes(self):
        """仅 1 类或 3 类标签应抛出 ValueError"""
        rng = np.random.RandomState(99)
        X = rng.randn(30, 8, 500)

        # 1 类
        csp1 = CSP()
        with pytest.raises(ValueError, match="2 classes"):
            csp1.fit(X, np.zeros(30))

        # 3 类
        csp3 = CSP()
        y3 = np.array([0] * 10 + [1] * 10 + [2] * 10)
        with pytest.raises(ValueError, match="2 classes"):
            csp3.fit(X, y3)

    def test_csp_transform_before_fit_raises(self):
        """未 fit 就调用 transform 应抛出 RuntimeError"""
        csp = CSP(n_components=4)
        X_dummy = np.random.randn(5, 8, 500)
        with pytest.raises(RuntimeError, match="not fitted"):
            csp.transform(X_dummy)

    def test_csp_vectorized_vs_loop(self, sample_csp_data):
        """两种后端应产生相似的特征分布 (类间可区分性相当)"""
        X, y = sample_csp_data

        csp_vec = CSP(n_components=4, backend='vectorized')
        csp_vec.fit(X, y)
        feat_vec = csp_vec.transform(X)

        csp_loop = CSP(n_components=4, backend='loop')
        csp_loop.fit(X, y)
        feat_loop = csp_loop.transform(X)

        # 两种后端的输出形状一致
        assert feat_vec.shape == feat_loop.shape

        # 两种后端都应能区分两类数据 (各自的类间特征均值差异显著)
        for feat, name in [(feat_vec, 'vectorized'), (feat_loop, 'loop')]:
            mean_0 = feat[y == 0].mean(axis=0)
            mean_1 = feat[y == 1].mean(axis=0)
            diff = np.max(np.abs(mean_0 - mean_1))
            assert diff > 0.1, \
                f"后端 '{name}' 的两类特征差异 {diff:.4f} 过小，区分能力不足"
