# -*- coding: utf-8 -*-
# core/auth.py
# 用户认证模块：密码哈希与验证

import os
import json
import hashlib
import secrets
from typing import Optional, Dict

from .constants import USERS_FILE


def _hash_password(password: str, salt: str) -> str:
    """使用 SHA-256 + salt 哈希密码"""
    return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()


def hash_password(password: str) -> Dict[str, str]:
    """
    生成密码哈希和盐值。

    Returns:
        {"hash": "...", "salt": "..."}
    """
    salt = secrets.token_hex(16)
    hashed = _hash_password(password, salt)
    return {"hash": hashed, "salt": salt}


def verify_password(password: str, stored_hash: str, stored_salt: str) -> bool:
    """验证密码是否匹配"""
    return _hash_password(password, stored_salt) == stored_hash


def load_users(path: str = USERS_FILE) -> Dict[str, dict]:
    """
    加载用户数据。

    Returns:
        {username: {"hash": "...", "salt": "..."}, ...}
    """
    if not os.path.exists(path):
        return {}
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_users(users: Dict[str, dict], path: str = USERS_FILE):
    """保存用户数据"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(users, f, indent=2, ensure_ascii=False)


def create_default_users(path: str = USERS_FILE):
    """首次运行时创建默认管理员账户（密码: admin123）"""
    if os.path.exists(path):
        return
    cred = hash_password("admin123")
    users = {"admin": cred}
    save_users(users, path)
