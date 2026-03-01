# 项目目录结构说明

本文档详细说明 ScoreMaster AI 项目的目录结构和各文件/目录的作用。

---

## 项目根目录

```
studyScoreExtract/
├── backend/                    # 后端服务目录
├── frontend/                   # 前端应用目录
├── docs/                       # 文档目录
├── langextract/                # LangExtract 库源码（依赖）
├── tests/                      # 后端测试目录
├── benchmarks/                 # 性能测试目录
├── examples/                   # 示例代码目录
├── scripts/                    # 脚本工具目录
├── venv/                       # Python 虚拟环境（本地生成）
├── .env                        # 后端环境变量配置
├── .env.example                # 后端环境变量模板
├── .gitignore                  # Git 忽略文件配置
├── .pre-commit-config.yaml     # Git 预提交钩子配置
├── .pylintrc                   # Pylint 代码检查配置
├── pyproject.toml              # Python 项目配置（包含 LangExtract）
├── requirements.txt            # Python 依赖列表
├── Dockerfile                  # Docker 构建配置
├── docker-compose.yml          # Docker Compose 配置
├── autoformat.sh               # 代码自动格式化脚本
├── cleanup.sh                  # 项目清理脚本
├── prompt.txt                  # LLM 提示词模板
├── 方正仿宋_GB2312.ttf          # 中文字体文件
├── LICENSE                     # 开源许可证
├── README.md                   # LangExtract 原始 README
└── README_SCOREMASTER.md       # ScoreMaster AI 项目 README
```

---

## 后端目录结构

```
backend/
├── app/                        # 应用主目录
│   ├── __init__.py             # 应用初始化
│   ├── core/                   # 核心配置模块
│   │   ├── __init__.py
│   │   ├── config.py           # 环境变量配置（Settings 类）
│   │   ├── retry.py            # 重试机制装饰器
│   │   └── exceptions.py       # 自定义异常类
│   │
│   ├── services/               # 业务服务模块
│   │   ├── __init__.py
│   │   ├── cleaner.py          # 数据清洗服务（DataCleaner）
│   │   ├── analyzer_v2.py      # 统计分析引擎（ScoreAnalyzerV2）
│   │   ├── chart_generator.py  # 图表生成服务（ChartGenerator）
│   │   ├── llm_reporter_new.py # AI 报告生成器（LLMReporterV2）
│   │   └── report_assembler.py # 报告组装服务（ReportAssembler）
│   │
│   ├── api/                    # API 路由模块
│   │   └── endpoints/          # API 端点定义（可选）
│   │
│   ├── exceptions.py           # 自定义异常类（顶层）
│   └── main.py                 # FastAPI 应用入口
│
├── uploads/                    # 上传文件临时存储
│   └── *.xlsx                  # 用户上传的 Excel 文件
│
├── reports/                    # 生成的报告存储
│   ├── charts/                 # 生成的图表
│   │   ├── score_distribution.png
│   │   ├── class_comparison.png
│   │   └── radar_chart.png
│   ├── *.xlsx.csv              # 清洗后的 CSV 数据
│   ├── *.docx                  # Word 报告
│   └── *.html                  # HTML 报告
│
├── assets/                     # 静态资源
│   └── standard_score_template.xlsx  # 成绩表模板
│
├── tests/                      # 单元测试
│   ├── __init__.py
│   ├── test_analyzer.py        # 分析器测试
│   ├── test_chart_generator.py # 图表生成测试
│   └── test_api_integration.py # API 集成测试
│
├── __pycache__/                # Python 字节码缓存（自动生成）
├── pyproject.toml              # Python 项目配置
└── requirements.txt            # Python 依赖列表
```

### 后端核心模块详解

#### 1. `app/core/config.py` - 配置管理

**作用**: 管理所有环境变量和配置项

**主要类**:

```python
class Settings(BaseSettings):
    LLM_API_KEY: str                    # DeepSeek API Key
    LLM_BASE_URL: str                   # LLM 基础 URL
    LLM_MODEL_ID: str                   # 模型 ID
    WORD_API_TOKEN: str                 # Word 生成 API Token
    WORD_CONVERT_API_URL: str           # Word 转换 API URL
    CORS_ORIGINS: str                   # CORS 允许的源
    DEBUG: bool                        # 调试模式
    MAX_UPLOAD_SIZE_MB: int             # 最大上传大小
    MAX_EXCEL_COLUMNS: int              # 最大 Excel 列数
    CHINESE_FONT_PATH: str              # 中文字体路径
    # ... 更多配置项
```

**使用**:

```python
from app.core.config import settings

api_key = settings.LLM_API_KEY
font_path = settings.CHINESE_FONT_PATH
```

#### 2. `app/core/retry.py` - 重试机制

**作用**: 为 LLM API 调用提供重试装饰器

**主要装饰器**:

```python
@async_retry(max_attempts=3, base_delay=1.0)
async def call_llm_api(prompt: str) -> str:
    # 自动重试的 LLM API 调用
    pass
```

#### 3. `app/core/exceptions.py` - 自定义异常

**作用**: 定义业务异常类

**异常类型**:

```python
class FileUploadError(Exception):
    """文件上传异常"""

class DataValidationError(Exception):
    """数据验证异常"""

class ScoreAnalysisError(Exception):
    """成绩分析异常"""

class LLMGenerationError(Exception):
    """LLM 生成异常"""
```

#### 4. `app/services/cleaner.py` - 数据清洗

**作用**: 使用 LLM 智能识别和清洗 Excel 数据

**主要类**:

```python
class DataCleaner:
    def __init__(self):
        self.model = OpenAILanguageModel(...)

    def process_file(self, file_path: str) -> pd.DataFrame:
        """处理 Excel 文件，返回清洗后的 DataFrame"""
        # 1. 读取 Excel
        # 2. LLM 提取表头
        # 3. 解析成绩数据
        # 4. 转换为长格式
        pass
```

#### 5. `app/services/analyzer_v2.py` - 统计分析

**作用**: 多维度成绩统计分析

**主要类**:

```python
class ScoreAnalyzerV2:
    def __init__(self, df_clean: pd.DataFrame):
        self.df: pd.DataFrame = df_clean.copy()

    def calculate_dynamic_thresholds(self, ratio_g, ratio_e) -> Dict:
        """计算动态 D-G 和 D-E 阈值"""

    def calculate_class_performance(self) -> pd.DataFrame:
        """计算班级绩效"""

    def analyze_by_subject(self) -> pd.DataFrame:
        """按科目统计分析"""

    def calculate_score_segments(self) -> pd.DataFrame:
        """计算分数段分布"""

    def get_text_summary(self) -> str:
        """生成文本摘要"""
```

#### 6. `app/services/chart_generator.py` - 图表生成

**作用**: 使用 Matplotlib 生成可视化图表

**主要类**:

```python
class ChartGenerator:
    def __init__(self, analyzer, output_dir=None, font_path=None):
        self.analyzer = analyzer
        self.output_dir = output_dir
        self.font_path = font_path

    def plot_score_distribution(self, save=True):
        """生成分数分布图（分组柱状图）"""

    def plot_class_comparison(self, save=True):
        """生成班级对比图（柱状图）"""

    def plot_radar_chart(self, save=True):
        """生成雷达图"""

    def generate_all(self):
        """生成所有图表"""
```

#### 7. `app/services/llm_reporter_new.py` - AI 报告

**作用**: 调用 DeepSeek API 生成智能报告

**主要类**:

```python
class LLMReporterV2:
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.model = OpenAILanguageModel(...)

    async def generate_narrative_report(self, format='markdown'):
        """生成叙述性报告（Markdown 格式）"""
        # 1. 读取统计数据
        # 2. 构造 Prompt
        # 3. 调用 LLM API
        # 4. 返回 Markdown
        pass
```

#### 8. `app/services/report_assembler.py` - 报告组装

**作用**: 将 Markdown 和图表组装成最终报告

**主要函数**:

```python
async def create_word_report_via_api(
    markdown: str,
    chart_paths: Dict,
    output_path: str
):
    """调用外部 API 生成 Word 报告"""

def create_html_report(
    markdown: str,
    chart_paths: Dict,
    output_path: str
):
    """生成 HTML 报告"""
```

#### 9. `app/main.py` - 应用入口

**作用**: FastAPI 应用初始化和路由定义

**主要功能**:

```python
app = FastAPI(title="ScoreMaster AI API")

# CORS 中间件
app.add_middleware(CORSMiddleware, ...)

# 异常处理
@app.exception_handler(HTTPException)
async def http_exception_handler(...)

# API 路由
@app.post("/api/upload-and-clean")
async def upload_and_clean(file: UploadFile = File(...))

@app.get("/api/analyze-v2-stream")
async def analyze_v2_stream(file_id, ratio_g, ratio_e, format):
    # 返回 StreamingResponse (SSE)
```

---

## 前端目录结构

```
frontend/
├── src/                        # 源代码目录
│   ├── main.jsx                # 应用入口
│   ├── App.jsx                 # 主应用组件
│   │
│   ├── components/             # React 组件
│   │   ├── UploadStep.jsx      # 上传步骤组件
│   │   ├── PreviewStep.jsx     # 预览步骤组件
│   │   ├── ConfigStep.jsx      # 配置步骤组件
│   │   ├── AnalysisStep.jsx    # 分析步骤组件
│   │   ├── ResultStep.jsx      # 结果步骤组件
│   │   ├── ProgressBar.jsx     # 进度条组件
│   │   ├── ErrorMessage.jsx    # 错误提示组件
│   │   ├── LoadingSpinner.jsx  # 加载动画组件
│   │   └── ErrorBoundary.jsx   # 错误边界组件
│   │
│   ├── hooks/                  # 自定义 Hooks
│   │   └── useSSE.js           # SSE 连接 Hook
│   │
│   ├── utils/                  # 工具函数
│   │   └── api.js              # API 请求封装
│   │
│   └── assets/                 # 静态资源
│       └── logo.png            # Logo 图片
│
├── public/                     # 公共静态资源
│   ├── vite.svg                # Vite 图标
│   └── index.html              # HTML 模板
│
├── dist/                       # 打包构建输出（自动生成）
├── node_modules/               # Node 依赖（自动生成）
├── .env                        # 环境变量配置
├── .env.example                # 环境变量模板
├── .gitignore                  # Git 忽略文件配置
├── index.html                  # 入口 HTML 文件
├── package.json                # Node 项目配置
├── vite.config.js              # Vite 构建配置
└── README.md                   # 前端说明文档
```

### 前端核心组件详解

#### 1. `App.jsx` - 主应用组件

**作用**: 管理整个应用的逻辑流程

**主要功能**:

- 管理步骤状态（上传 → 预览 → 配置 → 分析 → 结果）
- 处理文件上传和数据预览
- 启动分析任务（SSE 连接）
- 显示进度和错误信息

**核心代码**:

```jsx
function App() {
  const [step, setStep] = useState(1);  // 1-5 步骤
  const [fileId, setFileId] = useState(null);
  const [previewData, setPreviewData] = useState(null);
  const [analysisConfig, setAnalysisConfig] = useState({
    ratio_g: 60,
    ratio_e: 15,
    format: 'html'
  });

  return (
    <div className="app">
      <Header />
      <main>
        {step === 1 && <UploadStep onNext={handleUpload} />}
        {step === 2 && <PreviewStep data={previewData} onNext={() => setStep(3)} />}
        {step === 3 && (
          <ConfigStep
            config={analysisConfig}
            onChange={setAnalysisConfig}
            onNext={handleStartAnalysis}
          />
        )}
        {step === 4 && <AnalysisStep fileId={fileId} config={analysisConfig} onComplete={() => setStep(5)} />}
        {step === 5 && <ResultStep downloadUrl={downloadUrl} onReset={reset} />}
      </main>
    </div>
  );
}
```

#### 2. `components/UploadStep.jsx` - 上传组件

**作用**: 处理文件上传

**主要功能**:

- 拖放上传
- 点击上传
- 文件格式验证
- 进度显示

#### 3. `components/AnalysisStep.jsx` - 分析组件

**作用**: 显示分析进度和结果

**主要功能**:

- 建立 SSE 连接
- 接收实时进度更新
- 显示进度条和状态信息
- 处理分析完成事件

#### 4. `hooks/useSSE.js` - SSE Hook

**作用**: 封装 SSE 连接逻辑

**主要功能**:

```javascript
function useSSE(url, onMessage, onError) {
  useEffect(() => {
    const eventSource = new EventSource(url);

    eventSource.addEventListener('message', (event) => {
      const data = JSON.parse(event.data);
      onMessage(data);
    });

    eventSource.addEventListener('error', () => {
      eventSource.close();
      onError(new Error('SSE connection failed'));
    });

    return () => {
      eventSource.close();
    };
  }, [url, onMessage, onError]);
}
```

---

## 文档目录结构

```
docs/
├── ARCHITECTURE.md             # 系统架构文档
├── API.md                      # API 接口文档
└── DEVELOPMENT.md              # 开发与部署指南
```

---

## 配置文件说明

### `backend/.env` - 后端环境变量

```bash
# LLM API 配置
LLM_API_KEY=sk-xxxxxxxx
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL_ID=deepseek-chat

# Word 生成 API
WORD_API_TOKEN=gyzgAPI_ToDocx
WORD_CONVERT_API_URL=http://api.gyzg.com.cn:5000/api/convert

# CORS 配置
CORS_ORIGINS=http://localhost:5173,http://192.168.80.187:5173

# 调试模式
DEBUG=false

# 文件限制
MAX_UPLOAD_SIZE_MB=10
MAX_EXCEL_COLUMNS=30
MAX_SHEETS=20
MAX_PROCESS_TIME=1200

# 分析参数
DEFAULT_RATIO_G=60
DEFAULT_RATIO_E=15
MIN_RATIO_G=50
MAX_RATIO_G=80
MIN_RATIO_E=10
MAX_RATIO_E=30

# 路径配置
CHINESE_FONT_PATH=/root/studyScoreExtract/方正仿宋_GB2312.ttf
```

### `frontend/.env` - 前端环境变量

```bash
# 后端 API 地址
VITE_API_BASE_URL=http://localhost:8000
```

---

## Git 目录说明

```
.git/                        # Git 版本控制目录
├── HEAD                      # 当前分支引用
├── config                    # 仓库配置
├── objects/                  # Git 对象存储
├── refs/                     # 分支和标签引用
└── hooks/                    # Git 钩子
```

---

## 构建产物目录（自动生成）

```
backend/__pycache__/          # Python 字节码缓存
frontend/dist/                 # 前端打包输出
frontend/node_modules/         # Node 依赖
venv/                          # Python 虚拟环境
```

**注意**: 这些目录在 `.gitignore` 中，不会被提交到 Git。

---

## 临时文件目录（运行时生成）

```
/backend/uploads/              # 上传文件临时存储（任务完成后可清理）
/backend/reports/              # 生成的报告（临时占用）
/tmp/*.log                     # 运行日志
```

---

## LangExtract 库目录说明

项目基于 LangExtract 库构建，LangExtract 源码位于项目根目录的 `langextract/` 目录。

```
langextract/
├── langextract/               # LangExtract 源码
│   ├── __init__.py
│   ├── extract.py             # 核心提取功能
│   ├── data/                  # 数据模型
│   ├── providers/             # LLM 提供商
│   └── io/                    # I/O 工具
├── examples/                  # 示例代码
├── tests/                     # LangExtract 测试
├── pyproject.toml             # LangExtract 项目配置
└── README.md                  # LangExtract 文档（已备份为 README_LANGEXTRACT.md）
```

**重要**: 不要修改 `langextract/` 目录下的代码，如需扩展，应在 `backend/app/services/` 中实现。

---

## 数据流向目录说明

### 输入数据流

```
用户上传
  ↓
backend/uploads/成绩temp.xlsx (临时存储)
  ↓
DataCleaner.process_file()
  ↓
backend/reports/成绩temp.xlsx.csv (清洗数据)
```

### 输出数据流

```
ScoreAnalyzerV2
  ↓
backend/reports/charts/ (三个 PNG 图表)
  ├─ score_distribution.png
  ├─ class_comparison.png
  └─ radar_chart.png
  ↓
LLMReporterV2 → Markdown 文本
  ↓
ReportAssembler
  ↓
backend/reports/成绩temp.docx (Word 报告)
backend/reports/成绩temp.html (HTML 报告)
```

---

## 关键路径总结

| 路径 | 类型 | 说明 |
|------|------|------|
| `backend/app/main.py` | 文件 | FastAPI 应用入口 |
| `backend/app/services/` | 目录 | 业务服务模块 |
| `backend/app/core/config.py` | 文件 | 配置管理 |
| `frontend/src/App.jsx` | 文件 | 前端主组件 |
| `frontend/src/components/` | 目录 | React 组件 |
| `backend/uploads/` | 目录 | 上传文件临时存储 |
| `backend/reports/` | 目录 | 生成的报告 |
| `.env` | 文件 | 后端环境变量 |
| `frontend/.env` | 文件 | 前端环境变量 |
| `prompt.txt` | 文件 | LLM 提示词模板 |
| `方正仿宋_GB2312.ttf` | 文件 | 中文字体 |

---

## 扩展开发指南

### 添加新的分析指标

1. 在 `backend/app/services/analyzer_v2.py` 中添加新方法
2. 调用新方法并获取结果
3. 更新 `LLMReporterV2` 构造 Prompt
4. 在 `ChartGenerator` 中添加可视化（可选）

### 添加新的报告格式

1. 在 `backend/app/services/report_assembler.py` 中添加新函数
2. 更新 API 端点支持新格式
3. 更新前端格式选择器

### 添加新的图表类型

1. 在 `backend/app/services/chart_generator.py` 中添加新方法
2. 更新 `generate_all()` 方法调用新方法
3. 在 LLM Prompt 中添加图表占位符
4. 更新 `ReportAssembler` 嵌入新图表

---

## 注意事项

1. **不要提交**:
   - `venv/` - Python 虚拟环境
   - `frontend/node_modules/` - Node 依赖
   - `backend/reports/` - 生成的报告（临时文件）
   - `backend/uploads/` - 上传文件（临时文件）
   - `.env` - 环境变量（包含敏感信息）
   - `__pycache__/` - Python 缓存
   - `*.pyc` - Python 字节码

2. **需要提交**:
   - 代码逻辑文件
   - 配置文件（`.env.example`, `vite.config.js`）
   - 文档文件（`docs/`）
   - 测试文件（`tests/`, `frontend/tests/`）

3. **安全注意**:
   - 永远不要在代码中硬编码 API Key
   - 使用 `.env.env` 保护敏感信息
   - `.env` 文件必须加入 `.gitignore`

---

## 获取帮助

如需了解更多目录结构或模块功能：

1. 查阅具体文件的代码注释
2. 阅读相关模块的文档字符串
3. 参考本文档对应章节
4. 查看测试文件了解使用示例

---

**最后更新**: 2025-02-21
