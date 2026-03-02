# -*- coding: utf-8 -*-
"""
测试 core.data_manager.DataManager 模块。
使用临时数据库，避免影响真实数据。
"""

import sys
import os
import threading

import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.data_manager import DataManager


@pytest.fixture(autouse=True)
def reset_singleton():
    """每个测试前后重置 DataManager 单例状态"""
    DataManager._instance = None
    DataManager._initialized = False
    yield
    # 清理
    if DataManager._instance is not None:
        try:
            DataManager._instance.close()
        except Exception:
            pass
    DataManager._instance = None
    DataManager._initialized = False


class TestDataManager:
    """DataManager 测试套件"""

    def test_singleton_pattern(self, tmp_path):
        """验证 DataManager 是单例模式"""
        dm1 = DataManager(db_dir=str(tmp_path), db_name="test.db")
        dm2 = DataManager(db_dir=str(tmp_path), db_name="test.db")
        assert dm1 is dm2

    def test_create_tables(self, tmp_path):
        """初始化后 subjects 和 trials 表应存在"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        cursor = dm.conn.cursor()

        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='subjects'"
        )
        assert cursor.fetchone() is not None, "subjects 表不存在"

        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='trials'"
        )
        assert cursor.fetchone() is not None, "trials 表不存在"

    def test_add_subject(self, tmp_path):
        """add_subject 应返回正整数 ID"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        sid = dm.add_subject(
            name="张三",
            age=25,
            gender="男",
            contact="13800000000",
            dominant_hand="右",
            onset_time="2026-01-01",
        )
        assert isinstance(sid, int)
        assert sid > 0

    def test_get_subjects(self, tmp_path):
        """get_subjects 应返回包含正确键的字典列表"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        dm.add_subject(name="Alice", age=30, gender="F",
                       contact="alice@test.com", dominant_hand="right",
                       onset_time=None)
        dm.add_subject(name="Bob", age=28, gender="M",
                       contact="bob@test.com", dominant_hand="left",
                       onset_time=None)

        subjects = dm.get_subjects()
        assert isinstance(subjects, list)
        assert len(subjects) == 2

        expected_keys = {"id", "name", "age", "gender", "contact",
                         "dominant_hand", "onset_time"}
        for s in subjects:
            assert isinstance(s, dict)
            assert expected_keys.issubset(s.keys()), \
                f"缺少键: {expected_keys - s.keys()}"

        names = [s["name"] for s in subjects]
        assert "Alice" in names
        assert "Bob" in names

    def test_update_subject(self, tmp_path):
        """更新受试者名称后应能查询到新名称"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        sid = dm.add_subject(name="OldName", age=20, gender="M",
                             contact="", dominant_hand="right",
                             onset_time=None)

        dm.update_subject(sid, name="NewName", age=21)

        subject = dm.get_subject(sid)
        assert subject is not None
        assert subject["name"] == "NewName"
        assert subject["age"] == 21

    def test_delete_subject(self, tmp_path):
        """删除后受试者应不可查询"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        sid = dm.add_subject(name="ToDelete", age=25, gender="F",
                             contact="", dominant_hand="left",
                             onset_time=None)

        # 确认存在
        assert dm.get_subject(sid) is not None

        # 删除
        dm.delete_subject(sid)

        # 确认已删除
        assert dm.get_subject(sid) is None
        subjects = dm.get_subjects()
        assert all(s["id"] != sid for s in subjects)

    def test_insert_trial(self, tmp_path):
        """insert_trial 应返回正整数 ID 且数据可查"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")

        trial_id = dm.insert_trial(
            timestamp="2026-03-02T10:00:00",
            session_id="20260302",
            subject_id=1,
            subject_name="TestUser",
            intended_label="left",
            predicted_label="left",
            is_success=1,
            fix_duration=2.0,
            cue_duration=1.5,
            imag_duration=4.0,
            rest_duration=2.0,
            send_status=1,
            device_msg="OK",
            raw_file_path="/data/raw_eeg/test.csv",
        )
        assert isinstance(trial_id, int)
        assert trial_id > 0

    def test_get_trials_df(self, tmp_path):
        """get_trials_df 应返回 pandas DataFrame"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")

        # 插入两条试次
        dm.insert_trial(
            timestamp="2026-03-02T10:00:00",
            session_id="20260302",
            subject_id=1,
            subject_name="User1",
            intended_label="left",
            predicted_label="right",
            is_success=0,
        )
        dm.insert_trial(
            timestamp="2026-03-02T10:01:00",
            session_id="20260302",
            subject_id=1,
            subject_name="User1",
            intended_label="right",
            predicted_label="right",
            is_success=1,
        )

        df = dm.get_trials_df()
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert "intended_label" in df.columns
        assert "predicted_label" in df.columns

    def test_get_new_eeg_file_path(self, tmp_path):
        """生成的文件路径应包含受试者名称、日期，且以 .csv 结尾"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")

        path = dm.get_new_eeg_file_path("张三", "20260302")
        assert isinstance(path, str)
        assert path.endswith(".csv")
        assert "20260302" in path
        assert "raw_eeg" in path

        # 特殊字符应被清理
        path_special = dm.get_new_eeg_file_path("Test User!@#$%")
        basename = os.path.basename(path_special)
        assert "!" not in basename
        assert "@" not in basename
        assert "#" not in basename

    def test_concurrent_writes(self, tmp_path):
        """5 个线程同时插入数据，不应报错"""
        dm = DataManager(db_dir=str(tmp_path), db_name="test.db")
        errors = []

        def worker(thread_idx):
            try:
                for i in range(10):
                    dm.add_subject(
                        name=f"Thread{thread_idx}_Subject{i}",
                        age=20 + i,
                        gender="M",
                        contact=f"t{thread_idx}_{i}@test.com",
                        dominant_hand="right",
                        onset_time=None,
                    )
            except Exception as e:
                errors.append((thread_idx, str(e)))

        threads = [threading.Thread(target=worker, args=(t,)) for t in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0, f"并发写入错误: {errors}"

        # 验证所有记录都被成功写入
        subjects = dm.get_subjects()
        assert len(subjects) == 50, f"期望 50 条记录，实际 {len(subjects)} 条"
