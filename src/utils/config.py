"""載入設定：YAML + .env"""

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent.parent
CONFIG_PATH = PROJECT_ROOT / "config" / "settings.yaml"


def load_config() -> dict:
    """載入 settings.yaml 並合併環境變數"""
    load_dotenv(PROJECT_ROOT / ".env")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 環境變數覆蓋
    config["proxy"] = {
        "base_url": os.getenv("PROXY_BASE_URL", "http://localhost:3456/v1"),
        "api_key": os.getenv("PROXY_API_KEY", ""),
        "model": os.getenv("PROXY_MODEL", "openai/gpt-4o"),
    }
    config["youtube_api_key"] = os.getenv("YOUTUBE_API_KEY", "")
    config["gemini_api_key"] = os.getenv("GEMINI_API_KEY", "")
    config["whisper_model"] = os.getenv("WHISPER_MODEL", "base")

    return config
