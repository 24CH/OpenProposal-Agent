"""开题报告文档解析器 — 支持 DOCX 和 PDF 格式"""

import re
from pathlib import Path
from .schema import ProposalData, Reference


class DocumentParser:
    """开题报告文档解析器"""

    # 章节标题模式
    SECTION_PATTERNS = {
        "research_status": re.compile(r"(?:一|1)[、.．]\s*研究(?:的)?现状及其意义|研究(?:的)?现状"),
        "research_significance": re.compile(r"研究(?:的)?意义|选题意义"),
        "research_goal": re.compile(r"(?:二|2)[、.．]\s*研究(?:的)?目标"),
        "research_content": re.compile(r"研究(?:的)?内容"),
        "key_problems": re.compile(r"拟解决(?:的)?关键问题|关键问题"),
        "basic_methods": re.compile(r"(?:三|3)[、.．]\s*研究(?:的)?基本思路|基本思路和方法"),
        "technical_route": re.compile(r"技术路线"),
        "feasibility_analysis": re.compile(r"可行性分析"),
        "schedule": re.compile(r"(?:四|4)[、.．]\s*研究(?:的)?计划|进度安排|进度计划"),
        "references_section": re.compile(r"(?:五|5)[、.．]\s*参考(?:的)?文献|参考文献"),
    }

    # 子章节字段定义: [(field_name, [keyword_patterns])]
    # 一、章节
    MEANING_FIELDS = [
        ("research_status", ["研究现状", "国内外.*现状", "研究(?:的)?现状"]),
        ("research_significance", ["研究意义", "选题意义", "研究(?:的)?意义",
                                    "理论意义", "实践意义", "现实意义", "应用价值"]),
    ]
    # 二、章节
    GOALS_FIELDS = [
        ("research_goal", ["研究目标", "研究(?:的)?目标"]),
        ("research_content", ["研究内容", "研究(?:的)?内容"]),
        ("key_problems", ["拟解决.*关键问题", "关键问题", "拟解决.*问题"]),
    ]
    # 三、章节
    METHODS_FIELDS = [
        ("basic_methods", ["基本思路[和与]方法", "研究方法", "基本思路", "研究(?:的)?基本思路"]),
        ("technical_route", ["技术路线"]),
        ("feasibility_analysis", ["可行性分析", "实验方案"]),
    ]
    # 四、章节（可能包含技术路线、实验方案、进度安排等）
    SCHEDULE_FIELDS = [
        ("schedule", ["进度安排", "研究计划", "进度计划", "时间安排"]),
        ("technical_route", ["技术路线"]),
        ("feasibility_analysis", ["可行性分析", "实验方案"]),
    ]

    # 参考文献解析模式
    REF_PATTERN = re.compile(
        r'\[(\d+)\]\s*(.+?)(?=\[\d+\]|\Z)',
        re.DOTALL
    )

    @staticmethod
    def _is_ole2_file(path: Path) -> bool:
        """检测文件是否为 OLE2 格式（旧 .doc 文件）"""
        try:
            header = path.read_bytes()[:8]
            return header == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
        except Exception:
            return False

    @staticmethod
    def _extract_text_from_ole2(path: Path) -> str:
        """从 OLE2（旧 .doc）文件中尽力提取可读文本

        优先使用 olefile 库，否则用简单 UTF-16LE 中文提取。
        """
        try:
            import olefile
            ole = olefile.OleFileIO(str(path))
            # Word 文档的主文本流
            text_parts = []
            for stream_name in ['WordDocument', '1Table', '0Table']:
                if ole.exists(stream_name):
                    data = ole.openstream(stream_name).read()
                    # 从 UTF-16LE 流中提取中文文本段
                    chars = []
                    i = 0
                    while i < len(data) - 1:
                        cp = data[i] | (data[i+1] << 8)
                        if (0x4e00 <= cp <= 0x9fff or 0x3000 <= cp <= 0x303f or
                            0xff00 <= cp <= 0xffef or 0x20 <= cp <= 0x7e or
                            cp in (0x0d, 0x0a, 0x3001, 0x3002, 0xff0c, 0x300b, 0x300a,
                                   0x2018, 0x2019, 0x201c, 0x201d, 0x2014, 0xff1a, 0xff1b)):
                            chars.append(chr(cp))
                            i += 2
                        else:
                            i += 1
                    if chars:
                        text_parts.append(''.join(chars))
            ole.close()
            return '\n'.join(text_parts)
        except ImportError:
            pass
        except Exception:
            pass

        # 回退：直接从原始字节中提取 UTF-16LE 中文序列
        data = path.read_bytes()
        result = []
        i = 0
        while i < len(data) - 3:
            b0, b1 = data[i], data[i+1]
            cp = b0 | (b1 << 8)
            if (0x4e00 <= cp <= 0x9fff or 0x3000 <= cp <= 0x303f or
                0xff00 <= cp <= 0xffef or 0x20 <= cp <= 0x7e or
                cp in (0x0d, 0x0a, 0xff0c, 0x3001, 0x3002)):
                result.append(chr(cp))
                i += 2
            else:
                i += 1
        if not result:
            return ""
        # 合并连续重复字符（OLE2 文本经常重复存储）
        cleaned = [result[0]]
        for c in result[1:]:
            if c != cleaned[-1]:
                cleaned.append(c)
        return ''.join(cleaned)

    def parse(self, file_path: str) -> ProposalData:
        """解析开题报告文件"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        suffix = path.suffix.lower()
        if suffix == '.docx':
            return self._parse_docx(path)
        elif suffix == '.pdf':
            return self._parse_pdf(path)
        else:
            raise ValueError(f"不支持的文件格式: {suffix}，仅支持 DOCX 和 PDF")

    def _parse_docx(self, path: Path) -> ProposalData:
        """解析 DOCX 文件（支持表格布局）

        自动检测并处理 OLE2 格式（旧 .doc 文件被错误命名为 .docx）。
        """
        import docx

        # 检测 OLE2（旧 .doc 格式）
        is_ole2 = self._is_ole2_file(path)
        if is_ole2:
            print(f"  [解析] 检测到 OLE2 格式（旧 .doc），尝试提取文本...")
            raw_text = self._extract_text_from_ole2(path)
            if raw_text and len(raw_text) > 100:
                print(f"  [解析] OLE2 文本提取成功: {len(raw_text)} 字符")
                data = self._extract_proposal_data(raw_text)
                return data
            else:
                raise ValueError(
                    "无法解析此文件：该文件是旧版 .doc 格式（OLE2），不是标准的 .docx。"
                    "请用 Word 打开后另存为「Word 文档 (.docx)」格式，或导出为 PDF 后上传。"
                )

        doc = docx.Document(str(path))
        data = ProposalData()

        # 已知的元数据key列表(用于识别key-value对)
        META_KEYS = ['学生姓名', '学号', '专业', '院', '指导教师']

        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                if not any(cells):
                    continue

                # 取第一个cell用于判断行类型
                first_cell = cells[0]

                # 跳过指导教师意见和领导小组审查意见行
                if '指导教师意见' in first_cell or '领导小组' in first_cell:
                    continue

                # === 元数据行 — 在cells中寻找key，取下一个cell作为value ===
                if any(k == first_cell or first_cell.startswith(k) for k in META_KEYS):
                    for i, cell in enumerate(cells):
                        if i >= len(cells) - 1:
                            break
                        value = cells[i + 1]
                        if cell == '学生姓名':
                            data.student_name = value
                        elif cell == '学号':
                            data.student_id = value
                        elif cell == '专业':
                            data.major = value
                        elif cell.startswith('院') and ('系' in cell):
                            data.department = value
                        elif cell == '指导教师':
                            data.advisor = value
                    continue

                # 聚合整行所有单元格文本（非仅第一列）
                row_text = '\n'.join(c for c in cells if c)

                # === 标题行 ===
                if '题目' in first_cell:
                    title_match = re.search(r'题目[：:\s]*(.+)', first_cell)
                    if not title_match:
                        title_match = re.search(r'题目[：:\s]*(.+)', row_text)
                    if title_match:
                        data.title = title_match.group(1).strip().split('\n')[0].strip()
                    continue

                # === 章节内容行 ===
                if '一、' in row_text or first_cell.startswith('一、'):
                    data.research_status, data.research_significance = self._split_meaning_section(row_text)
                elif '二、' in row_text or first_cell.startswith('二、'):
                    data.research_goal, data.research_content, data.key_problems = self._split_goals_section(row_text)
                elif '三、' in row_text or first_cell.startswith('三、'):
                    data.basic_methods, data.technical_route, data.feasibility_analysis = self._split_methods_section(row_text)
                elif '四、' in row_text or first_cell.startswith('四、'):
                    data.schedule = row_text
                elif '五、' in row_text or first_cell.startswith('五、'):
                    data.references = self._parse_references(row_text)

        # 处理段落中的内容
        full_text = '\n'.join([p.text.strip() for p in doc.paragraphs if p.text.strip()])
        data.raw_text = full_text

        # 如果没有从表格提取到标题，尝试从段落提取
        if not data.title:
            data.title = self._extract_title_from_text(full_text)

        # 段落级兜底: 对表格中未提取到的字段，从段落文本补充
        if full_text:
            fallback = self._extract_proposal_data(full_text)
            fallback_fields = [
                'research_goal', 'research_content', 'key_problems',
                'basic_methods', 'technical_route', 'feasibility_analysis',
                'schedule', 'research_status', 'research_significance',
            ]
            for field in fallback_fields:
                if not getattr(data, field):
                    fallback_val = getattr(fallback, field, '')
                    if fallback_val:
                        setattr(data, field, fallback_val)

        return data

    def _flexible_split_subsections(self, text: str, field_defs: list) -> dict:
        """柔性拆分子章节内容。

        按优先级分层尝试匹配子标题边界：
        1. 带编号子标题: （一）、(1)、2.1、1、、① 等
        2. 无编号纯关键词标题
        3. 兜底: 全部内容归入第一个字段

        Args:
            text: 待拆分的章节全文
            field_defs: [(field_name, [keyword1, keyword2, ...]), ...]

        Returns:
            {field_name: content_str} 字典
        """
        result = {fd[0]: "" for fd in field_defs}
        if not text or not text.strip():
            return result

        # 构建综合子标题匹配正则
        # 编号前缀（可选）: （一）、(1)、1.、2.1、1、、① 等
        num_prefix = (
            r'(?:'
            r'（[一二三四五六七八九十\d]+）'    # （一）或（1）
            r'|\(\d+\)'                         # (1)
            r'|\d+(?:\.\d+)+[、.．)\s]*'        # 2.1 或 2.1.
            r'|\d+[、.．)]\s*'                   # 1、或 1. 或 1)
            r'|[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]'  # 圈号
            r')?\s*'
        )

        # 收集所有 field_defs 的关键词
        all_keywords = []
        for _, keywords in field_defs:
            all_keywords.extend(keywords)
        keywords_alt = '|'.join(all_keywords)

        # 匹配子标题行: 三种格式
        # A. [编号前缀] + 关键词 (如 （一）研究目标、2.1 技术路线)
        # B. 【关键词】 (如 【理论意义】、【实践意义】)
        # C. 纯关键词 (无编号，第2层兜底)
        # 结尾支持三种: 换行、字符串末尾、或紧跟正文（PDF中标题和内容常同行）
        sub_heading_re = re.compile(
            r'(?:^|\n)\s*('
            + num_prefix + r'(' + keywords_alt + r')'      # 格式A: 编号+关键词
            + r'|'
            + r'【(' + keywords_alt + r')】'                # 格式B: 【关键词】
            + r')'
            r'[\s：:]*(?:\n|$|(?=[^\s\n]))',
            re.MULTILINE
        )

        matches = list(sub_heading_re.finditer(text))
        if not matches:
            # 第2层: 尝试无编号纯关键词（关键词出现在行首或段首）
            plain_heading_re = re.compile(
                r'(?:^|\n)\s*(' + keywords_alt + r')[\s：:]*(?:\n|$|(?=[^\s\n]))',
                re.MULTILINE
            )
            matches = list(plain_heading_re.finditer(text))

        if not matches:
            # 第3层: 兜底 — 全部内容归第一个字段
            first_field = field_defs[0][0]
            # 移除顶层标题行（如"二、研究目标、研究内容和拟解决的关键问题"）
            clean = re.sub(r'^[一二三四五\d]+[、.．][^\n]*\n?', '', text).strip()
            result[first_field] = clean
            return result

        # 按匹配位置排序
        matches.sort(key=lambda m: m.start())

        # 提取各段内容
        segments = []  # [(field_name, content)]
        for i, m in enumerate(matches):
            heading_text = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
            # 去除编号前缀，只保留关键词部分用于匹配
            clean_heading = m.group(0).strip()

            # 确定该段结束位置
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            content = text[start:end].strip()

            # 匹配字段名
            field_name = None
            for fname, keywords in field_defs:
                for kw in keywords:
                    if re.search(kw, clean_heading):
                        field_name = fname
                        break
                if field_name:
                    break

            if field_name:
                segments.append((field_name, content))

        # 合并相邻同字段段落
        for fname, content in segments:
            if result[fname]:
                result[fname] += '\n' + content
            else:
                result[fname] = content

        # 对第一个字段，如果为空，注入标题行之前的内容（可能是没有子标题的简介文字）
        first_field = field_defs[0][0]
        if not result[first_field] and matches:
            prefix = text[:matches[0].start()].strip()
            # 移除顶层标题行
            prefix = re.sub(r'^[一二三四五\d]+[、.．][^\n]*\n?', '', prefix).strip()
            if prefix:
                result[first_field] = prefix

        return result

    def _split_meaning_section(self, text: str) -> tuple:
        """拆分研究现状和研究意义"""
        parts = self._flexible_split_subsections(text, self.MEANING_FIELDS)
        return (
            parts.get("research_status", ""),
            parts.get("research_significance", ""),
        )

    def _split_goals_section(self, text: str) -> tuple:
        """拆分为研究目标、研究内容、关键问题"""
        parts = self._flexible_split_subsections(text, self.GOALS_FIELDS)
        return (
            parts.get("research_goal", ""),
            parts.get("research_content", ""),
            parts.get("key_problems", ""),
        )

    def _split_methods_section(self, text: str) -> tuple:
        """拆分为基本思路、技术路线、可行性分析"""
        parts = self._flexible_split_subsections(text, self.METHODS_FIELDS)
        return (
            parts.get("basic_methods", ""),
            parts.get("technical_route", ""),
            parts.get("feasibility_analysis", ""),
        )

    def _extract_title_from_text(self, text: str) -> str:
        """从文本中提取标题"""
        for line in text.split('\n')[:30]:
            line = line.strip()
            if '题目' in line and ('：' in line or ':' in line):
                title = re.sub(r'^.*?题目[：:\s]*', '', line)
                return title.strip()
        return ""

    def _parse_pdf(self, path: Path) -> ProposalData:
        """解析 PDF 文件"""
        import PyPDF2
        reader = PyPDF2.PdfReader(str(path))
        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        full_text = '\n'.join(texts)
        data = self._extract_proposal_data(full_text)
        # PDF 元数据用专门的提取方法再补一次
        self._extract_pdf_metadata(full_text, data)
        return data

    def _extract_proposal_data(self, text: str) -> ProposalData:
        """从原始文本中提取结构化数据"""
        data = ProposalData(raw_text=text)
        lines = text.split('\n')

        # 提取标题(取前几行)
        data.title = self._extract_title(lines)

        # 提取元信息
        data.student_name = self._find_field(text, r'学生姓名\s*[：:]\s*(\S+)')
        data.student_id = self._find_field(text, r'学号\s*[：:]\s*(\S+)')
        data.major = self._find_field(text, r'专业\s*[：:]\s*(\S+)')
        data.department = self._find_field(text, r'院[（(]系[）)]\s*[：:]\s*(\S+)')
        data.advisor = self._find_field(text, r'指导教师\s*[：:]\s*(\S+)')

        # 分割章节
        sections = self._split_sections(text)

        # 映射章节内容（只取第一个匹配，防止模板/重复标题覆盖真实数据）
        seen_sections = set()
        for section_title, content in sections.items():
            # 一、研究的现状及其意义
            if re.search(r'一[、.．]|研究现状', section_title) and len(content) > 50:
                if '一' not in seen_sections:
                    seen_sections.add('一')
                    parts = self._flexible_split_subsections(content, self.MEANING_FIELDS)
                    data.research_status = parts.get("research_status", "")
                    data.research_significance = parts.get("research_significance", "")
                    if not data.research_status and not data.research_significance:
                        data.research_status = content
                continue
            # 二、研究目标、研究内容和拟解决的关键问题
            if re.search(r'二[、.．].*(?:研究目标|研究内容|关键问题)', section_title) and len(content) > 100:
                if '二' not in seen_sections:
                    seen_sections.add('二')
                    parts = self._flexible_split_subsections(content, self.GOALS_FIELDS)
                    data.research_goal = parts.get("research_goal", "")
                    data.research_content = parts.get("research_content", "")
                    data.key_problems = parts.get("key_problems", "")
                    if not data.research_goal and not data.research_content and not data.key_problems:
                        data.research_goal = content
                continue
            # 三、研究的基本思路和方法、技术路线、实验方案及可行性分析
            if re.search(r'三[、.．].*(?:基本思路|研究方法|技术路线)', section_title) and len(content) > 100:
                if '三' not in seen_sections:
                    seen_sections.add('三')
                    parts = self._flexible_split_subsections(content, self.METHODS_FIELDS)
                    data.basic_methods = parts.get("basic_methods", "")
                    data.technical_route = parts.get("technical_route", "")
                    data.feasibility_analysis = parts.get("feasibility_analysis", "")
                    if not data.basic_methods and not data.technical_route and not data.feasibility_analysis:
                        data.basic_methods = content
                continue
            # 四、研究计划及进度安排（部分文档把技术路线/实验方案也放在四、）
            # 如果进度安排为空，允许后续四、章节补充（部分文档有多个四、）
            if (re.search(r'四[、.．]|进度安排|研究计划|技术路线', section_title)
                    and len(content) > 10
                    and ('四' not in seen_sections or not data.schedule)):
                if '四' not in seen_sections:
                    seen_sections.add('四')
                # 根据标题内容调整字段优先级
                if '技术路线' in section_title and '进度' not in section_title:
                    fields = [("technical_route", ["技术路线"]),
                              ("feasibility_analysis", ["可行性分析", "实验方案"]),
                              ("schedule", ["进度安排", "研究计划", "进度计划", "时间安排"])]
                else:
                    fields = self.SCHEDULE_FIELDS
                parts = self._flexible_split_subsections(content, fields)
                sched = parts.get("schedule", "")
                route = parts.get("technical_route", "")
                feas = parts.get("feasibility_analysis", "")
                if sched and not data.schedule:
                    data.schedule = sched
                if route and not data.technical_route:
                    data.technical_route = route
                if feas and not data.feasibility_analysis:
                    data.feasibility_analysis = feas
                # 兜底：啥都没匹配到时，按标题关键词分配
                if not sched and not route and not feas:
                    if '技术路线' in section_title:
                        data.technical_route = content
                    else:
                        data.schedule = content
                continue
            # 五、参考文献
            if re.search(r'五[、.．]|参考', section_title):
                if '五' not in seen_sections:
                    seen_sections.add('五')
                    data.references = self._parse_references(content)

        # 参考文献区段特殊处理：如果通过章节分割没找到，从全文提取
        if not data.references:
            data.references = self._parse_references(text)

        return data

    def _extract_title(self, lines: list[str]) -> str:
        """提取论文标题"""
        for i, line in enumerate(lines[:20]):
            line = line.strip()
            # 跳过元信息行（标题行含"题目"关键词，需优先处理）
            if '题目' in line:
                title = line.split('题目')[1].strip()
                title = re.sub(r'^[：:\s]+', '', title)
                return title
            # 跳过元信息行（不包含"题目"的才按此规则过滤）
            if any(kw in line for kw in ['姓名', '学号', '专业', '指导教师', '开题报告']):
                continue
            # 特殊处理：院（系）行含"院""系"关键词，需整体匹配避免误杀标题
            if any(kw in line for kw in ['院（系）', '院(系)', '(系)', '院系']):
                continue
            # 兜底标题特征匹配（仅在标题行未含"题目"关键词时使用）
            if 10 <= len(line) <= 80 and ('基于' in line or '研究' in line or '系统' in line or '设计' in line):
                return line
        return ""

    def _find_field(self, text: str, pattern: str) -> str:
        """用正则提取字段"""
        match = re.search(pattern, text)
        return match.group(1).strip() if match else ""

    def _extract_pdf_metadata(self, text: str, data: 'ProposalData'):
        """从 PDF 格式文本中提取元数据（字段间可能无分隔符）"""
        # 学生姓名（支持 "学生姓名：张三" 和 "学生姓名张三"）
        for pat in [r'学生姓名[：:\s]*(\S+?)(?:\s+[学专院指])', r'学生姓名[：:\s]*(\S{2,4})']:
            m = re.search(pat, text)
            if m and not data.student_name:
                data.student_name = m.group(1).strip()
                break

        # 学号
        m = re.search(r'学号[：:\s]*(\d+)', text)
        if m:
            data.student_id = m.group(1).strip()

        # 专业
        for pat in [r'专业[：:\s]*(\S+?)(?:\s+[院指论])', r'专业[：:\s]*(\S+)']:
            m = re.search(pat, text)
            if m and not data.major:
                val = m.group(1).strip()
                if '院' not in val and len(val) < 20:
                    data.major = val
                    break

        # 院系
        for pat in [r'院[（(]系[）)][：:\s]*(\S+?)(?:\s+(?:指导|论文))', r'院[（(]系[）)][：:\s]*([^\s]+?学院)']:
            m = re.search(pat, text)
            if m and not data.department:
                data.department = m.group(1).strip()
                break

        # 指导教师
        m = re.search(r'指导教师[：:\s]*(\S{2,4})', text)
        if m:
            data.advisor = m.group(1).strip()

        # 题目
        for pat in [r'论文[（(]设计[）)]题目[：:\s]*(.+?)(?:\n|一、|$)', r'题目[：:\s]*(.+?)(?:\n|一、|$)']:
            m = re.search(pat, text)
            if m and not data.title:
                title = m.group(1).strip()
                title = title.strip('《》')
                if len(title) > 5:
                    data.title = title
                    break

    def _split_sections(self, text: str) -> dict[str, str]:
        """将文本按章节标题分割

        只匹配中文序号+顿号（一、二、三、四、五、）的一级标题。
        不匹配数字+点号（1. 2.）——那是正文子标题，误匹配会切碎内容。
        """
        section_splitter = re.compile(
            r'(?:^|\n)([一二三四五]、\s*[^\n]+)',
            re.MULTILINE
        )

        # 备选：某些文档用数字+顿号（1、2、）做一级标题
        section_splitter_digit = re.compile(
            r'(?:^|\n)([12345]、\s*[^\n]+)',
            re.MULTILINE
        )

        parts = section_splitter.split(text)
        # 如果中文顿号没匹配到任何标题，尝试数字+顿号格式
        if len(parts) <= 2:
            parts = section_splitter_digit.split(text)
        sections = {}

        current_title = "前置"
        for i, part in enumerate(parts):
            if section_splitter.match(part):
                # 这是标题
                current_title = part.strip()
            elif current_title:
                if current_title in sections:
                    sections[current_title] += '\n' + part
                else:
                    sections[current_title] = part

        return sections

    def _parse_references(self, text: str) -> list[Reference]:
        """解析参考文献列表"""
        references = []

        # 找到参考文献区域
        ref_match = re.search(r'(?:五|5)[、.．]\s*参考文献\s*\n(.*?)(?:\n\s*(?:学生签名|指导教师|领导小组|$))', text, re.DOTALL)
        if not ref_match:
            # 尝试直接找 [1] 开头的区域
            ref_match = re.search(r'(\[\d+\].*?)(?:\n\s*(?:学生签名|指导教师|领导小组|$))', text, re.DOTALL)
            if not ref_match:
                return references
            ref_text = ref_match.group(1)
        else:
            ref_text = ref_match.group(1)

        # 逐条解析
        entries = self.REF_PATTERN.findall(ref_text)
        for index_str, content in entries:
            ref = self._parse_single_reference(int(index_str), content.strip())
            references.append(ref)

        return references

    def _parse_single_reference(self, index: int, text: str) -> Reference:
        """解析单条参考文献"""
        ref = Reference(raw_text=text, index=index)

        # 判断文献类型
        if '[J]' in text:
            ref.ref_type = 'J'
            ref = self._parse_journal_ref(ref, text)
        elif '[M]' in text:
            ref.ref_type = 'M'
            ref = self._parse_book_ref(ref, text)
        elif '[D]' in text:
            ref.ref_type = 'D'
            ref = self._parse_thesis_ref(ref, text)
        elif '[C]' in text:
            ref.ref_type = 'C'
        elif '[A]' in text:
            ref.ref_type = 'A'
        elif '[R]' in text:
            ref.ref_type = 'R'
        elif '[P]' in text:
            ref.ref_type = 'P'
        elif '[S]' in text:
            ref.ref_type = 'S'
        elif '[N]' in text:
            ref.ref_type = 'N'

        # 判断是否外文文献
        ref.is_foreign = self._is_foreign_ref(text)

        # 提取年份
        year_match = re.search(r'(\d{4})', text)
        if year_match:
            ref.year = year_match.group(1)

        return ref

    def _parse_journal_ref(self, ref: Reference, text: str) -> Reference:
        """解析期刊文献"""
        # [序号] 作者. 题目[J]. 期刊名, 年份, 卷(期): 页码.
        parts = re.split(r'\[J\]', text, maxsplit=1)
        if len(parts) == 2:
            author_title = parts[0].strip()
            # 分离作者和题目
            dot_idx = author_title.find('.')
            if dot_idx > 0:
                ref.authors = author_title[:dot_idx].strip()
                ref.title = author_title[dot_idx + 1:].strip()
            ref.source = parts[1].strip().rstrip('.')
        return ref

    def _parse_book_ref(self, ref: Reference, text: str) -> Reference:
        """解析图书文献"""
        parts = re.split(r'\[M\]', text, maxsplit=1)
        if len(parts) == 2:
            author_title = parts[0].strip()
            dot_idx = author_title.find('.')
            if dot_idx > 0:
                ref.authors = author_title[:dot_idx].strip()
                ref.title = author_title[dot_idx + 1:].strip()
            ref.source = parts[1].strip().rstrip('.')
        return ref

    def _parse_thesis_ref(self, ref: Reference, text: str) -> Reference:
        """解析学位论文"""
        parts = re.split(r'\[D\]', text, maxsplit=1)
        if len(parts) == 2:
            author_title = parts[0].strip()
            dot_idx = author_title.find('.')
            if dot_idx > 0:
                ref.authors = author_title[:dot_idx].strip()
                ref.title = author_title[dot_idx + 1:].strip()
            ref.source = parts[1].strip().rstrip('.')
        return ref

    def _is_foreign_ref(self, text: str) -> bool:
        """判断是否为外文文献（基于英文字符比例）"""
        alpha_count = sum(1 for c in text if c.isascii() and c.isalpha())
        total_chars = max(len(text), 1)
        return alpha_count / total_chars > 0.5
