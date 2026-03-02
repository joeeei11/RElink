<div align="center">

# 🧠 NeuroPilot

**脑机接口康复系统 | Brain-Computer Interface Rehabilitation System**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![PyQt5](https://img.shields.io/badge/PyQt5-5.15%2B-41CD52?style=flat-square&logo=qt&logoColor=white)](https://riverbankcomputing.com/software/pyqt/)
[![Fluent Design](https://img.shields.io/badge/Fluent_Design-QFluentWidgets-0078D4?style=flat-square&logo=windows&logoColor=white)](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.2%2B-F7931E?style=flat-square&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

*基于运动想象的实时 EEG 分类与外设控制平台*

</div>

---

## 目录

- [项目简介](#-项目简介)
- [核心功能](#-核心功能)
- [系统截图](#-系统截图)
- [技术架构](#-技术架构)
- [快速开始](#-快速开始)
- [模块说明](#-模块说明)
- [EEG 采集模式](#-eeg-采集模式)
- [机器学习流程](#-机器学习流程)
- [项目结构](#-项目结构)
- [配置说明](#-配置说明)
- [贡献指南](#-贡献指南)

---

## 🎯 项目简介

NeuroPilot 是一套面向**运动功能康复研究**的桌面脑机接口（BCI）应用系统。用户通过运动想象（Motor Imagery）控制意图，系统实时采集 EEG 信号，经 CSP 特征提取和机器学习分类后，驱动外部康复设备执行对应动作。

### 应用场景

| 场景 | 说明 |
|------|------|
| 🏥 **康复研究** | 脑卒中/脊髓损伤患者运动功能评估 |
| 🧪 **BCI 实验** | 运动想象范式标准化采集与分析 |
| 🤖 **外设控制** | 基于意图驱动机械臂/功能性电刺激设备 |
| 📊 **算法验证** | 多算法离线对比与在线部署测试 |

---

## ✨ 核心功能

### 实时 EEG 采集与可视化
- 支持 **6 种采集模式**：演示 / 串口 / 蓝牙 / TCP / UDP / LSL
- **30 FPS** 实时多通道波形显示（pyqtgraph 高性能渲染）
- 自动陷波（50 Hz）+ 带通滤波（8–30 Hz）在线处理
- 数据流速率监控，实时显示有效采样率（Hz）

### 运动想象范式
- 标准四阶段范式：**注视点 → 方向提示 → 运动想象 → 休息**
- 全部阶段时长可独立配置（0.1 s ~ 30 s）
- GIF 动画刺激呈现 + 阶段进度指示条
- 试次结果实时反馈（准确率统计）

### 在线分类
- **CSP**（共空间模式）特征提取
- 在线投票机制（多帧预测聚合）
- 支持 SVM / KNN 实时分类器

### 离线机器学习训练
- 5 种算法：SVM-RBF / SVM-Linear / KNN / Logistic Regression / Random Forest
- 自动 **Grid Search** + **分层 K 折交叉验证**
- 可视化：混淆矩阵 / ROC 曲线 / 学习曲线 / 算法对比
- 可选预处理：StandardScaler / SelectKBest / PCA
- 训练在独立后台线程执行，UI 全程响应

### 外设控制
- 支持串口 / 蓝牙 RFCOMM / WiFi TCP 三种协议
- 自动/手动发送模式，严格模式（仅成功预测时发送）
- 实时接收反馈显示

### 数据管理
- SQLite 统一数据库（线程安全）
- 受试者信息 CRUD 管理
- 试次记录完整存储（含时间、参数、结果、EEG 文件路径）
- EEG 数据导出为标准 CSV

---

## 🖥️ 系统截图

> *界面基于 PyQt-Fluent-Widgets，采用 Windows 11 Fluent Design 风格*

| 模块 | 功能 |
|------|------|
| **仪表盘** | 实时多通道波形 + FFT 频谱 + 系统状态卡片 |
| **脑电采集** | 多模态连接配置 + 校准流程 + 在线预测 |
| **运动范式** | 可视化刺激呈现 + 范式控制 + 结果历史 |
| **外设控制** | 多协议连接 + 指令发送 + 调试日志 |
| **模型训练** | 数据导入 + 算法选择 + 四图可视化 |
| **数据分析** | 试次记录表 + EEG 回放 + 频谱分析 |
| **调试控制台** | 实时 TX/RX 流量 + 协议解析 + 手动发送 |

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                    UI 层 (PyQt5 主线程)                       │
│  仪表盘  │  EEG采集  │  运动范式  │  外设控制  │  ML训练  │…  │
├─────────────────────────────────────────────────────────────┤
│                    事件总线 (EventBus)                        │
│         pyqtSignal 路由：日志 / 范式 / 试次 / 设备事件         │
├────────────────┬────────────────┬────────────────────────────┤
│  EEG 采集线程  │  ML 训练线程  │  外设 I/O 定时器 (20Hz)     │
│ AcquisitionThread│ TrainWorker │  DeviceBackend               │
├────────────────┴────────────────┴────────────────────────────┤
│                    Core 算法层                                │
│  DSP (滤波/PSD)  │  CSP 特征提取  │  sklearn 分类器           │
├─────────────────────────────────────────────────────────────┤
│                    持久化层                                   │
│  SQLite (DataManager)  │  QSettings (ConfigManager)  │  CSV  │
└─────────────────────────────────────────────────────────────┘
```

### 技术选型

| 层次 | 技术 | 用途 |
|------|------|------|
| UI 框架 | PyQt5 + QFluentWidgets | 界面渲染，Fluent Design 风格 |
| 实时绘图 | pyqtgraph | 30 FPS 波形显示 |
| 离线绘图 | matplotlib | 混淆矩阵、ROC、学习曲线 |
| 信号处理 | NumPy + SciPy | 滤波、FFT、PSD |
| 特征提取 | 自实现 CSP | 广义特征值分解 |
| 机器学习 | scikit-learn | 分类、网格搜索、评估 |
| 数据存储 | SQLite3 + pandas | 试次记录、受试者管理 |
| 配置持久化 | QSettings | 跨平台注册表/INI 存储 |
| 认证安全 | SHA-256 + salt | 密码哈希，无明文存储 |
| 硬件通信 | pyserial / pybluez / pylsl | 多协议外设接入 |

---

## 🚀 快速开始

### 环境要求

- Python **3.10+**
- Windows 10/11（推荐）或 Linux（蓝牙功能仅 Windows/Linux）

### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/joeeei11/-V1.0.git
cd NeuroPilot-V1.0

# 2. 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

# 3. 安装核心依赖
pip install -r requirements.txt

# 4. 安装可选硬件依赖（按需）
pip install pyserial   # 串口支持
pip install pylsl      # LSL 流支持
```

### 启动

```bash
python main.py
```

**首次启动**将自动：
- 创建 `data/` 目录和 SQLite 数据库
- 生成默认账户（用户名：`admin`，密码：`admin123`）
- 创建 `logs/` 目录

> ⚠️ **安全提示**：首次登录后请立即修改默认密码（当前版本通过修改 `data/users.json` 实现）

### 快速体验（无硬件）

启动后选择 **演示模式**（仪表盘默认开启），系统将生成模拟 EEG 波形，可完整体验范式控制、在线预测和数据记录功能，无需任何硬件设备。

---

## 📦 模块说明

### UI 模块

| 模块文件 | 页面名称 | 核心功能 |
|---------|---------|---------|
| `dashboard_module.py` | 仪表盘 | 实时波形、FFT频谱、系统状态总览 |
| `eeg_module.py` | 脑电采集 | 连接配置、校准采集、在线预测控制 |
| `task_module.py` | 运动范式 | 范式配置、刺激呈现、试次管理 |
| `device_control.py` | 外设控制 | 多协议连接、指令发送、反馈显示 |
| `ml_module.py` | 模型训练 | 离线训练、超参搜索、可视化评估 |
| `data_module.py` | 数据分析 | 试次记录、EEG回放、频谱分析 |
| `debug_module.py` | 调试控制台 | 实时流量监控、手动协议调试 |
| `subject_manager.py` | 受试者管理 | 受试者信息CRUD |
| `log_module.py` | 系统日志 | 结构化日志聚合显示 |

### Core 模块

| 模块文件 | 职责 |
|---------|------|
| `core/constants.py` | 全局常量（路径、参数、定时器）|
| `core/event_bus.py` | 中央事件总线（单例，跨模块解耦）|
| `core/config_manager.py` | 配置持久化（QSettings + Schema验证）|
| `core/config_schema.py` | 27个配置项的类型/范围/默认值定义 |
| `core/data_manager.py` | SQLite 数据管理（线程安全单例）|
| `core/auth.py` | 用户认证（SHA-256 + salt）|
| `core/eeg_worker.py` | EEG采集引擎（RingBuffer + 多模式）|
| `core/dsp.py` | 信号处理（滤波、PSD）|
| `core/models.py` | CSP 特征提取器 |
| `core/chart_utils.py` | 公共Matplotlib画布工具 |

---

## 📡 EEG 采集模式

| 模式 | 依赖 | 适用设备 | 参数 |
|------|------|---------|------|
| **演示** | — | — | 自动生成 8 通道模拟数据 |
| **串口** | pyserial | 蓝牙串口适配器、UART 设备 | COM 口 + 波特率 |
| **蓝牙** | pybluez | 蓝牙 EEG 设备 | MAC 地址 |
| **TCP** | — | NeuSenW、OpenBCI WiFi | IP + 端口 |
| **UDP** | — | 自定义 UDP 流 | IP + 端口 |
| **LSL** | pylsl | 任何 LSL 兼容设备 | 自动发现 |

**TCP 模式协议**（NeuSenW 私有协议）：
- 帧头：`0xAA 0xAA`
- 每帧：40 个采样点 × 9 通道（1000 Hz）

---

## 🔬 机器学习流程

```
训练数据 (CSV)
    │
    ▼
特征工程 Pipeline:
  StandardScaler（可选）
    → SelectKBest/f_classif（可选，前 k 个特征）
    → PCA（可选，降至 n 维）
    → 分类器
    │
    ▼
GridSearchCV（分层 K 折，默认 5 折）
    │
    ▼
评估可视化:
  ├─ 混淆矩阵
  ├─ ROC 曲线 + AUC
  ├─ 学习曲线（训练/验证 Score vs 样本数）
  └─ 算法对比（5 种算法 CV 均值柱状图）
    │
    ▼
模型保存: data/models/<算法>_<时间戳>.pkl
```

**在线预测流程**（EEG 采集中）：

```
实时数据 → RingBuffer（环形缓冲，10s）
    → 每 500ms 取最新窗口
    → CSP 滤波 → Log-Variance 特征
    → 分类器 predict
    → 多帧投票聚合 → 输出意图标签
    → 外设控制（自动发送 L/R 指令）
```

---

## 📁 项目结构

```
NeuroPilot/
├── main.py                   # 应用入口 & 主窗口
├── login_dialog.py           # 登录界面
├── dashboard_module.py       # 仪表盘（实时波形）
├── eeg_module.py             # 脑电采集面板
├── task_module.py            # 运动范式面板
├── device_control.py         # 外设控制面板
├── ml_module.py              # 模型训练面板
├── data_module.py            # 数据分析面板
├── debug_module.py           # 调试控制台
├── subject_manager.py        # 受试者管理
├── log_module.py             # 系统日志
│
├── core/                     # 核心业务逻辑（无 GUI 依赖）
│   ├── constants.py          # 全局常量
│   ├── event_bus.py          # 中央事件总线
│   ├── config_manager.py     # 配置管理
│   ├── config_schema.py      # 配置 Schema
│   ├── auth.py               # 用户认证
│   ├── data_manager.py       # 数据管理（SQLite）
│   ├── eeg_worker.py         # EEG 采集引擎
│   ├── dsp.py                # 信号处理算法
│   ├── models.py             # CSP 模型
│   └── chart_utils.py        # 图表工具
│
├── tests/                    # 单元测试（pytest）
│   ├── conftest.py
│   ├── test_smoke.py
│   ├── test_dsp.py
│   ├── test_models.py
│   ├── test_data_manager.py
│   ├── test_ring_buffer.py
│   └── test_config_manager.py
│
├── 修改建议/                  # UI & 功能改进建议文档
├── 技术手册/                  # 完整技术手册
├── assets/                   # GIF 刺激材料
├── requirements.txt          # 依赖清单
└── README.md
```

---

## ⚙️ 配置说明

所有配置通过 `ConfigManager` 持久化存储（Windows 注册表 / Linux INI），重启后自动恢复。

| 配置节 | 键 | 默认值 | 说明 |
|-------|-----|-------|------|
| `EEG` | `mode_idx` | `0` | 采集模式（0=演示 … 5=LSL） |
| `EEG` | `tcp_ip` | `127.0.0.1` | TCP/UDP 服务器 IP |
| `EEG` | `tcp_port` | `8712` | TCP/UDP 端口 |
| `EEG` | `calib_win` | `1.0` | 校准窗口时长（秒） |
| `Device` | `ip` | `192.168.4.1` | 外设 WiFi IP |
| `Device` | `auto_send` | `True` | 预测后自动发送指令 |
| `Device` | `strict_mode` | `True` | 仅预测成功时发送 |
| `ML` | `algo_idx` | `0` | 算法（0=SVM-RBF … 4=RF） |
| `ML` | `cv` | `5` | 交叉验证折数 |
| `ML` | `split` | `0.2` | 测试集比例 |

---

## 🧪 运行测试

```bash
# 运行全部测试
python -m pytest tests/ -v

# 运行特定模块测试
python -m pytest tests/test_dsp.py -v
python -m pytest tests/test_models.py -v

# 查看覆盖率（需安装 pytest-cov）
pip install pytest-cov
python -m pytest tests/ --cov=core --cov-report=term-missing
```

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

**开发规范**：
- 新增功能请先在 Issue 中讨论方案
- Core 层严禁引入 PyQt5（保持纯算法层可测试性）
- 新增配置项须在 `core/config_schema.py` 中注册 `ConfigField`
- 提交前确保 `pytest tests/` 全部通过
- 日志使用 `logging.getLogger("NeuroPilot.<模块名>")`，禁止 `print()`

**分支策略**：
- `main`：稳定发布版
- `feature/<功能名>`：新功能开发
- `fix/<问题描述>`：Bug 修复

---

## 📄 许可证

本项目采用 [MIT License](LICENSE) 开源协议。

---

<div align="center">

**NeuroPilot** — 让意念驱动康复

*Built with ❤️ using Python & PyQt5*

</div>
