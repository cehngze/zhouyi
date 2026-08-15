"""系统设置 — 主题、偏好、数据管理"""


class SystemSettings:
    """系统设置管理器"""

    DEFAULT_SETTINGS = {
        "theme": "auto",           # auto / light / dark
        "language": "zh-CN",       # zh-CN / zh-TW / en
        "calendar_type": "solar",  # solar / lunar
        "default_engine": "zhouyi",
        "chart_style": "classic",  # classic / modern
        "font_size": "medium",     # small / medium / large
        "auto_save": True,
        "data_dir": "",
    }

    def __init__(self):
        self._settings = self.DEFAULT_SETTINGS.copy()

    def get(self, key: str = None):
        """获取设置"""
        if key:
            return self._settings.get(key)
        return self._settings.copy()

    def set(self, key: str, value):
        """修改设置"""
        if key in self.DEFAULT_SETTINGS:
            self._settings[key] = value
            return True
        return False

    def update(self, settings: dict):
        """批量更新设置"""
        for k, v in settings.items():
            self.set(k, v)

    def reset(self):
        """重置为默认设置"""
        self._settings = self.DEFAULT_SETTINGS.copy()


system_settings = SystemSettings()
