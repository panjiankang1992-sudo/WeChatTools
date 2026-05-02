"""
配置管理组件
支持:
- JSON 配置文件读取
- 默认值支持
- 键值对访问: Config.get("key", "default")
"""

import json
import os
from pathlib import Path
from typing import Any, Optional


class Config:
    """配置管理器"""

    _instance = None
    _config = {}
    _config_file = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def load(cls, config_file: str = "config.json") -> None:
        """
        加载配置文件

        Args:
            config_file: 配置文件路径，相对于项目根目录
        """
        cls._config_file = config_file

        # 尝试从项目根目录加载
        if not os.path.isabs(config_file):
            # 相对于当前工作目录
            config_path = Path(config_file)
        else:
            config_path = Path(config_file)

        if config_path.exists():
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    cls._config = json.load(f)
            except json.JSONDecodeError as e:
                print(f"配置文件 JSON 解析失败: {e}, 使用空配置")
                cls._config = {}
        else:
            # 配置文件不存在，使用空配置
            cls._config = {}

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键名，支持点号分隔的嵌套键 (如 "log.max_files")
            default: 默认值，当键不存在时返回

        Returns:
            配置值或默认值

        Example:
            from utils.config import Config

            # 加载配置
            Config.load("config.json")

            # 获取配置
            log_dir = Config.get("log_dir", "log")
            max_files = Config.get("log_max_files", 10)
            nested = Config.get("database.host", "localhost")
        """
        if not cls._config:
            cls.load()  # 自动加载默认配置文件

        # 支持嵌套键 (如 "log.max_files")
        keys = key.split(".")
        value = cls._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    @classmethod
    def set(cls, key: str, value: Any) -> None:
        """
        设置配置值

        Args:
            key: 配置键名
            value: 配置值
        """
        cls._config[key] = value

    @classmethod
    def get_all(cls) -> dict:
        """获取所有配置"""
        return cls._config.copy()

    @classmethod
    def save(cls, config_file: Optional[str] = None) -> None:
        """
        保存配置到文件

        Args:
            config_file: 配置文件路径，默认为加载时的路径
        """
        if config_file is None:
            config_file = cls._config_file

        if config_file is None:
            raise ValueError("未指定配置文件路径")

        config_path = Path(config_file)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(cls._config, f, indent=2, ensure_ascii=False)


# 便捷函数
_config_instance = Config()


def get(key: str, default: Any = None) -> Any:
    """便捷函数: 获取配置值"""
    return Config.get(key, default)


def load(config_file: str = "config.json") -> None:
    """便捷函数: 加载配置"""
    Config.load(config_file)
