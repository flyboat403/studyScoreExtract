# ScoreMaster AI - 智学生成绩分析系统

<div align="center">

![ScoreMaster AI](https://img.shields.io/badge/ScoreMaster-AI-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104%2B-red)
![React](https://img.shields.io/badge/React-18%2B-cyan)
![License](https://img.shields.io/badge/License-Apache%202.0-orange)

**基于 LLM 的智能成绩分析、图表生成与自动化报告系统**

[功能特性](#功能特性) • [快速开始](#快速开始) • [部署文档](#部署文档) • [API 文档](#api-文档)

</div>

---

## 📋 项目简介

ScoreMaster AI 是一个基于深度学习大语言模型（LLM）的学生成绩智能分析系统，能够自动从Excel成绩表中提取数据、进行多维度统计分析、生成可视化图表，并撰写专业的分析报告。

### 核心能力

- 🤖 **AI 数据清洗** - 使用 LangExtract + LLM 智能识别复杂表格结构
- 📊 **动态阈值分析** - 根据数据分布自动计算 D-G（及格线）和 D-E（优秀线）
- 📈 **多维可视化** - 自动生成分数分布图、班级对比图、雷达图等
- 📝 **智能报告生成** - AI 自动撰写包含数据分析、教学建议的专业报告
- 🎨 **多格式输出** - 支持 Word、HTML、PDF 多种报告格式

---

## 🎯 功能特性

### 1. 智能数据上传与清洗

- 支持复杂多表头 Excel 文件（合并单元格、跨行表头）
- LLM 自动识别科目列、学生信息列、成绩列
- 自动过滤无效数据（排名、总分、备注等）
- 数据健康度检查与智能修复

### 2. 多维度统计与分析

- **动态阈值计算**：基于数据分布自动设定及格线和优秀线
- **班级表现对比**：横向对比各班级在不同科目上的表现
- **分数段分布**：自动统计 60分以下、60-79、80-89、90分以上各段人数
- **标准差分析**：评估班级整体离散程度

### 3. 可视化图表

- **分数分布图**（分组柱状图）- 直观对比各科目的平均分、最高分、最低分、中位数
- **班级对比图** - 各班级各学科平均分对比
- **雷达图** - 多维度综合能力分析

### 4. AI 智能报告撰写

- 自动生成分数统计表、班级表现表、分数段分布表
- 基于数据洞察撰写深度分析
- 提供针对性教学改进建议
- 支持中英文双语报告

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- Docker（可选）

### 1. 克隆项目

```bash
git clone <repository-url>
cd studyScoreExtract
```

### 2. 后端配置

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入 DeepSeek API Key
```

### 3. 前端配置

```bash
cd frontend

# 安装依赖
npm install

# 更新前端 API 地址
cp .env.example .env
# 编辑 VITE_API_BASE_URL 为后端地址

# 启动开发服务器
npm run dev
```

### 4. 启动后端

```bash
# 开发模式（自动重载）
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 生产模式
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### 5. 访问系统

- 前端界面：http://localhost:5173
- 后端 API：http://localhost:8000
- Swagger 文档：http://localhost:8000/docs

---

## 📖 使用指南

### Step 1: 下载模板

访问首页下载标准成绩表模板，或直接上传符合格式的 Excel 文件。

### Step 2: 上传成绩数据

- 支持拖拽上传或点击选择
- 系统自动识别表格结构
- 实时数据预览与清洗

### Step 3: 配置分析参数

- **D-G 比例**：及格线设定（默认 60%）
- **D-E 比例**：优秀线设定（默认 15%）
- **报告格式**：Word、HTML 或 PDF

### Step 4: 生成报告

- 实时进度显示：数据加载 → 统计分析 → 图表生成 → AI撰写 → 报告组装
- 支持预览模式（快速生成图表和 LLM 分析）
- 一键下载最终报告

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    用户界面 (React)                       │
│  ┌────────┐  ┌────────┐  ┌──────────┐  ┌────────────┐ │
│  │ 文件上传│→ │数据预览│→ │参数配置  │→ │结果展示    │ │
│  └────────┘  └────────┘  └──────────┘  └────────────┘ │
└─────────────────────────────────────────────────────────┘
                          ↕ API (SSE)
┌─────────────────────────────────────────────────────────┐
│                   后端服务 (FastAPI)                     │
│  ┌─────────────┐   ┌──────────────┐   ┌──────────────┐ │
│  │ DataCleaner │ → │ScoreAnalyzer │ → │ ChartGenerator│ │
│  │             │   │              │   │              │ │
│  │ LLM智能识别  │   │ 动态阈值计算  │   │ Matplotlib   │ │
│  │ 数据清洗     │   │ 班级对比分析  │   │ 图表生成     │ │
│  └─────────────┘   └──────────────┘   └──────────────┘ │
│                                          ↕               │
│                              ┌──────────────────────┐   │
│                              │  LLMReporterV2       │   │
│                              │                      │   │
│                              │  DeepSeek API        │   │
│                              │  智能报告撰写         │   │
│                              └──────────────────────┘   │
│                                          ↕               │
│                              ┌──────────────────────┐   │
│                              │  ReportAssembler     │   │
│                              │                      │   │
│                              │  Word/HTML 组装       │   │
│                              │  嵌入 Base64 图片     │   │
│                              └──────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### 核心组件

| 组件 | 说明 | 技术栈 |
|------|------|--------|
| **DataCleaner** | LLM驱动的智能数据清洗 | LangExtract + DeepSeek |
| **ScoreAnalyzerV2** | 多维度统计分析 | Pandas + NumPy |
| **ChartGenerator** | 可视化图表生成 | Matplotlib + Seaborn |
| **LLMReporterV2** | AI报告撰写 | DeepSeek API |
| **ReportAssembler** | 报告组装与导出 | python-docx + Jinja2 |

---

## 📁 项目结构

```
studyScoreExtract/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── core/              # 核心配置
│   │   │   ├── config.py      # 环境变量配置
│   │   │   ├── retry.py       # 重试机制
│   │   │   └── exceptions.py  # 自定义异常
│   │   ├── services/          # 业务逻辑
│   │   │   ├── cleaner.py     # 数据清洗服务
│   │   │   ├── analyzer_v2.py # 统计分析引擎
│   │   │   ├── chart_generator.py     # 图表生成
│   │   │   ├── llm_reporter_new.py   # AI报告器
│   │   │   └── report_assembler.py   # 报告组装
│   │   └── main.py            # FastAPI 应用入口
│   ├── uploads/               # 上传文件临时存储
│   ├── reports/               # 生成的报告存储
│   │   └── charts/            # 生成的图表
│   └── requirements.txt       # Python 依赖
│
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── components/        # React 组件
│   │   │   ├── ErrorBoundary.jsx
│   │   │   └── ...
│   │   ├── App.jsx           # 主应用组件
│   │   └── main.jsx          # 入口文件
│   ├── public/                # 静态资源
│   ├── package.json           # Node 依赖
│   └── .env.example           # 环境变量模板
│
├── docs/                      # 文档目录
│   ├── ARCHITECTURE.md        # 架构文档
│   ├── API.md                 # API 文档
│   └── DEVELOPMENT.md         # 开发指南
│
├── .env.example              # 后端环境变量模板
├── prompt.txt                # LLM 提示词模板
├── 方正仿宋_GB2312.ttf       # 中文字体文件
└── README.md                 # 项目说明
```

---

## 🔧 配置说明

### 后端环境变量 (.env)

```bash
# LLM 配置
LLM_API_KEY=sk-xxxxxxxx          # DeepSeek API Key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL_ID=deepseek-chat

# Word 文档生成 API
WORD_API_TOKEN=gyzgAPI_ToDocx
WORD_CONVERT_API_URL=http://api.gyzg.com.cn:5000/api/convert

# CORS 配置
CORS_ORIGINS=http://localhost:3000,http://192.168.80.187:3000

# 文件上传限制
MAX_UPLOAD_SIZE_MB=10
MAX_EXCEL_COLUMNS=30

# 路径配置
CHINESE_FONT_PATH=/root/studyScoreExtract/方正仿宋_GB2312.ttf
```

### 前端环境变量 (frontend/.env)

```bash
VITE_API_BASE_URL=http://localhost:8000
```

---

## 📚 API 文档

详细的 API 文档请参阅 [docs/API.md](docs/API.md)

### 主要端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/upload-and-clean` | POST | 上传并清洗数据 |
| `/api/preview-data` | GET | 获取数据预览 |
| `/api/analyze-v2-stream` | GET | 启动分析任务（SSE） |
| `/api/download/{filename}` | GET | 下载生成的报告 |
| `/api/template` | GET | 下载标准模板 |
| `/health` | GET | 健康检查 |

实时交互通过 Server-Sent Events (SSE) 实现，前端可实时接收分析进度。

---

## 🧪 测试

```bash
# 后端测试
cd backend
pytest tests/

# 前端测试
cd frontend
npm test

# 端到端测试
npm run test:e2e
```

---

## 📦 部署

### Docker 部署

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

### 传统部署

详细的部署文档请参阅 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)

---

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出新功能建议！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目基于 Apache 2.0 许可证开源。详见 [LICENSE](LICENSE) 文件。

---

## 🙏 致谢

- [LangExtract](https://github.com/google/langextract) - LLM 驱动的数据提取库
- [FastAPI](https://fastapi.tiangolo.com/) - 现代 Python Web 框架
- [React](https://react.dev/) - 用户界面框架
- [DeepSeek](https://www.deepseek.com/) - LLM API 服务

---

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- 提交 Issue：[GitHub Issues](https://github.com/your-repo/issues)
- 邮箱：your-email@example.com

---

<div align="center">

**如有帮助，请给个 ⭐️ Star 支持一下！**

Made with ❤️ by ScoreMaster AI Team

</div>
