# ScoreMaster AI v2.0 - 部署清单

## ✅ 已完成的任务

### 后端开发
- ✅ `analyzer_v2.py` - 动态阈值计算 (D-G, D-E)
- ✅ `chart_generator.py` - 图表生成服务 (分布图、对比图)
- ✅ `report_assembler.py` - 报告组装服务
- ✅ `llm_reporter.py.new` - LLM 文本生成 (使用 prompt.txt)
- ✅ 前端 `App.jsx` - Step-by-step 向导界面

### 配置文件
- ✅ `BACKEND_INTEGRATION_GUIDE.md` - 后端集成文档
- ✅ `install_chinese_font.sh` - 中文字体安装指南

## ⚠️ 需要用户执行的操作

### 1. 安装中文字体 ⚠️ 关键！

当前系统中没有中文字体，图表中的中文将显示为方框。请执行以下任一操作：

```bash
# 方案 1: Ubuntu/Debian (推荐)
sudo apt install fonts-noto-cjk

# 方案 2: 下载安装脚本并执行
bash install_chinese_font.sh
```

### 2. 更新后端代码

需要将 `llm_reporter.py.new` 替换旧的 `llm_reporter.py`：

```bash
cd backend/app/services
mv llm_reporter.py llm_reporter.py.backup
mv llm_reporter.py.new llm_reporter.py
```

### 3. 验证并重新构建前端

```bash
cd frontend
npm run build
```

### 4. 重启服务

```bash
# 停止现有服务
pkill -f uvicorn

# 启动后端
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 前端已静态构建，通过 nginx 或直接访问 dist/
```

### 5. 测试流程

1. 访问 http://192.168.80.187:8000/
2. Step 1: 上传 `multi_sheet_test.xlsx`
3. Step 2: 查看数据预览（基础统计）
4. Step 3: 配置报告参数
   - D-G 比例：60%
   - D-E 比例：15%
   - 格式：PDF 或 Word
5. Step 4: 等待生成
   - 预期进度：
     - "正在计算动态及格线..." (20-30%)
     - "正在绘制统计图表..." (40-60%)
     - "AI 正在解读数据..." (70-80%)
     - "正在生成 PDF 文件..." (90-100%)
6. 下载生成的报告

## 🔧 技术架构

```
上传 -> DataCleaner -> ScoreAnalyzerV2
                  -> ChartGenerator (PNG images)
                  -> LLMReporterV2 (Markdown text)
                  -> ReportAssembler -> Download
```

## 📋 依赖包清单

已安装：
- ✅ pandas
- ✅ numpy
- ✅ matplotlib
- ✅ seaborn
- ✅ python-docx
- ✅ langextract

需要确认：
- ⚠️ markdown2 (已安装)
- ⚠️ weasyprint (可选，用于 PDF)
- ⚠️ fonts-noto-cjk (中文字体)

## 📝 代码变更摘要

### 新增文件
1. `backend/app/services/analyzer_v2.py` - 动态统计引擎
2. `backend/app/services/chart_generator.py` - 图表绘图引擎
3. `backend/app/services/report_assembler.py` - 文档组装引擎

### 修改文件
1. `backend/app/services/llm_reporter.py.new` - 更新的 LLM 报告器
2. `frontend/src/App.jsx` - Step-by-step 界面重写

### 待集成
需要在 `backend/app/main.py` 中集成新服务：
- 导入 `AnalyzerV2`, `ChartGenerator`, `LLMReporterV2`, `ReportAssembler`
- 更新 `/api/analyze-stream` 端点使用新流程

## 🎯 下一步建议

1. **立即执行**: 安装中文字体并测试图表生成
2. **集成到 main.py**: 更新后端 API 使用新的服务堆栈
3. **完整测试**: 使用真实的成绩表文件测试端到端流程
4. **优化**: 根据 prompt.txt 中的要求调整 LLM 提示词
