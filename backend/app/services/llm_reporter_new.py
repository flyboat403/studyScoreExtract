import pandas as pd
import langextract as lx
from langextract.providers.openai import OpenAILanguageModel
import textwrap
import os
import logging

from ..core.config import settings
from ..core.retry import async_retry
from .report_assembler import dataframe_to_markdown

logger = logging.getLogger(__name__)

PROMPT_FILE = os.path.join(settings.BASE_DIR, 'prompt.txt')

def load_system_prompt():
    try:
        with open(PROMPT_FILE, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return '''你是教育数据分析专家，请基于提供的数据生成专业的成绩分析报告。'''

class LLMReporterV2:
    def __init__(self, analyzer):
        self.analyzer = analyzer

        base_url = settings.LLM_BASE_URL
        # Handle API base URL formatting

        self.model = OpenAILanguageModel(
            model_id=settings.LLM_MODEL_ID,
            api_key=settings.LLM_API_KEY,
            base_url=base_url,
            max_workers=1,
            temperature=0.7,
            timeout=60
        )
        self.system_prompt = load_system_prompt()

    @async_retry(max_attempts=3, initial_delay=2.0)
    async def generate_narrative_report(self, format='markdown'):
        subj_stats = self.analyzer.analyze_by_subject()
        class_stats = self.analyzer.calculate_class_performance()
        score_segments = self.analyzer.calculate_score_segments()
        text_summary = self.analyzer.get_text_summary()
        top_students = self.analyzer.get_top_students_df(top_n=10)

        subj_stats_md = subj_stats.rename(columns={
            'subject': '科目',
            'count': '人数',
            'mean': '平均分',
            'max': '最高分',
            'min': '最低分',
            'std': '标准差',
            'median': '中位数'
        })

        class_stats_md = class_stats.rename(columns={
            'class': '班级',
            'subject': '科目',
            'count': '人数',
            'mean': '平均分',
            'std': '标准差',
            'pass_rate': '及格率%',
            'excellence_rate': '优秀率%',
            'dg_rate': 'D-G上线率%',
            'de_rate': 'D-E上线率%'
        })

        subject_table = dataframe_to_markdown(subj_stats_md)
        class_table = dataframe_to_markdown(class_stats_md)
        segments_table = dataframe_to_markdown(score_segments)
        top_students_table = dataframe_to_markdown(top_students) if not top_students.empty else "（排名数据不足）"

        user_prompt = f'''Based on the following student score data, write a comprehensive analysis report.

{self.system_prompt}

DATA SUMMARY:
{text_summary}

TABLE 1 - Subject Summary (分数统计表):
{subject_table}

TABLE 2 - Class Performance (班级表现表):
{class_table}

TABLE 3 - Score Distribution Segments (分数段分布表):
{segments_table}

TABLE 4 - Top Students Ranking (前10名排名表):
{top_students_table}

CRITICAL REQUIREMENT - CHART PLACEHOLDERS:
You MUST include the following standard markdown image placeholders in your report at appropriate locations:
- ![分数分布图](PLOT:DISTRIBUTION) - Insert this tag after discussing score distribution patterns
- ![班级对比图](PLOT:COMPARISON) - Insert this tag after comparing class or subject performance
- ![雷达图](PLOT:RADAR) - Insert this tag after analyzing multi-subject comparisons

These are REQUIRED placeholders that will be replaced with actual charts in the final report.

INSTRUCTIONS:
1. Write in {format} format
2. Include specific percentages and numbers from the data
3. Analyze trends between classes and subjects
4. Provide actionable recommendations for improvement
5. Use professional, objective language
6. When referencing the provided tables, you can include them in your report using the exact table format shown above
7. CRITICAL: Always insert ![分数分布图](PLOT:DISTRIBUTION), ![班级对比图](PLOT:COMPARISON), and ![雷达图](PLOT:RADAR) as shown in the example below
8. CRITICAL: 前10名排名表（TABLE 4）已完整展示所有排名数据，分析时请引用完整的表格，不要仅提及少数顶尖学生。该表格包含所有科目的前10名和总分前10名的完整信息。

EXAMPLE:
## 二、分数分布分析

### 分数统计表
{subject_table}

从上表可以看出，**语文**表现最佳，平均分达到63.62分，中位数71.50分高于平均分。![分数分布图](PLOT:DISTRIBUTION)

### 2.1 前10名排名
### 前10名排名表
{top_students_table}

**单科前10名表现**：
从上表可以看出各单科前10名的具体排名情况。例如数学科目前10名学生中，最高分为102.0分，最低分为xx.x分，平均分为xx.x分。（请根据上述表格数据进行分析，完整提及所有科目的前10名情况）

**总分前10名表现**：
从上表可以看出总分前10名的具体排名情况。第一名学生总分xx.x分，第十名学生总分xx.x分，前10名平均分为xx.x分。（请根据上述表格数据进行分析，完整提及前10名学生的情况）

**注意**：前10名排名表已完整展示，请在分析时引用表格中的具体数据，不要仅提及少数学生。

## 三、班级对比分析

### 班级表现表
{class_table}

![班级对比图](PLOT:COMPARISON)

## 四、分数段分布

### 分数段分布表
{segments_table}

## 五、综合学科分析
雷达图![雷达图](PLOT:RADAR)显示了各班级在不同学科上的综合表现...
'''

        examples = [
            lx.data.ExampleData(
                text="Statistics summary showing average scores across subjects.",
                extractions=[
                    lx.data.Extraction(
                        extraction_class="Report",
                        extraction_text="# 成绩分析报告\n\n## 分数分布\n总体分数呈现正态分布![分数分布图](PLOT:DISTRIBUTION)。80分以上学生占比25%。\n\n## 班级对比\n![班级对比图](PLOT:COMPARISON)一班的均分最高，达到85分。",
                        attributes={"STU_1": "![分数分布图](PLOT:DISTRIBUTION)", "STU_2": "![班级对比图](PLOT:COMPARISON)"}
                    )
                ]
            )
        ]

        try:
            result = lx.extract(
                text_or_documents=text_summary,
                prompt_description=user_prompt,
                examples=examples,
                model=self.model,
                max_char_buffer=10000,
                extraction_passes=1
            )

            if result.extractions:
                report_text = result.extractions[0].extraction_text
                logger.debug(f"LLM Report generated, length: {len(report_text)}")
                logger.debug(f"Contains [PLOT:DISTRIBUTION]: {'[PLOT:DISTRIBUTION]' in report_text}")
                logger.debug(f"Contains [PLOT:COMPARISON]: {'[PLOT:COMPARISON]' in report_text}")
                if len(report_text) < 5000:
                    logger.debug(f"Report preview: {report_text[:500]}...")
                return report_text
            else:
                return "Analysis report generation failed: No content generated."

        except Exception as e:
            logger.error(f"LLM Report Generation failed: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return f"AI analysis report error: {str(e)}"
