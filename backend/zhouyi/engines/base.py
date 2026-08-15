"""
术数引擎基类
所有术数引擎必须继承此基类并实现统一接口

接口规范:
  - get_input_schema(): 返回该引擎需要的输入参数定义
  - cast(input): 排盘/起卦
  - analyze(result): 解析分析
  - interpret(analysis, options): 根据权限生成不同层级的解读报告
  - render_chart(result): 命盘/卦象渲染数据
  - export_report(report, format): 导出报告
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class EngineInput:
    """引擎输入"""
    data: dict = field(default_factory=dict)
    question_type: str = ""           # 问事类型
    permission_level: str = "free"    # 用户权限等级


@dataclass
class EngineResult:
    """排盘结果"""
    engine_id: str = ""
    raw_data: dict = field(default_factory=dict)
    chart_data: dict = field(default_factory=dict)  # 用于渲染的数据


@dataclass
class Analysis:
    """解析分析"""
    engine_id: str = ""
    professional: str = ""   # 专业术语层
    popular: str = ""        # 通俗解读层
    educational: str = ""    # 教学解析层
    details: dict = field(default_factory=dict)


@dataclass
class Report:
    """解读报告"""
    engine_id: str = ""
    title: str = ""
    content: str = ""
    sections: list = field(default_factory=list)
    permission_level: str = "free"


class DivinationEngine(ABC):
    """术数引擎基类"""

    @property
    @abstractmethod
    def id(self) -> str:
        """引擎标识, 如 'bazi'"""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """显示名称, 如 '四柱八字'"""
        pass

    @property
    @abstractmethod
    def priority(self) -> str:
        """优先级: P0 / P1 / P2 / P3"""
        pass

    @abstractmethod
    def get_input_schema(self) -> dict:
        """
        返回该引擎需要的输入参数定义
        格式: {
            "fields": [
                {"name": "birth_date", "type": "date", "required": True, "description": "出生日期"},
                ...
            ]
        }
        """
        pass

    @abstractmethod
    def cast(self, input_data: EngineInput) -> EngineResult:
        """排盘/起卦"""
        pass

    @abstractmethod
    def analyze(self, result: EngineResult) -> Analysis:
        """解析分析"""
        pass

    @abstractmethod
    def interpret(self, analysis: Analysis,
                  permission_level: str = "free",
                  question_type: str = "") -> Report:
        """
        根据权限生成不同层级的解读报告

        权限分层:
          - free:   仅专业术语
          - paid:   专业术语 + 通俗解读
          - master: 专业术语 + 通俗解读 + 教学解析
        """
        pass

    @abstractmethod
    def render_chart(self, result: EngineResult) -> dict:
        """命盘/卦象渲染数据"""
        pass

    def export_report(self, report: Report, format: str = "text") -> Optional[bytes]:
        """
        导出报告
        format: "pdf" / "image" / "text"
        """
        from zhouyi.foundation.data_manager.exporter import exporter

        report_data = {
            "title": report.title,
            "content": report.content,
        }

        if format == "text":
            import tempfile
            path = tempfile.mktemp(suffix=".txt")
            exporter.export_text(report_data, path)
            with open(path, "rb") as f:
                return f.read()
        elif format == "pdf":
            import tempfile
            path = tempfile.mktemp(suffix=".pdf")
            exporter.export_pdf(report_data, path)
            with open(path, "rb") as f:
                return f.read()
        elif format == "image":
            import tempfile
            path = tempfile.mktemp(suffix=".svg")
            exporter.export_image({"title": report.title}, path)
            with open(path, "rb") as f:
                return f.read()

        return None

    def run(self, input_data: dict, permission_level: str = "free",
            question_type: str = "") -> dict:
        """
        一键运行完整流程: cast -> analyze -> interpret -> render_chart
        返回完整结果
        """
        engine_input = EngineInput(
            data=input_data,
            question_type=question_type,
            permission_level=permission_level,
        )

        result = self.cast(engine_input)
        analysis = self.analyze(result)
        report = self.interpret(analysis, permission_level, question_type)
        chart = self.render_chart(result)

        return {
            "engine_id": self.id,
            "engine_name": self.name,
            "result": result.raw_data,
            "chart": chart,
            "report": {
                "title": report.title,
                "content": report.content,
                "sections": report.sections,
                "permission_level": report.permission_level,
            },
        }
