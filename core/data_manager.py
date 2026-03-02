# -*- coding: utf-8 -*-
# core/data_manager.py
# 统一数据管理层：负责 SQLite 数据库交互、文件路径生成、数据持久化
# 纯 Python 实现，无 GUI 依赖，线程安全

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime
from typing import List, Dict, Optional, Any

import pandas as pd

from .constants import DATA_DIR, DB_NAME, EEG_RAW_SUBDIR


class DataManager:
    """
    数据管理单例类 (Singleton)。
    集中管理受试者信息、实验记录 (Trials) 和原始数据文件路径。
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args: Any, **kwargs: Any) -> DataManager:
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super(DataManager, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_dir: str = DATA_DIR, db_name: str = DB_NAME) -> None:
        if getattr(self, "_initialized", False):
            return

        # 初始化目录
        self.root_dir = db_dir
        self.eeg_dir = os.path.join(self.root_dir, EEG_RAW_SUBDIR)
        os.makedirs(self.root_dir, exist_ok=True)
        os.makedirs(self.eeg_dir, exist_ok=True)

        # 初始化数据库
        self.db_path = os.path.join(self.root_dir, db_name)
        # check_same_thread=False 允许在多线程中使用同一个连接（配合锁使用）
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        # 将 row_factory 设置为 Row，以便像字典一样访问列
        self.conn.row_factory = sqlite3.Row

        self._create_tables()
        self._initialized = True

    def _create_tables(self) -> None:
        """初始化表结构"""
        with self._lock:
            c = self.conn.cursor()

            # 1. 受试者表
            c.execute("""
                CREATE TABLE IF NOT EXISTS subjects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    age INTEGER,
                    gender TEXT,
                    contact TEXT,
                    dominant_hand TEXT,
                    onset_time TEXT,
                    created_at TEXT
                )
            """)

            # 2. 试次记录表 (Trials)
            c.execute("""
                CREATE TABLE IF NOT EXISTS trials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,           -- 试次发生时间
                    session_id TEXT,          -- 会话ID (通常是日期)
                    subject_id INTEGER,       -- 关联 subjects.id
                    subject_name TEXT,        -- 冗余存储方便查询
                    intended_label TEXT,      -- 真实意图 (左/右)
                    predicted_label TEXT,     -- 模型预测
                    is_success INTEGER,       -- 1=成功, 0=失败

                    -- 时间参数 (秒)
                    fix_duration REAL,
                    cue_duration REAL,
                    imag_duration REAL,
                    rest_duration REAL,

                    -- 外设状态
                    send_status INTEGER,      -- 1=发送成功, 0=失败
                    device_msg TEXT,          -- 设备反馈信息

                    -- 原始数据关联
                    raw_file_path TEXT        -- 关联的 EEG CSV 文件路径
                )
            """)
            self.conn.commit()

    def close(self) -> None:
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    # ======================================================
    # 原始数据文件管理 (File Paths)
    # ======================================================

    def get_new_eeg_file_path(self, subject_name: str, session_id: Optional[str] = None) -> str:
        """
        生成规范化的 EEG 原始数据保存路径。
        格式: data/raw_eeg/{subject}_{session}_{timestamp}.csv
        """
        if not session_id:
            session_id = datetime.now().strftime("%Y%m%d")

        timestamp = datetime.now().strftime("%H%M%S")
        # 清理文件名中的非法字符
        safe_name = "".join([c for c in subject_name if c.isalnum() or c in (' ', '_')]).strip().replace(' ', '_')

        filename = f"{safe_name}_{session_id}_{timestamp}.csv"
        return os.path.join(self.eeg_dir, filename)

    # ======================================================
    # 受试者 CRUD (Subject CRUD)
    # ======================================================

    def add_subject(
        self,
        name: str,
        age: Optional[int],
        gender: Optional[str],
        contact: Optional[str],
        dominant_hand: Optional[str],
        onset_time: Optional[str],
    ) -> int:
        with self._lock:
            c = self.conn.cursor()
            c.execute(
                "INSERT INTO subjects (name, age, gender, contact, dominant_hand, onset_time, created_at) VALUES (?,?,?,?,?,?,?)",
                (name, age, gender, contact, dominant_hand, onset_time, datetime.now().isoformat())
            )
            self.conn.commit()
            return c.lastrowid

    def update_subject(self, subject_id: int, **kwargs: Any) -> None:
        with self._lock:
            sets = ", ".join(f"{k}=?" for k in kwargs)
            vals = list(kwargs.values()) + [subject_id]
            c = self.conn.cursor()
            c.execute(f"UPDATE subjects SET {sets} WHERE id=?", vals)
            self.conn.commit()

    def delete_subject(self, subject_id: int) -> None:
        with self._lock:
            c = self.conn.cursor()
            c.execute("DELETE FROM subjects WHERE id=?", (subject_id,))
            self.conn.commit()

    def get_subjects(self) -> List[Dict[str, Any]]:
        with self._lock:
            c = self.conn.cursor()
            c.execute("SELECT id, name, age, gender, contact, dominant_hand, onset_time FROM subjects ORDER BY id")
            return [dict(row) for row in c.fetchall()]

    def get_subject(self, subject_id: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            c = self.conn.cursor()
            c.execute("SELECT id, name, age, gender, contact, dominant_hand, onset_time FROM subjects WHERE id=?", (subject_id,))
            row = c.fetchone()
            return dict(row) if row else None

    # ======================================================
    # 试次记录 (Trials)
    # ======================================================

    def insert_trial(self, **kwargs: Any) -> int:
        with self._lock:
            keys = list(kwargs.keys())
            vals = list(kwargs.values())
            placeholders = ",".join(["?"] * len(keys))
            columns = ",".join(keys)
            c = self.conn.cursor()
            c.execute(f"INSERT INTO trials ({columns}) VALUES ({placeholders})", vals)
            self.conn.commit()
            return c.lastrowid

    def get_trials_df(self) -> pd.DataFrame:
        with self._lock:
            return pd.read_sql_query("SELECT * FROM trials ORDER BY id DESC", self.conn)