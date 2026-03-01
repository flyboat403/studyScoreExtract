# ScoreMaster AI 系统架构文档

## 目录

- [系统概述](#系统概述)
- [技术栈](#技术栈)
- [架构设计](#架构设计)
- [数据流](#数据流)
- [核心模块](#核心模块)
- [部署架构](#部署架构)
- [扩展性设计](#扩展性设计)

---

## 系统概述

ScoreMaster AI 是一个基于前后端分离架构的学生成绩智能分析系统。系统采用现代化技术栈，通过 LLM 驱动的数据处理和智能分析，实现从 Excel 数据到专业分析报告的自动化全流程。

### 设计原则

1. **前后端分离**：React 前端 + FastAPI 后端，职责清晰，易于维护
2. **异步处理**：使用 SSE (Server-Sent Events) 实现长任务进度实时推送
3. **模块化设计**：各服务模块独立，低耦合高内聚
4. **可扩展性**：支持多种 LLM 提供商，易于切换和扩展
5. **容错机制**：重试机制、异常处理、降级策略

---

## 技术栈

### 前端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 18+ | 前端框架 |
| Vite | 5+ | 构建工具 |
| Axios | - | HTTP 请求 |
| EventSource | - | SSE 通信 |

### 后端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.10+ | 开发语言 |
| FastAPI | 0.104+ | Web 框架 |
| Uvicorn | - | ASGI 服务器 |
| Pandas | - | 数据处理 |
| NumPy | - | 数值计算 |
| Matplotlib | - | 图表生成 |
| LangExtract | - | LLM 数据提取 |
| DeepSeek API | - | AI 模型服务 |
| python-docx | - | Word 文档生成 |
| Jinja2 | - | 模板引擎 |

### 基础设施

| 技术 | 用途 |
|------|------|
| Docker | 容器化部署 |
| Nginx | 反向代理、静态文件服务 |
| Redis | 缓存、会话管理（可选） |
| PostgreSQL | 数据持久化（可选） |

---

## 架构设计

### 系统分层架构

```
┌─────────────────────────────────────────────────────────────┐
│                        表现层 (Frontend)                     │
├─────────────────────────────────────────────────────────────┤
│  - React 单页应用 (SPA)                                     │
│  - 组件化设计 (上传、预览、配置、结果)                       │
│  - WebSocket/SSE 长连接                                      │
│  - 响应式 UI 设计                                            │
└─────────────────────────────────────────────────────────────┘
                              ↕ HTTP/SSE
┌─────────────────────────────────────────────────────────────┐
│                       网关层 (Gateway)                       │
├─────────────────────────────────────────────────────────────┤
│  - FastAPI 应用                                             │
│  - CORS 跨域配置                                            │
│  - 请求验证与路由                                            │
│  - 异常处理中间件                                            │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                        业务服务层 (Services)                 │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │  DataCleaner    │  │ ScoreAnalyzer   │  │ ChartGen    │ │
│  │                 │  │                 │  │             │ │
│  │ - LLM 表格识别   │  │ - 动态阈值计算   │  │ - Matplotlib│ │
│  │ - 数据清洗       │  │ - 班级对比分析   │  │ - 图表渲染  │ │
│  │ - 格式转换       │  │ - 统计汇总       │  │             │ │
│  └─────────────────┘  └─────────────────┘  └─────────────┘ │
│                                              ↕              │
│                              ┌────────────────────────┐     │
│                              │    LLMReporterV2       │     │
│                              │                        │     │
│                              │ - DeepSeek API 调用     │     │
│                              │ - 智能报告撰写          │     │
│                              │ - 多模态内容生成        │     │
│                              └────────────────────────┘     │
│                                              ↕              │
│                              ┌────────────────────────┐     │
│                              │  ReportAssembler       │     │
│                              │                        │     │
│                              │ - Word/HTML 组装        │     │
│                              │ - Base64 图片嵌入       │     │
│                              │ - Markdown 解析         │     │
│                              └────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                        数据层 (Data Layer)                   │
├─────────────────────────────────────────────────────────────┤
│  - 文件系统存储 (/uploads, /reports)                        │
│  - 临时文件管理                                              │
│  - 图表缓存                                                  │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                      外部服务 (External Services)            │
├─────────────────────────────────────────────────────────────┤
│  - DeepSeek LLM API                                         │
│  - Word 文档生成 API                                        │
└─────────────────────────────────────────────────────────────┘
```

### 核心组件交互图

```
用户请求
   │
   ├─► App.jsx (前端)
   │       │
   │       ├─► EventSource SSE 连接
   │       │   └─► 实时接收进度
   │       │
   │       └─► 上传 Excel 文件
   │               │
   │               ▼
   └─► FastAPI (后端)
           │
           ├─► /api/upload-and-clean
           │       │
           │       ├─► DataCleaner
           │       │       ├─► LangExtract (LLM)
           │       │       │   └─► DeepSeek API
           │       │       │
           │       │       └─► Pandas 数据清洗
           │       │
           │       └─► 保存清洗数据 (CSV)
           │
           ├─► /api/analyze-v2-stream
           │       │
           │       ├─► Step 1: 加载数据 (10%)
           │       │
           │       ├─► Step 2: ScoreAnalyzerV2 (30%)
           │       │       ├─► 动态阈值计算
           │       │       ├─► 班级对比分析
           │       │       └─► 统计汇总
           │       │
           │       ├─► Step 3: ChartGenerator (50%)
           │       │       ├─► 分数分布图
           │       │       ├─► 班级对比图
           │       │       └─► 雷达图
           │       │       │
           │       │       └─► 保存 PNG 到 /charts/
           │       │
           │       ├─► Step 4: LLMReporterV2 (75%)
           │       │       ├─► 读取统计数据
           │       │       ├─► 调用 DeepSeek API
           │       │       └─→ 生成 Markdown 报告
           │       │
           │       └─► Step 5: ReportAssembler (100%)
           │               ├─► 读取图表 (Base64)
           │               ├─► 解析 Markdown
           │               ├─► 嵌入图片和表格
           │               └─► 生成 Word/HTML
           │
           └─► /api/download/{filename}
                   └─► 返回生成的报告文件
```

---

## 数据流

### 分析任务完整数据流

```
1. 用户上传 Excel 文件
   └─► POST /api/upload-and-clean
       ├─► 验证文件格式
       ├─► 调用 DataCleaner.process_file()
       │   ├─► 读取 Excel 工作表
       │   ├─► LLM 提取表头结构
       │   │   └─► DeepSeek API
       │   ├─► 解析成绩数据
       │   └─► 转换为长格式 DataFrame
       └─► 保存为 CSV
           └─► /reports/{file_id}.csv

2. 用户启动分析
   └─► GET /api/analyze-v2-stream?file_id=xxx
       └─► SSE 流式响应

3. 数据加载 (10%)
   └─► pd.read_csv()
       └─► ScoreAnalyzerV2(df_clean)

4. 统计分析 (20-30%)
   ├─► ScoreAnalyzerV2.calculate_dynamic_thresholds()
   │   ├─► 按科目分组
   │   ├─► 计算分位数 (quantile)
   │   └─► 返回 {subject: {d_g, d_e, count}}
   │
   ├─► ScoreAnalyzerV2.calculate_class_performance()
   │   ├─► 按(班级, 科目)分组
   │   ├─► 计算均值、标准差
   │   ├─► 计算 D-G/D-E 上线率
   │   └─► 返回 DataFrame
   │
   └─► ScoreAnalyzerV2.get_text_summary()
       └─► 格式化结果为文本

5. 图表生成 (40-50%)
   └─► ChartGenerator(analyzer).generate_all()
       ├─► plot_score_distribution()
       │   ├─► 获取科目统计
       │   ├─► Matplotlib 绘制分组柱状图
       │   └─► 保存 PNG
       │
       ├─► plot_class_comparison()
       │   ├─► 获取班级对比数据
       │   ├─► 绘制柱状图
       │   └─► 保存 PNG
       │
       └─► plot_radar_chart()
           ├─► 获取分科成绩
           ├─► 绘制雷达图
           └─► 保存 PNG

6. AI 报告撰写 (60-75%)
   └─► LLMReporterV2(analyzer).generate_narrative_report()
       ├─► 构造 Prompt
       │   ├─► 读取 prompt.txt
       │   ├─► 注入统计数据
       │   └─► 注入图表占位符
       │
       ├─► 调用 DeepSeek API
       │   └─► HTTP POST
       │       └─► 返回 Markdown 报告
       │
       └─► 返回 report_text

7. 报告组装 (80-100%)
   └─► ReportAssembler
       ├─► create_word_report_via_api()
       │   ├─► 读取图表 PNG → Base64
       │   ├─► 解析 Markdown
       │   ├─► 调用外部 Word API
       │   └─► 保存 .docx
       │
       └─► create_html_report()
           ├─► 转换 Markdown → HTML
           ├─► 嵌入 Base64 图片
           └─► 保存 .html

8. 用户下载报告
   └─► GET /api/download/{filename}
       └─► FileResponse()
```

### 数据模型

#### 清洗后数据格式 (CSV)

```csv
sheet_source,student_id,student_name,student_class,student_grade,subject,metric_type,value
Sheet1,202401001,张三,高三1班,高三,语文,score,85.5
Sheet1,202401001,张三,高三1班,高三,数学,score,92.0
Sheet1,202401001,张三,高三1班,高三,英语,score,78.5
```

#### 班级表现数据结构

```python
{
    'class': '高三1班',
    'subject': '数学',
    'count': 45,
    'mean': 85.5,
    'std': 8.2,
    'pass_rate': 95.6,
    'excellence_rate': 35.6,
    'dg_rate': 78.9,
    'de_rate': 20.0
}
```

#### 动态阈值数据结构

```python
{
    'subject': '数学',
    'd_g': 75.0,      # D-G 线（及格线）
    'd_e': 90.0,      # D-E 线（优秀线）
    'count': 135      # 总人数
}
```

---

## 核心模块

### 1. DataCleaner

**职责**: LLM 驱动的智能数据清洗

**核心方法**:
- `process_file(file_path)`: 处理 Excel 文件
- `_extract_metadata_sync(df_sample)`: LLM 提取表格结构
- `_parse_extraction_result(result)`: 解析 LLM 结果
- `_extract_rows(df_data, column_mappings, cols, sheet_name)`: 提取成绩数据

**数据流**: Excel → Pandas → LLM 提取 → 长格式 DataFrame → CSV

**依赖**: LangExtract, DeepSeek API, Pandas

### 2. ScoreAnalyzerV2

**职责**: 多维度统计分析

**核心方法**:
- `calculate_dynamic_thresholds(ratio_g, ratio_e)`: 计算动态阈值
- `calculate_class_performance()`: 班级绩效分析
- `analyze_by_subject()`: 按科目统计
- `calculate_score_segments()`: 分数段分布
- `get_text_summary()`: 生成文本摘要

**数据流**: CSV DataFrame → 计算统计 → 返回结果

**依赖**: Pandas, NumPy

### 3. ChartGenerator

**职责**: 可视化图表生成

**核心方法**:
- `plot_score_distribution()`: 分数分布图（分组柱状图）
- `plot_class_comparison()`: 班级对比图
- `plot_radar_chart()`: 雷达图
- `generate_all()`: 一键生成所有图表

**数据流**: Analyzer 对象 → Matplotlib 渲染 → PNG 文件

**依赖**: Matplotlib, Seaborn, 中文字体

### 4. LLMReporterV2

**职责**: AI 智能报告撰写

**核心方法**:
- `generate_narrative_report(format)`: 生成叙述性报告
- `_build_prompt(statistics)`: 构造完整 Prompt
- `_call_llm_api(prompt)`: 调用 LLM API

**数据流**: 统计数据 → Prompt 构造 → DeepSeek API → Markdown

**依赖**: DeepSeek API, LangExtract

### 5. ReportAssembler

**职责**: 报告组装与导出

**核心方法**:
- `create_word_report_via_api(markdown, chart_paths, output_path)`: Word 报告
- `create_html_report(markdown, chart_paths, output_path)`: HTML 报告
- `_embed_image_base64(image_path)`: 图片转 Base64

**数据流**: Markdown + Charts → 组装 → Word/HTML 文件

**依赖**: python-docx, Jinja2, 外部 Word API

---

## 部署架构

### 单机部署架构

```
┌─────────────────────────────────────────────────────────┐
│                        客户端浏览器                        │
└─────────────────────────────────────────────────────────┘
                           ↕ HTTPS
┌─────────────────────────────────────────────────────────┐
│                      Nginx 反向代理                       │
│  - SSL 终端                                               │
│  - 静态文件服务                                           │
│  - 负载均衡（生产环境可扩展）                             │
└─────────────────────────────────────────────────────────┘
           ↕                    ↕
    ┌─────────────┐      ┌─────────────┐
    │ 前端 (dist)  │      │  FastAPI    │
    │  静态资源    │      │   后端      │
    └─────────────┘      └─────────────┘
                                 ↕
                       ┌─────────────────┐
                       │   文件系统       │
                       │ - /uploads      │
                       │ - /reports      │
                       │ - /charts       │
                       └─────────────────┘
                                ↕
                      ┌──────────────────┐
                      │  外部 API 服务    │
                      │ - DeepSeek API   │
                      │ - Word 转换 API  │
                      └──────────────────┘
```

### Docker 容器化部署

```yaml
# docker-compose.yml
version: '3.8'

services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./frontend/dist:/usr/share/nginx/html
    depends_on:
      - backend

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend/uploads:/app/uploads
      - ./backend/reports:/app/reports
    environment:
      - LLM_API_KEY=${LLM_API_KEY}
      - WORD_API_TOKEN=${WORD_API_TOKEN}
    restart: unless-stopped
```

---

## 扩展性设计

### 1. 多 LLM 提供商支持

系统设计了 Provider 抽象层，支持切换不同的 LLM 服务：

```python
class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, prompt: str) -> str:
        pass

class DeepSeekProvider(LLMProvider):
    async def generate(self, prompt: str) -> str:
        # 实现 DeepSeek API 调用
        pass

class OpenAIProvider(LLMProvider):
    async def generate(self, prompt: str) -> str:
        # 实现 OpenAI API 调用
        pass
```

### 2. 缓存机制

可扩展 Redis 缓存以提升性能：

- 图表缓存：生成的 PNG 图表缓存 1 小时
- 报告缓存：相同参数的分析报告缓存 24 小时
- 统计结果：中间计算结果缓存

### 3. 异步任务队列

对于大规模数据处理，可集成 Celery 或 RQ：

```python
from celery import Celery

app = Celery('scoremaster', broker='redis://localhost:6379')

@app.task
def analyze_report_async(file_id: str, params: dict):
    # 异步执行分析任务
    pass
```

### 4. 数据持久化

当前使用文件系统存储，可扩展为数据库存储：

- PostgreSQL/MySQL: 存储历史报告、用户数据
- MongoDB: 存储分析结果、日志
- MinIO/OSS: 对象存储图表和报告文件

### 5. 监控与日志

集成监控系统：

- Prometheus + Grafana: 性能监控
- ELK Stack: 日志收集与分析
- Sentry: 错误追踪

---

## 性能优化

### 1. 前端优化

- 代码分割：React 组件按需加载
- 图片压缩：Matplotlib 生成图表时降低 DPI
- CDN 加速：静态资源使用 CDN

### 2. 后端优化

- 异步 I/O: FastAPI 异步处理
- 缓存: Redis 缓存热点数据
- 连接池: HTTP 客户端连接池复用
- 重试机制: LLM API 失败自动重试

### 3. 并发处理

```
单文件分析（当前）:
    User Request → Sequential Processing → Report

多文件并发（扩展）:
    Multiple Users → Worker Pool → Parallel Processing → Reports
```

---

## 安全性

### 1. 输入验证

- 文件类型验证：仅接受 .xlsx 格式
- 文件大小限制：最大 10MB
- 路径遍历保护：`validate_file_path()`

### 2. API 安全

- CORS 配置：限制允许的跨域来源
- 速率限制：防止 API 滥用
- 环境变量：敏感信息不硬编码

### 3. 数据隐私

- 临时文件清理：任务完成后删除上传文件
- 报告生命周期：可设置报告过期自动删除
- HTTPS 加密：生产环境强制 HTTPS

---

## 故障处理

### 异常处理策略

| 异常类型 | 处理方式 | 降级方案 |
|---------|---------|---------|
| LLM API 超时 | 重试 3 次（指数退避） | 使用模板报告 |
| 文件上传失败 | 返回具体错误信息 | 引导用户重新上传 |
| 图表生成失败 | 记录错误日志 | 报告中显示"图表生成失败" |
| 报告组装失败 | 记录详细堆栈 | 提供原始 Markdown + 图片 |

### 健康检查

```python
@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "services": {
            "llm_api": check_llm_connection(),
            "word_api": check_word_api(),
            "storage": check_disk_space()
        }
    }
```

---

## 版本演进

### v1.0（当前版本）

- ✅ 基于 LangExtract 的智能数据清洗
- ✅ 多维度统计分析（D-G/D-E、班级对比）
- ✅ 可视化图表生成
- ✅ AI 智能报告撰写
- ✅ Word/HTML 双格式输出

### v2.0（规划中）

- 🚧 支持多文件批量分析
- 🚧 历史报告管理与对比
- 🚧 数据库持久化
- 🚧 用户认证与权限管理
- 🚧 报告分享与导出
- 🚧 PDF 导出优化

### v3.0（远期规划）

- 🔮 移动端适配
- 🔮 实时协作编辑
- 🔮 多租户支持
- 🔮 更多报告模板
- 🔮 数据可视化增强

---

## 参考文档

- [项目 README](../README_SCOREMASTER.md)
- [API 文档](API.md)
- [开发指南](DEVELOPMENT.md)
- [部署清单](../DEPLOYMENT_CHECKLIST.md)
