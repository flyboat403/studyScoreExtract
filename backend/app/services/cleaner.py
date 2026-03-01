import pandas as pd
import langextract as lx
from langextract.providers.openai import OpenAILanguageModel
import textwrap
import os
import sys
import logging
import asyncio
import re
from io import BytesIO

from ..core.config import settings

logger = logging.getLogger(__name__)

def extract_grade_from_class(class_name: str) -> str:
    """
    从班级名称中提取年级信息
    
    Args:
        class_name: 班级名称，如"25级机器人1班"、"高一三班"
    
    Returns:
        str: 年级，如"25级"、"高一"，无法识别返回空字符串
    """
    if pd.isna(class_name):
        return ""
    
    class_name = str(class_name).strip()
    
    grade_patterns = [
        (r'高[一二三]', lambda m: m.group(0)),  # 高中年级
        (r'初[一二三]', lambda m: m.group(0)),  # 初中年级
        (r'小学[一二三五六]', lambda m: m.group(0)),  # 小学年级
        (r'(\d+)级', lambda m: m.group(0)),  # 数字级
    ]
    
    for pattern in grade_patterns:
        match = re.search(pattern[0], class_name)
        if match:
            return pattern[1](match) if callable(pattern[1]) else match.group(1)
    
    return ""

def extract_grade_from_sheet_name(sheet_name: str) -> str:
    """
    从工作表名称中提取年级信息
    
    Args:
        sheet_name: 工作表名称，如"高一期中考试成绩"、"2024高三月考"
    
    Returns:
        str: 年级，如"高一"、"高三"，无法识别返回空字符串
    """
    sheet_name = str(sheet_name).strip()
    
    grade_patterns = [
        (r'高[一二三]', lambda m: m.group(0)),  # 高中年级
        (r'初[一二三]', lambda m: m.group(0)),  # 初中年级
        (r'小学[一二三五六]', lambda m: m.group(0)),  # 小学年级
        (r'(\d+)级', lambda m: m.group(0)),  # 数字级
    ]
    
    for pattern in grade_patterns:
        match = re.search(pattern[0], sheet_name)
        if match:
            return pattern[1](match) if callable(pattern[1]) else match.group(1)
    
    return ""

class DataCleaner:
    def __init__(self):
        self.model = OpenAILanguageModel(
            model_id=settings.LLM_MODEL_ID,
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            max_workers=1,
            temperature=0.1,
            timeout=30
        )
    
    async def extract_metadata(self, df_sample):
        """
        使用 LLM 分析 Excel 前几行数据，提取表头结构和字段映射
        """
        # Fill merged cells
        df_filled = df_sample.ffill(axis=1).ffill(axis=0)
        
        # Construct text representation
        rows_text = []
        for idx, row in df_filled.iterrows():
            row_values = []
            for x in row:
                if pd.notna(x):
                    s = str(x).strip()
                    if len(s) > 30: s = s[:27] + "..."
                    row_values.append(s)
                else:
                    row_values.append("")
            rows_text.append(f"Row {idx}: {' | '.join(row_values)}")
            
        table_context = "\n".join(rows_text)
        
        prompt = textwrap.dedent("""
            Analyze the provided table snippet (first 5 rows of a Chinese student score Excel file).
            Your task is to identify the column structure to extract **RAW SUBJECT SCORES** and **STUDENT IDENTITY**.
            
            ### CRITICAL RULES
            1. **IGNORE AGGREGATES**: Mark "Total Score" (总分/汇总) as type='calculated'.
            2. **IGNORE RANKS**: Mark "Rank" (排名/名次/班级排名/年级排名) as type='rank'.
            3. IGNORE LABELS/EMPTY**: Mark columns like "标签", "备注", "Note" as type='other'.
            4. **IDENTIFY NAME**: The student name column MUST be marked as type='name'.
               - Look for "姓名", "Student Name".
               - DO NOT mark "Class", "Label", "Tag" as 'name'.
            5. **EXTRACT GRADE**: Identify and extract grade information.
               - Look for grade patterns in class names (e.g., "25级机器人1班" contains "25级")
               - Look for grade patterns in sheet names (e.g., "高一期中考试成绩" contains "高一")
               - Common grade formats: "25级", "高一", "高二", "初三", "初二" etc.
               - If grade information is found, mark it as type='grade'.
            
            ### Extraction Task
            Extract 'ColumnMapping' for each column.
            
            For each 'ColumnMapping', provide:
            - column_index: The 0-based integer index of the column.
            - subject: 
                - If it's a subject score, provide the **Chinese Subject Name** (e.g., "数学", "摄影技术"). 
                - **DO NOT** translate to English.
                - If it's student info, use "student_info".
            - type: Choose EXACTLY one of these values:
                - 'score': For RAW subject scores.
                - 'id': For Student ID, Exam ID (考号, 学号).
                - 'name': For Student Name (姓名).
                - 'class': For Class Name (班级).
                - 'grade': For Grade Name (年级).
                - 'rank': For ranking columns.
                - 'calculated': For Total/Sum columns.
                - 'other': For irrelevant columns (tags, notes, labels).
            - header_text: The combined header text from the row context.
        """)
        
        # We define examples to guide the model (same as before)
        examples = [
            lx.data.ExampleData(
                text="Row 0: 基本信息 | 基本信息 | 基本信息 | 数学 | 数学 | 汇总\nRow 1: 学号 | 姓名 | 班级 | 分数 | 排名 | 总分",
                extractions=[
                    lx.data.Extraction(extraction_class="HeaderRow", extraction_text="0", attributes={"row_index": "0"}),
                    lx.data.Extraction(extraction_class="SubHeaderRow", extraction_text="1", attributes={"row_index": "1"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="基本信息 - 学号", attributes={"column_index": "0", "subject": "student_info", "type": "id"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="基本信息 - 姓名", attributes={"column_index": "1", "subject": "student_info", "type": "name"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="数学 - 分数", attributes={"column_index": "3", "subject": "数学", "type": "score"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="数学 - 排名", attributes={"column_index": "4", "subject": "数学", "type": "rank"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="汇总 - 总分", attributes={"column_index": "5", "subject": "总分", "type": "calculated"})
                ]
            )
        ]
        
        try:
            result = lx.extract(
                text_or_documents=table_context,
                prompt_description=prompt,
                examples=examples,
                model=self.model,
                max_char_buffer=8000,
                extraction_passes=1
            )
            return result
        except Exception as e:
            logger.error(f"LLM Extraction failed: {e}")
            raise e

    async def _extract_metadata_async(self, df_sample):
        """Async wrapper for LLM metadata extraction with timeout."""
        loop = asyncio.get_running_loop()
        try:
            result = await asyncio.wait_for(
                loop.run_in_executor(None, self._extract_metadata_sync, df_sample),
                timeout=30.0
            )
            return result
        except asyncio.TimeoutError:
            logger.error("LLM extraction timeout after 30 seconds")
            raise TimeoutError("LLM metadata extraction timed out")

    def _extract_metadata_sync(self, df_sample):
        df_filled = df_sample.ffill(axis=1).ffill(axis=0)

        rows_text = []
        for idx, row in df_filled.iterrows():
            row_values = []
            for x in row:
                if pd.notna(x):
                    s = str(x).strip()
                    if len(s) > 30: s = s[:27] + "..."
                    row_values.append(s)
                else:
                    row_values.append("")
            rows_text.append(f"Row {idx}: {' | '.join(row_values)}")

        table_context = "\n".join(rows_text)

        prompt = textwrap.dedent("""
            Analyze the provided table snippet (first 5 rows of a Chinese student score Excel file).
            Your task is to identify the column structure to extract **RAW SUBJECT SCORES** and **STUDENT IDENTITY**.

            ### CRITICAL RULES
            1. **IGNORE AGGREGATES**: Mark "Total Score" (总分/汇总) as type='calculated'.
            2. **IGNORE RANKS**: Mark "Rank" (排名/名次/班级排名/年级排名) as type='rank'.
            3. **IGNORE LABELS/EMPTY**: Mark columns like "标签", "备注", "Note" as type='other'.
            4. **IDENTIFY NAME**: The student name column MUST be marked as type='name'.
               - Look for "姓名", "Student Name".
               - DO NOT mark "Class", "Label", "Tag" as 'name'.

            ### Extraction Task
            Extract 'ColumnMapping' for each column.

            For each 'ColumnMapping', provide:
            - column_index: The 0-based integer index of the column.
            - subject:
                - If it's a subject score, provide the **Chinese Subject Name** (e.g., "数学", "摄影技术").
                - **DO NOT** translate to English.
                - If it's student info, use "student_info".
            - type: Choose EXACTLY one of these values:
                - 'score': For RAW subject scores.
                - 'id': For Student ID, Exam ID (考号, 学号).
                - 'name': For Student Name (姓名).
                - 'class': For Class Name (班级).
                - 'grade': For Grade Name (年级).
                - 'rank': For ranking columns.
                - 'calculated': For Total/Sum columns.
                - 'other': For irrelevant columns (tags, notes, labels).
            - header_text: The combined header text from the row context.
        """)

        examples = [
            lx.data.ExampleData(
                text="Row 0: 基本信息 | 基本信息 | 基本信息 | 数学 | 数学 | 汇总\nRow 1: 学号 | 姓名 | 班级 | 分数 | 排名 | 总分",
                extractions=[
                    lx.data.Extraction(extraction_class="HeaderRow", extraction_text="0", attributes={"row_index": "0"}),
                    lx.data.Extraction(extraction_class="SubHeaderRow", extraction_text="1", attributes={"row_index": "1"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="基本信息 - 学号", attributes={"column_index": "0", "subject": "student_info", "type": "id"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="基本信息 - 姓名", attributes={"column_index": "1", "subject": "student_info", "type": "name"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="数学 - 分数", attributes={"column_index": "3", "subject": "数学", "type": "score"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="数学 - 排名", attributes={"column_index": "4", "subject": "数学", "type": "rank"}),
                    lx.data.Extraction(extraction_class="ColumnMapping", extraction_text="汇总 - 总分", attributes={"column_index": "5", "subject": "总分", "type": "calculated"})
                ]
            )
        ]

        result = lx.extract(
            text_or_documents=table_context,
            prompt_description=prompt,
            examples=examples,
            model=self.model,
            max_char_buffer=8000,
            extraction_passes=1
        )
        return result

    def _parse_extraction_result(self, result):
        header_row = None
        sub_header_row = None
        column_mappings = {}

        for item in result.extractions:
            if item.extraction_class == "HeaderRow":
                if item.attributes and "row_index" in item.attributes:
                    header_row = int(item.attributes["row_index"])
                elif item.extraction_text.isdigit():
                    header_row = int(item.extraction_text)
            elif item.extraction_class == "SubHeaderRow":
                if item.attributes and "row_index" in item.attributes:
                    sub_header_row = int(item.attributes["row_index"])
                elif item.extraction_text.isdigit():
                    sub_header_row = int(item.extraction_text)
            elif item.extraction_class == "ColumnMapping":
                if item.attributes:
                    idx = int(item.attributes.get("column_index", -1))
                    if idx != -1:
                        column_mappings[idx] = item.attributes

        return header_row, sub_header_row, column_mappings

    def _identify_special_columns(self, column_mappings):
        student_id_col = None
        student_name_col = None
        student_class_col = None
        student_grade_col = None

        for idx, mapping in column_mappings.items():
            t = mapping.get('type')
            if t == 'name':
                header_txt = str(mapping.get('header_text', ''))
                if "姓名" in header_txt or "Name" in header_txt:
                    student_name_col = idx
                    break

        if student_name_col is None:
            for idx, mapping in column_mappings.items():
                if mapping.get('type') == 'name':
                    student_name_col = idx
                    break

        for idx, mapping in column_mappings.items():
            if mapping.get('type') == 'id':
                student_id_col = idx
                break

        for idx, mapping in column_mappings.items():
            if mapping.get('type') == 'class':
                student_class_col = idx
                break

        for idx, mapping in column_mappings.items():
            if mapping.get('type') == 'grade':
                student_grade_col = idx
                break

        return {
            'student_id_col': student_id_col,
            'student_name_col': student_name_col,
            'student_class_col': student_class_col,
            'student_grade_col': student_grade_col
        }

    def _extract_rows(self, df_data, column_mappings, cols, sheet_name):
        sheet_rows = []
        student_id_col = cols['student_id_col']
        student_name_col = cols['student_name_col']
        student_class_col = cols['student_class_col']
        student_grade_col = cols['student_grade_col']

        for r_idx, row in df_data.iterrows():
            first_val = str(row[0]) if pd.notna(row[0]) else ""
            if "姓名" in first_val or "分数" in first_val or "排名" in first_val:
                continue

            student_id = row[student_id_col] if student_id_col is not None else f"Unknown-{sheet_name}-{r_idx}"
            student_name = row[student_name_col] if student_name_col is not None else "Unknown"
            student_class = row[student_class_col] if student_class_col is not None else ""
            
            # 提取年级信息：优先使用 student_grade_col，否则从班级名称提取
            if student_grade_col is not None and pd.notna(row[student_grade_col]):
                student_grade = str(row[student_grade_col]).strip()
            else:
                # 从班级名称提取年级
                student_grade = extract_grade_from_class(student_class)
                if not student_grade:
                    # 从工作表名称提取年级
                    student_grade = extract_grade_from_sheet_name(sheet_name)

            if pd.isna(student_name) or str(student_name).strip() in ["", "--"]:
                continue

            for col_idx, mapping in column_mappings.items():
                m_type = mapping.get('type')
                subject = mapping.get('subject')

                if m_type == 'score':
                    subj_str = str(subject)
                    if "总分" in subj_str or "排名" in subj_str or "Total" in subj_str:
                        continue

                    val = row[col_idx]
                    if pd.isna(val) or str(val).strip() == "":
                        continue
                    try:
                        float(val)
                    except ValueError:
                        continue

                    sheet_rows.append({
                        "sheet_source": sheet_name,
                        "student_id": student_id,
                        "student_name": student_name,
                        "student_class": student_class,
                        "student_grade": student_grade,
                        "subject": subject,
                        "metric_type": "score",
                        "value": val
                    })

        return sheet_rows

    def process_file(self, file_path):
        all_rows = []

        try:
            xl = pd.ExcelFile(file_path)
            sheet_names = xl.sheet_names
        except Exception as e:
            raise ValueError(f"无法读取 Excel 文件: {str(e)}")
        
        MAX_SHEETS = 20
        if len(sheet_names) > MAX_SHEETS:
            logger.warning(f"File has {len(sheet_names)} sheets. Only processing first {MAX_SHEETS}.")
            sheet_names = sheet_names[:MAX_SHEETS]

        for i, sheet_name in enumerate(sheet_names):
            try:
                df_raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None, nrows=5)
            except:
                continue

            if df_raw.shape[1] > settings.MAX_EXCEL_COLUMNS:
                continue

            result = self._extract_metadata_sync(df_raw)
            header_row, sub_header_row, column_mappings = self._parse_extraction_result(result)

            if header_row is None or not column_mappings:
                continue

            data_start_row = (sub_header_row if sub_header_row is not None else header_row) + 1
            df_data = pd.read_excel(file_path, sheet_name=sheet_name, header=None, skiprows=data_start_row)

            cols = self._identify_special_columns(column_mappings)
            sheet_data = self._extract_rows(df_data, column_mappings, cols, sheet_name)
            all_rows.extend(sheet_data)

        return pd.DataFrame(all_rows)
