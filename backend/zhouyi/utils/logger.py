"""
日志兼容层
当 loguru 不可用时回退到标准 logging
"""

try:
    from loguru import logger
except ImportError:
    import logging
    import sys

    _std_logger = logging.getLogger("zhouyi")
    _std_logger.setLevel(logging.DEBUG)
    if not _std_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        ))
        _std_logger.addHandler(handler)

    class _LoggerShim:
        """loguru 的简化替代"""
        def _log(self, level, msg, *args, **kwargs):
            getattr(_std_logger, level)(msg, *args, **kwargs)

        def debug(self, msg, *args, **kwargs):
            self._log("debug", msg, *args, **kwargs)

        def info(self, msg, *args, **kwargs):
            self._log("info", msg, *args, **kwargs)

        def warning(self, msg, *args, **kwargs):
            self._log("warning", msg, *args, **kwargs)

        def error(self, msg, *args, **kwargs):
            self._log("error", msg, *args, **kwargs)

        def critical(self, msg, *args, **kwargs):
            self._log("critical", msg, *args, **kwargs)

    logger = _LoggerShim()
