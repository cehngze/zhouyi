"""
辅助函数
"""

import json
from pathlib import Path
from typing import Any

from zhouyi.config import DATA_DIR


def load_json(file_path: str | Path) -> Any:
    """加载 JSON 数据文件"""
    path = Path(file_path)
    if not path.is_absolute():
        path = DATA_DIR / path
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data: Any, file_path: str | Path):
    """保存 JSON 数据文件"""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_engine_data_dir(engine_id: str) -> Path:
    """获取术数引擎数据目录"""
    return DATA_DIR / engine_id


def format_ganzhi(gan: str, zhi: str) -> str:
    """格式化干支"""
    return f"{gan}{zhi}"


def lunar_month_to_name(month: int, is_leap: bool = False) -> str:
    """农历月份转中文"""
    names = ["正", "二", "三", "四", "五", "六",
             "七", "八", "九", "十", "冬", "腊"]
    name = names[month - 1] if 1 <= month <= 12 else str(month)
    if is_leap:
        name = "闰" + name
    return name + "月"


def shichen_to_name(shichen: int) -> str:
    """时辰序号转名称 (1-12)"""
    names = ["子时", "丑时", "寅时", "卯时", "辰时", "巳时",
             "午时", "未时", "申时", "酉时", "戌时", "亥时"]
    if 1 <= shichen <= 12:
        return names[shichen - 1]
    return ""
