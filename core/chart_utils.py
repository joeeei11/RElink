# -*- coding: utf-8 -*-
# core/chart_utils.py
# 公共 Matplotlib 图表工具：统一画布和样式

import matplotlib
matplotlib.rcParams['font.family'] = ['Segoe UI', 'Microsoft YaHei', 'Sans-serif']
matplotlib.rcParams['axes.unicode_minus'] = False
matplotlib.rcParams['font.size'] = 9

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class MplCanvas(FigureCanvas):
    """Matplotlib 画布封装 (适配 Light 主题)"""

    def __init__(self, width=8, height=5, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, constrained_layout=True)
        self.fig.patch.set_facecolor('white')
        super().__init__(self.fig)


class MplCanvas2x2(FigureCanvas):
    """2x2 子图画布，适配 Fluent Light 主题"""

    def __init__(self, width=10, height=8, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, constrained_layout=True)
        self.fig.patch.set_facecolor('white')

        self.ax_cm = self.fig.add_subplot(2, 2, 1)
        self.ax_roc = self.fig.add_subplot(2, 2, 2)
        self.ax_lc = self.fig.add_subplot(2, 2, 3)
        self.ax_cmp = self.fig.add_subplot(2, 2, 4)

        super().__init__(self.fig)


def style_axis(ax, title=""):
    """统一设置图表风格：去边框、柔和网格、深灰字体"""
    ax.set_title(title, fontsize=10, fontweight='bold', color='#333333', pad=10)

    # 去除顶部和右侧边框
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    # 柔和的坐标轴颜色
    ax.spines['left'].set_color('#E0E0E0')
    ax.spines['bottom'].set_color('#E0E0E0')

    # 字体颜色
    ax.tick_params(axis='x', colors='#606060', labelsize=8)
    ax.tick_params(axis='y', colors='#606060', labelsize=8)
    ax.yaxis.label.set_color('#606060')
    ax.xaxis.label.set_color('#606060')

    # 虚线网格
    ax.grid(True, linestyle='--', alpha=0.3, color='#C0C0C0')
