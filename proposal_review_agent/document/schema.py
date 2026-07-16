"""开题报告数据结构定义"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Reference:
    """参考文献条目"""
    raw_text: str                          # 原始文本
    index: int                             # 序号
    ref_type: str = ""                     # 类型: J/M/D/C/R/P/S/N/电子文献
    authors: str = ""                      # 作者
    title: str = ""                        # 题目
    source: str = ""                       # 期刊名/出版社/保存单位
    year: str = ""                         # 出版年份
    is_foreign: bool = False               # 是否为外文文献


@dataclass
class ProposalData:
    """开题报告结构化数据"""
    # 原始文本
    raw_text: str = ""

    # 论文题目
    title: str = ""

    # 一、研究的现状及其意义
    research_status: str = ""       # 研究现状
    research_significance: str = "" # 研究意义

    # 二、研究目标、研究内容和拟解决的关键问题
    research_goal: str = ""         # 研究目标
    research_content: str = ""      # 研究内容
    key_problems: str = ""          # 拟解决的关键问题

    # 三、研究的基本思路和方法、技术路线、实验方案及可行性分析
    basic_methods: str = ""         # 基本思路和方法
    technical_route: str = ""       # 技术路线
    feasibility_analysis: str = ""  # 可行性分析

    # 四、研究计划及进度安排
    schedule: str = ""

    # 五、参考文献
    references: list[Reference] = field(default_factory=list)

    # 元信息
    student_name: str = ""
    student_id: str = ""
    major: str = ""
    department: str = ""
    advisor: str = ""

    @property
    def title_length(self) -> int:
        """等效中文字数: 每个汉字/标点 = 1, 每2个英文字母/数字 = 1"""
        import math
        cn = 0
        en = 0
        for c in self.title:
            if '一' <= c <= '鿿' or '　' <= c <= '〿' or '＀' <= c <= '￯':
                cn += 1
            elif c.isascii() and (c.isalpha() or c.isdigit()):
                en += 1
            elif c in '+-*/=<>()[]{}':
                en += 1
            else:
                cn += 1  # 中文标点、空格等
        return cn + math.ceil(en / 2)

    @property
    def reference_count(self) -> int:
        """参考文献总数"""
        return len(self.references)

    @property
    def foreign_reference_count(self) -> int:
        """外文文献数量"""
        return sum(1 for r in self.references if r.is_foreign)

    @property
    def sections(self) -> dict:
        """返回所有章节的存在状态"""
        return {
            "论文题目": bool(self.title),
            "研究现状": bool(self.research_status),
            "研究意义": bool(self.research_significance),
            "研究目标": bool(self.research_goal),
            "研究内容": bool(self.research_content),
            "关键问题": bool(self.key_problems),
            "基本思路和方法": bool(self.basic_methods),
            "技术路线": bool(self.technical_route),
            "可行性分析": bool(self.feasibility_analysis),
            "进度安排": bool(self.schedule),
            "参考文献": len(self.references) > 0,
        }
