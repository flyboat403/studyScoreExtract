# ScoreMaster AI API 文档

## 目录

- [API 概述](#api-概述)
- [认证与授权](#认证与授权)
- [通用响应格式](#通用响应格式)
- [核心 API 端点](#核心-api-端点)
- [SSE 实时通信](#sse-实时通信)
- [错误代码](#错误代码)
- [使用示例](#使用示例)

---

## API 概述

### 基本信息

| 项目 | 说明 |
|------|------|
| API 版本 | v1.0 |
| 基础 URL | `http://your-domain:8000` |
| 数据格式 | JSON |
| 字符编码 | UTF-8 |
| 异步通信 | SSE (Server-Sent Events) |

### 通信协议

1. **REST API**: 普通请求/响应
   - 文件上传、数据查询
   - 报告下载

2. **SSE (Server-Sent Events)**: 实时进度推送
   - 长任务进度通知
   - 保持长连接

---

## 认证与授权

当前版本无需认证（预留接口支持 Token 认证）。

### 请求头

```http
Content-Type: application/json
Accept: application/json
```

### 文件上传

```http
Content-Type: multipart/form-data
```

---

## 通用响应格式

### 成功响应

```json
{
  "success": true,
  "data": {
    // 业务数据
  }
}
```

### 错误响应

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述信息"
  }
}
```

### SSE 事件格式

```
data: {"step": "analyzing", "message": "正在处理...", "progress": 50}

data: {"error": "错误信息"}

data: {"step": "finished", "download_url": "/api/download/report.docx"}
```

---

## 核心 API 端点

### 1. 健康检查

检测系统运行状态。

**请求**

```http
GET /api/health
```

**响应**

```json
{
  "status": "ok"
}
```

**状态码**

- `200 OK`: 系统正常运行

---

### 2. 下载模板

获取标准成绩表模板文件。

**请求**

```http
GET /api/template
```

**响应**

```
Content-Disposition: attachment; filename="standard_score_template.xlsx"
Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
```

**状态码**

- `200 OK`: 模板文件下载成功
- `404 Not Found`: 模板文件不存在

---

### 3. 上传并清洗数据

上传 Excel 文件并执行 LLM 智能清洗。

**请求**

```http
POST /api/upload-and-clean
Content-Type: multipart/form-data
```

**参数**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `file` | File | 是 | Excel 文件 (.xlsx) |

**响应**

```json
{
  "status": "success",
  "file_id": "成绩temp.xlsx",
  "message": "数据清洗完成"
}
```

**错误响应**

```json
{
  "success": false,
  "error": {
    "code": "FILE_UPLOAD_ERROR",
    "message": "文件格式错误，仅支持 .xlsx 格式"
  }
}
```

**状态码**

- `200 OK`: 上传成功
- `400 Bad Request`: 文件格式错误、文件过大
- `500 Internal Server Error`: 清洗失败

**限制**

- 文件大小: 最大 10MB
- Excel 列数: 最多 30 列
- 工作表数量: 最多 20 个

---

### 4. 数据预览

查看清洗后的数据统计信息和样本。

**请求**

```http
GET /api/preview-data?file_id=成绩temp.xlsx
```

**参数**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `file_id` | string | 是 | 文件 ID |

**响应**

```json
{
  "status": "success",
  "stats": {
    "total_rows": 297,
    "unique_subjects": ["语文", "数学", "英语"],
    "unique_classes": ["25级数字媒体2班", "25级机器人1班"]
  },
  "students": 100,
  "classes": 2,
  "subjects": 3,
  "preview": [
    {
      "sheet_source": "Sheet1",
      "student_id": "250800020230",
      "student_name": "徐国桓",
      "student_class": "25级机器人1班",
      "subject": "语文",
      "value": 80.0
    }
  ]
}
```

**状态码**

- `200 OK`: 数据获取成功
- `404 Not Found`: 数据文件不存在
- `500 Internal Server Error`: 读取失败

---

### 5. 启动分析任务（SSE）

启动成绩分析任务，通过 SSE 实时返回进度。

**请求**

```http
GET /api/analyze-v2-stream?file_id=成绩temp.xlsx&ratio_g=60&ratio_e=15&format=html
```

**参数**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `file_id` | string | 是 | 文件 ID |
| `ratio_g` | integer | 否 | D-G 比例 (50-80)，默认 60 |
| `ratio_e` | integer | 否 | D-E 比例 (10-30)，默认 15 |
| `format` | string | 否 | 报告格式 (docx/html/preview)，默认 docx |

**SSE 事件流**

```
# Step 1: 正在加载数据 (10%)
data: {"step": "analyzing", "message": "正在加载数据...", "progress": 10}

# Step 2: 正在进行统计分析 (30%)
data: {"step": "analyzing", "message": "正在进行统计分析...", "progress": 30}

# Step 3: 图表生成完成 (60%)
data: {"step": "analyzing", "message": "图表生成完成！AI 正在撰写分析报告...", "progress": 60}

# Step 4: AI 报告撰写完成 (75%)
data: {
  "step": "analyzing",
  "message": "AI 报告撰写完成！",
  "progress": 75,
  "report_preview": "# 成绩分析报告\n\n## 一、总体概况..."
}

# Step 5: 预览完成 (preview 模式)
data: {"step": "preview_ready", "message": "预览已生成，请选择报告格式", "progress": 75}

# Step 6: 任务完成
data: {
  "step": "finished",
  "message": "分析完成！",
  "download_url": "/api/download/成绩temp.html",
  "progress": 100
}

# 错误事件
data: {"error": "数据文件不存在，请先上传"}
```

**状态码**

- `200 OK`: SSE 连接建立成功
- `400 Bad Request`: 参数错误

**进度说明**

| 进度 | 阶段 | 说明 |
|------|------|------|
| 10% | 数据加载 | 读取 CSV 文件 |
| 30% | 统计分析 | 计算 D-G/D-E、班级对比 |
| 50% | 图表生成 | Matplotlib 渲染 3 张图表 |
| 60% | AI 撰写 | 调用 DeepSeek API |
| 75% | 报告预览 | 返回 Markdown 预览 |
| 100% | 完成 | 组装最终报告 |

---

### 6. 下载报告

下载生成的分析报告。

**请求**

```http
GET /api/download/{filename}
```

**参数**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `filename` | string | 是 | 报告文件名 |

**响应**

```
Content-Disposition: attachment; filename="成绩temp.docx"
Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document
```

**状态码**

- `200 OK`: 文件下载成功
- `404 Not Found`: 文件不存在

---

### 7. 下载 CSV 清洗数据

下载清洗后的原始 CSV 数据。

**请求**

```http
GET /api/download-csv/{filename}
```

**参数**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `filename` | string | 是 | CSV 文件名 (会自动添加 .csv 后缀) |

**响应**

```
Content-Disposition: attachment; filename="成绩temp.xlsx.csv"
Content-Type: text/csv
```

**状态码**

- `200 OK`: 文件下载成功
- `404 Not Found`: 文件不存在

---

## SSE 实时通信

### 连接管理

**建立连接**

```javascript
const eventSource = new EventSource(
  '/api/analyze-v2-stream?file_id=xxx&format=html'
);

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);

  if (data.error) {
    console.error('Error:', data.error);
    eventSource.close();
    return;
  }

  if (data.step === 'finished') {
    console.log('Download URL:', data.download_url);
    eventSource.close();
  }

  // 更新进度条
  updateProgress(data.progress, data.message);
};
```

**断开连接**

```javascript
eventSource.close();
```

### 心跳机制

连接建立后，SSE 会保持长连接。如服务器无活动，连接可能因超时断开。

---

## 错误代码

### HTTP 状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### 业务错误码

| 错误码 | 说明 | 建议处理 |
|--------|------|---------|
| `FILE_UPLOAD_ERROR` | 文件上传失败 | 检查文件格式和大小 |
| `DATA_CLEANING_FAILED` | 数据清洗失败 | 检查 Excel 格式 |
| `NO_VALID_DATA` | 未提取到有效数据 | 检查表头结构 |
| `ANALYSIS_ERROR` | 分析计算失败 | 查看服务器日志 |
| `CHART_GENERATION_ERROR` | 图表生成失败 | 检查数据完整性 |
| `LLM_GENERATION_ERROR` | AI 报告生成失败 | 检查 API 密钥 |
| `REPORT_ASSEMBLY_ERROR` | 报告组装失败 | 重试或联系管理员 |

### 错误响应示例

```json
{
  "success": false,
  "error": {
    "code": "DATA_CLEANING_FAILED",
    "message": "未能在文件中提取有效数据，请检查表格格式"
  }
}
```

---

## 使用示例

### JavaScript/TypeScript

#### 1. 上传文件

```javascript
async function uploadFile(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch('/api/upload-and-clean', {
    method: 'POST',
    body: formData
  });

  const result = await response.json();

  if (result.status === 'success') {
    console.log('File ID:', result.file_id);
    return result.file_id;
  } else {
    console.error('Upload failed:', result.error);
  }
}
```

#### 2. 获取数据预览

```javascript
async function getPreview(fileId) {
  const response = await fetch(`/api/preview-data?file_id=${fileId}`);
  const result = await response.json();

  if (result.status === 'success') {
    console.log('Total records:', result.stats.total_rows);
    console.log('Subjects:', result.stats.unique_subjects);
    return result;
  }
}
```

#### 3. 启动分析（SSE）

```javascript
function startAnalysis(fileId, format = 'html') {
  const url = `/api/analyze-v2-stream?file_id=${fileId}&format=${format}`;
  const eventSource = new EventSource(url);

  eventSource.addEventListener('message', (event) => {
    const data = JSON.parse(event.data);

    // 处理错误
    if (data.error) {
      console.error('Error:', data.error);
      eventSource.close();
      showError(data.error);
      return;
    }

    // 更新进度
    if (data.progress !== undefined) {
      updateProgressBar(data.progress);
      updateStatusMessage(data.message);
    }

    // 显示报告预览
    if (data.report_preview) {
      renderMarkdownPreview(data.report_preview);
    }

    // 分析完成
    if (data.step === 'finished') {
      eventSource.close();
      showDownloadButton(data.download_url);
    }
  });

  eventSource.addEventListener('error', () => {
    console.error('SSE connection error');
    eventSource.close();
  });

  return eventSource;
}
```

#### 4. 下载报告

```javascript
function downloadReport(url) {
  const link = document.createElement('a');
  link.href = url;
  link.download = '成绩分析报告.docx';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}
```

### Python

```python
import requests
import time

# 上传文件
def upload_file(file_path):
    url = 'http://localhost:8000/api/upload-and-clean'
    with open(file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(url, files=files)
        return response.json()

# 获取预览
def get_preview(file_id):
    url = f'http://localhost:8000/api/preview-data?file_id={file_id}'
    response = requests.get(url)
    return response.json()

# 启动分析（使用 requests SSE）
def analyze_stream(file_id):
    url = f'http://localhost:8000/api/analyze-v2-stream?file_id={file_id}&format=html'

    with requests.get(url, stream=True) as r:
        for line in r.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    data_str = line_str[6:]
                    data = json.loads(data_str)

                    if 'error' in data:
                        print(f"Error: {data['error']}")
                        break

                    if data.get('step') == 'finished':
                        print(f"Download URL: {data['download_url']}")
                        break

                    print(f"Progress: {data.get('progress')}% - {data.get('message')}")

# 下载报告
def download_report(download_url, output_path):
    url = f'http://localhost:8000{download_url}'
    response = requests.get(url)
    with open(output_path, 'wb') as f:
        f.write(response.content)

# 完整流程
def main():
    # 上传
    result = upload_file('成绩.xlsx')
    file_id = result['file_id']

    # 预览
    preview = get_preview(file_id)
    print(f"Total: {preview['stats']['total_rows']} rows")

    # 分析
    analyze_stream(file_id)
```

### cURL

```bash
# 健康检查
curl http://localhost:8000/api/health

# 上传文件
curl -X POST http://localhost:8000/api/upload-and-clean \
  -F "file=@成绩.xlsx"

# 获取预览
curl "http://localhost:8000/api/preview-data?file_id=成绩.xlsx"

# 启动分析（SSE 实时输出）
curl -N http://localhost:8000/api/analyze-v2-stream?file_id=成绩.xlsx&format=html

# 下载报告
curl -O http://localhost:8000/api/download/成绩.docx
```

---

## 调试工具

### Swagger UI

访问 `http://your-domain:8000/docs` 查看交互式 API 文档。

### ReDoc

访问 `http://your-domain:8000/redoc` 查看更详细的 API 文档。

### 测试脚本

```bash
# 运行 API 测试
cd backend
python tests/test_api_integration.py
```

---

## 性能考量

### 请求限制

- 并发上传: 当前无限制（建议限制为 10 个/用户）
- 分析队列: 当前串行处理（建议使用 Celery 实现任务队列）
- 文件缓存: 清洗数据缓存 24 小时

### 优化建议

1. **前端**: 使用 `AbortController` 取消长时间运行的分析
2. **后端**: 添加 Redis 缓存，减少重复计算
3. **数据库**: 存储历史分析结果，支持对比分析

---

## 版本变更

### v1.0 (2025-02)

- 初始版本发布
- 支持文件上传、清洗、分析完整流程
- SSE 实时进度推送
- Word/HTML 双格式输出

---

## 支持

如有 API 使用问题，请：

1. 查阅本文档
2. 查看 Swagger UI 文档: `/docs`
3. 提交 Issue: [GitHub Issues](https://github.com/your-repo/issues)
4. 联系技术支持: your-email@example.com
