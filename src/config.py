"""
配置管理模块

集中管理应用配置，包括微信包名等常量
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional

# 默认配置
DEFAULT_CONFIG = {
    "wechat": {
        "package": "com.tencent.mm",
        "tools_package": "com.tencent.mm:toolsmp",
        "activity": ".ui.LauncherUI"
    },
    "paths": {
        "data_dir": "data",
        "moments_dir": "data/moments",
        "media_dir": "data/media",
        "calibration_file": "data/calibration.json"
    },
    "adb": {
        "screenshot_path": "/sdcard/screenshot.png",
        "local_screenshot": "/tmp/screenshot.png",
        "timeout": 30
    },
    "ocr": {
        "model_storage_path": "src/models/easyocr",
        "confidence_threshold": 0.5
    },
    "navigation": {
        "click_wait": 1.5,
        "swipe_wait": 0.5,
        "max_retries": 3,
        "retry_interval": 2
    }
}


class Config:
    """配置管理类"""

    _instance: Optional['Config'] = None
    _config: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance

    def _load_config(self):
        """加载配置"""
        # 首先加载默认配置
        self._config = DEFAULT_CONFIG.copy()

        # 尝试加载用户配置文件
        config_path = Path("config.json")
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    self._merge_config(self._config, user_config)
            except Exception:
                pass

    def _merge_config(self, base: Dict, overlay: Dict):
        """合并配置"""
        for key, value in overlay.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键，支持点号分隔，如 "wechat.package"
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def get_wechat_package(self) -> str:
        """获取微信包名"""
        return self.get("wechat.package", "com.tencent.mm")

    def get_wechat_tools_package(self) -> str:
        """获取微信工具包名"""
        return self.get("wechat.tools_package", "com.tencent.mm:toolsmp")

    def get_path(self, path_key: str) -> str:
        """获取路径配置"""
        return self.get(f"paths.{path_key}", "")

    def reload(self):
        """重新加载配置"""
        self._load_config()


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取配置实例"""
    global _config
    if _config is None:
        _config = Config()
    return _config


def get_wechat_package() -> str:
    """便捷函数：获取微信包名"""
    return get_config().get_wechat_package()


def get_wechat_tools_package() -> str:
    """便捷函数：获取微信工具包名"""
    return get_config().get_wechat_tools_package()