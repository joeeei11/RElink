# -*- coding: utf-8 -*-
"""
测试用户认证模块
"""

import sys
import os
import json
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.auth import hash_password, verify_password, load_users, save_users, create_default_users


class TestAuth:
    """测试密码哈希和验证"""

    def test_hash_password_returns_dict(self):
        result = hash_password("test123")
        assert "hash" in result
        assert "salt" in result
        assert len(result["hash"]) == 64  # SHA-256 hex length
        assert len(result["salt"]) == 32  # 16 bytes hex

    def test_hash_password_different_salts(self):
        """同一密码应产生不同的哈希（因为 salt 不同）"""
        r1 = hash_password("test123")
        r2 = hash_password("test123")
        assert r1["hash"] != r2["hash"]
        assert r1["salt"] != r2["salt"]

    def test_verify_password_correct(self):
        cred = hash_password("mypassword")
        assert verify_password("mypassword", cred["hash"], cred["salt"]) is True

    def test_verify_password_wrong(self):
        cred = hash_password("mypassword")
        assert verify_password("wrongpassword", cred["hash"], cred["salt"]) is False

    def test_verify_password_empty(self):
        cred = hash_password("")
        assert verify_password("", cred["hash"], cred["salt"]) is True
        assert verify_password("notempty", cred["hash"], cred["salt"]) is False

    def test_save_and_load_users(self, tmp_path):
        path = str(tmp_path / "users.json")
        cred = hash_password("pass123")
        users = {"testuser": cred}
        save_users(users, path)

        loaded = load_users(path)
        assert "testuser" in loaded
        assert loaded["testuser"]["hash"] == cred["hash"]
        assert loaded["testuser"]["salt"] == cred["salt"]

    def test_load_users_nonexistent(self):
        result = load_users("nonexistent_path_xyz.json")
        assert result == {}

    def test_create_default_users(self, tmp_path):
        path = str(tmp_path / "users.json")
        create_default_users(path)

        users = load_users(path)
        assert "admin" in users
        # 默认密码是 admin123
        assert verify_password("admin123", users["admin"]["hash"], users["admin"]["salt"])

    def test_create_default_users_idempotent(self, tmp_path):
        """重复调用不应覆盖已有用户"""
        path = str(tmp_path / "users.json")
        create_default_users(path)
        original = load_users(path)

        # 再次调用不应改变文件
        create_default_users(path)
        after = load_users(path)
        assert original == after
