![Language](https://img.shields.io/badge/language-Python-blue) ![License](https://img.shields.io/badge/license-MIT-green)

# proj-Python-BCI-Refactored

**RElink —— 对脑机接口系统进行模块化重构，引入 core/ 核心库与事件总线架构。**

## 功能特性

- 解耦的 core/ 核心模块（DSP、认证、配置、数据管理）
- 事件总线（EventBus）驱动的模块通信
- 改进的 EEG 信号处理与特征提取
- 统一配置 Schema 与配置管理器
- 完整 requirements.txt 依赖管理

## 快速开始

### 环境要求

- Python >= 3.10
- numpy, scipy, scikit-learn, PyQt5

### 安装步骤

```bash
git clone https://github.com/joeeei11/proj-Python-BCI-Refactored.git
cd proj-Python-BCI-Refactored
pip install -r requirements.txt
```

### 基础用法

```bash
python main.py
```
