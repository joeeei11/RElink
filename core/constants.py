# -*- coding: utf-8 -*-
# core/constants.py
# 集中管理全局常量，避免魔法数字和硬编码路径

# ===================================================================
# Paths (路径)
# ===================================================================
DATA_DIR = "data"
DB_NAME = "neuro_pilot.db"
LOG_DIR = "logs"
LOG_FILE = "neuro_pilot.log"
EEG_RAW_SUBDIR = "raw_eeg"          # 相对于 DATA_DIR
MODELS_SUBDIR = "data/models"
USERS_FILE = "data/users.json"

# ===================================================================
# EEG Defaults (脑电默认参数)
# ===================================================================
DEFAULT_SAMPLE_RATE = 250            # 默认采样率 (Hz)
DEFAULT_N_CHANNELS = 8               # 默认通道数
TCP_SAMPLE_RATE = 1000               # NeuSenW TCP 模式采样率
TCP_N_CHANNELS = 9                   # NeuSenW TCP 模式通道数
TCP_PACK_POINTS = 40                 # TCP 模式每包采样点数

# ===================================================================
# Filters (滤波器参数)
# ===================================================================
DEFAULT_NOTCH_FREQ = 50.0            # 工频陷波频率 (Hz)
DEFAULT_BANDPASS_LOW = 8.0           # 带通滤波低截止 (Hz)
DEFAULT_BANDPASS_HIGH = 30.0         # 带通滤波高截止 (Hz)

# ===================================================================
# Network (网络参数)
# ===================================================================
DEFAULT_TCP_HOST = "127.0.0.1"
DEFAULT_TCP_PORT = 8712              # NeuSenW TCP 默认端口
DEFAULT_UDP_HOST = "0.0.0.0"         # UDP 默认监听地址
DEFAULT_UDP_PORT = 8888              # UDP 默认端口
DEFAULT_DEVICE_TCP_PORT = 8080       # 外设 WiFi 控制默认端口
DEFAULT_BAUD_RATE = 115200           # 默认串口波特率

# ===================================================================
# Timers (定时器间隔, 毫秒)
# ===================================================================
CHART_REFRESH_INTERVAL = 33          # ~30 FPS 波形刷新
DEMO_STEP_INTERVAL = 20             # 演示模式数据生成间隔
DEVICE_POLL_INTERVAL = 50           # 外设轮询间隔 (20 Hz)
PREDICT_INTERVAL = 500              # 在线预测间隔
FPS_STAT_INTERVAL = 1000            # 数据流速率统计间隔

# ===================================================================
# Display (显示参数)
# ===================================================================
DEFAULT_WIN_SEC = 5.0                # 默认时间窗口 (秒)
DEFAULT_SCALE_FACTOR = 50.0          # 默认垂直缩放 (uV)
DEFAULT_CHANNEL_MAP = "Fz, C3, Cz, C4, Pz, O1, O2, P3"

# ===================================================================
# Buffer (缓冲区)
# ===================================================================
RING_BUFFER_SECONDS = 10             # 环形缓冲区长度 (秒)

# ===================================================================
# Assets (资源)
# ===================================================================
LEFT_GIF_DEFAULT = "assets/left_hand_grasp.gif"
RIGHT_GIF_DEFAULT = "assets/right_hand_grasp.gif"
