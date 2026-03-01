# Backend Integration Guide

## New Services Created

1. **AnalyzerV2** (`backend/app/services/analyzer_v2.py`):
   - `calculate_dynamic_thresholds(ratio_g, ratio_e)`: 计算动态及格线 D-G 和 D-E
   - `calculate_class_performance()`: 计算班级表现指标
   - `get_text_summary()`: 生成 LLM 可读的数据摘要

2. **ChartGenerator** (`backend/app/services/chart_generator.py`):
   - `plot_score_distribution()`: 绘制成绩分布图
   - `plot_class_comparison()`: 绘制班级对比图
   - `generate_all()`: 生成所有图表

3. **LLMReporterV2** (`backend/app/services/llm_reporter.py.new` - 需要备份旧的):
   - 读取 `prompt.txt` 作为系统提示
   - 集成 `ScoreAnalyzerV2` 的统计结果
   - 生成 Markdown 格式的分析报告

4. **ReportAssembler** (`backend/app/services/report_assembler.py`):
   - `create_word_report()`: 生成 Word (.docx) 报告
   - `create_html_report()`: 生成 HTML 报告

## Integration Example

```python
from analyzer_v2 import ScoreAnalyzerV2
from chart_generator import ChartGenerator
from llm_reporter import LLMReporterV2
from report_assembler import create_word_report, create_html_report

# 1. Initialize
analyzer = ScoreAnalyzerV2(df_clean)
chart_gen = ChartGenerator(analyzer)
llm_reporter = LLMReporterV2(analyzer)

# 2. Calculate and generate charts
analyzer.calculate_dynamic_thresholds(ratio_g=0.6, ratio_e=0.15)
analyzer.calculate_class_performance()
image_paths, font_warning = chart_gen.generate_all()

if font_warning:
    print("WARNING: Install Chinese fonts! See install_chinese_font.sh")

# 3. Generate text report
markdown_text = await llm_reporter.generate_narrative_report(format='markdown')

# 4. Assemble final report
report_path = 'backend/reports/analysis_report.docx'
create_word_report(markdown_text, image_paths, report_path)
```

## Installation Steps

1. Install dependencies:
   ```bash
   pip3 install --break-system-packages markdown2 weasyprint
   ```

2. Install Chinese fonts (IMPORTANT!):
   ```bash
   bash install_chinese_font.sh
   # Or manually: sudo apt install fonts-noto-cjk
   ```

3. Restart backend server:
   ```bash
   pkill -f uvicorn
   cd backend
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

4. Rebuild frontend:
   ```bash
   cd frontend
   npm run build
   ```

## Testing

Test with `multi_sheet_test.xlsx`:
- Upload -> Step 2 (Preview) -> Step 3 (Config: D-G=60%, D-E=15%) -> Step 4 (Generate)
- Should see progress: "计算动态及格线..." -> "绘制统计图表..." -> "AI正在解读数据..."

⚠️ Note: LLM DeepSeek API key must be configured in `.env` for text generation to work.
