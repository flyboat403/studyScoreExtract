# ScoreMaster AI 开发与部署指南

## 目录

- [开发环境搭建](#开发环境搭建)
- [本地开发](#本地开发)
- [代码规范](#代码规范)
- [测试](#测试)
- [部署](#部署)
- [故障排查](#故障排查)
- [常见问题](#常见问题)

---

## 开发环境搭建

### 系统要求

- **操作系统**: Linux (Ubuntu 20.04+ 推荐), macOS, Windows (WSL2)
- **Python**: 3.10+
- **Node.js**: 18+
- **内存**: 最低 4GB，推荐 8GB+
- **磁盘**: 最低 10GB 可用空间

### 1. 克隆项目

```bash
git clone <repository-url>
cd studyScoreExtract
```

### 2. 后端环境配置

#### 安装 Python 依赖

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 验证安装
python -c "import fastapi, pandas, matplotlib; print('OK')"
```

#### 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件
nano .env
```

**必需配置项**:

```bash
# LLM API 配置
LLM_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx  # DeepSeek API Key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL_ID=deepseek-chat

# Word 生成 API
WORD_API_TOKEN=gyzgAPI_ToDocx
WORD_CONVERT_API_URL=http://api.gyzg.com.cn:5000/api/convert

# CORS 配置 (本地开发)
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# 文件上传限制
MAX_UPLOAD_SIZE_MB=10
MAX_EXCEL_COLUMNS=30

# 路径配置
CHINESE_FONT_PATH=/path/to/方正仿宋_GB2312.ttf
```

#### 安装中文字体

**Ubuntu/Debian**:

```bash
sudo apt update
sudo apt install fonts-noto-cjk
```

**macOS**:

```bash
brew install --cask font-noto-sans-cjk-sc
```

**字体文件**:

项目已包含 `方正仿宋_GB2312.ttf` 文件，可确保 `CHINESE_FONT_PATH` 指向正确路径。

### 3. 前端环境配置

#### 安装 Node.js 依赖

```bash
cd frontend

# 安装依赖
npm install

# 验证安装
npm run --version  # 检查 npm 版本
```

#### 配置前端环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件
nano .env
```

**配置项**:

```bash
# 后端 API 地址
VITE_API_BASE_URL=http://localhost:8000
```

---

## 本地开发

### 启动后端服务

#### 方式 1: 使用 uvicorn（推荐）

```bash
cd backend

# 开发模式（自动重载）
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 查看日志
tail -f /tmp/uvicorn.log
```

#### 方式 2: 使用 Docker

```bash
# 构建镜像
docker build -t scoremaster-backend ./backend

# 运行容器
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/backend/uploads:/app/uploads \
  -v $(pwd)/backend/reports:/app/reports \
  --env-file .env \
  scoremaster-backend
```

### 启动前端服务

```bash
cd frontend

# 开发模式
npm run dev

# 生产构建
npm run build

# 预览生产构建
npm run preview
```

### 访问应用

- **前端开发界面**: http://localhost:5173
- **后端 API**: http://localhost:8000
- **Swagger 文档**: http://localhost:8000/docs
- **ReDoc 文档**: http://localhost:8000/redoc

### 开发工作流

1. 修改代码
2. 后端自动重载（uvicorn `--reload`）
3. 前端热更新（Vite HMR）
4. 测试功能
5. 提交代码

---

## 代码规范

### Python 代码规范

项目使用以下工具保持代码风格一致：

```bash
# 自动格式化代码
./autoformat.sh

# 或单独执行
isort backend/app backend/tests --profile google --line-length 80
pyink backend/app backend/tests --config backend/pyproject.toml
```

#### 代码风格指南

- 使用 Google Python Style Guide
- 行长度限制: 80 字符
- 使用类型注解（Type Hints）
- 文档字符串格式: Google Style

**示例**:

```python
from typing import Dict, List

def analyze_scores(scores: List[float]) -> Dict[str, float]:
    """Calculate basic statistics for score list.

    Args:
        scores: List of score values.

    Returns:
        Dictionary containing mean, max, min, std.
    """
    import pandas as pd

    series = pd.Series(scores)
    return {
        'mean': round(series.mean(), 2),
        'max': round(series.max(), 2),
        'min': round(series.min(), 2),
        'std': round(series.std(), 2),
    }
```

### JavaScript/React 代码规范

```bash
# 检查代码规范
npm run lint

# 自动修复
npm run lint:fix
```

#### 代码风格指南

- 使用 ESLint + Prettier
- 使用函数组件 + Hooks
- 组件命名: PascalCase
- 常量命名: UPPER_SNAKE_CASE

**示例**:

```jsx
import { useState, useEffect } from 'react';

const AnalysisStep = ({ fileId, onProgress }) => {
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState(null);

  useEffect(() => {
    // EventSource 连接
  }, [fileId]);

  if (error) {
    return <ErrorMessage message={error} />;
  }

  return (
    <div className="analysis-step">
      <ProgressBar value={progress} />
      <StatusMessage />
    </div>
  );
};
```

### Git 提交规范

提交信息格式:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type 类型**:

- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 重构
- `test`: 测试相关
- `chore`: 构建/工具相关

**示例**:

```
feat(analyzer): add dynamic threshold calculation

- Implement D-G line calculation based on quantile
- Add D-E line for excellence threshold
- Update API to accept customization parameters

Closes #123
```

---

## 测试

### 后端测试

```bash
cd backend

# 运行所有测试
pytest tests/

# 运行特定测试文件
pytest tests/test_analyzer.py

# 查看覆盖率
pytest --cov=app tests/
```

### 前端测试

```bash
cd frontend

# 运行单元测试
npm test

# 运行端到端测试
npm run test:e2e
```

### 集成测试

```bash
# 完整流程测试
python tests/integration_test.py

# 测试示例上传
curl -X POST http://localhost:8000/api/upload-and-clean \
  -F "file=@tests/fixtures/sample_scores.xlsx"
```

---

## 部署

### Docker 部署

#### 1. 构建 Docker 镜像

```bash
# 后端镜像
docker build -t scoremaster-backend:latest ./backend

# 前端构建（可选，也可直接部署 dist 目录）
cd frontend && npm run build && cd ..
```

#### 2. Docker Compose

创建 `docker-compose.yml`:

```yaml
version: '3.8'

services:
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
      - CORS_ORIGINS=${CORS_ORIGINS}
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3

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
    restart: unless-stopped
```

#### 3. 启动服务

```bash
# 加载环境变量
export $(cat .env | grep -v '^#' | xargs)

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f backend

# 停止服务
docker-compose down
```

### 传统部署

#### 1. 系统服务配置

创建 `/etc/systemd/system/scoremaster-backend.service`:

```ini
[Unit]
Description=ScoreMaster AI Backend
After=network.target

[Service]
Type=notify
User=www-data
WorkingDirectory=/var/www/scoremaster/backend
Environment="PATH=/var/www/scoremaster/venv/bin"
ExecStart=/var/www/scoremaster/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

#### 2. Nginx 配置

创建 `/etc/nginx/sites-available/scoremaster`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /var/www/scoremaster/frontend/dist;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # 后端 API 代理
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_buffering off;
    }

    # SSE 流式响应
    location /api/analyze-v2-stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Connection '';
        proxy_http_version 1.1;
        proxy_buffering off;
        chunked_transfer_encoding off;
    }
}
```

#### 3. 启动服务

```bash
# 启用站点
sudo ln -s /etc/nginx/sites-available/scoremaster /etc/nginx/sites-enabled/

# 测试配置
sudo nginx -t

# 重启 Nginx
sudo systemctl restart nginx

# 启动后端
sudo systemctl enable scoremaster-backend
sudo systemctl start scoremaster-backend

# 查看状态
sudo systemctl status scoremaster-backend
```

### SSL 证书配置（HTTPS）

```bash
# 使用 Let's Encrypt
sudo apt install certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo certbot renew --dry-run
```

---

## 故障排查

### 后端问题

#### 1. Uvicorn 启动失败

**症状**: `uvicorn app.main:app` 命令无响应或报错

**排查步骤**:

```bash
# 检查 Python 环境
python --version
which python

# 检查依赖安装
pip list | grep fastapi
pip list | grep uvicorn

# 尝试详细日志
uvicorn app.main:app --host 0.0.0.0 --port 8000 --log-level debug
```

**常见原因**:

- Python 版本过低 (< 3.10)
- 依赖未正确安装
- 端口 8000 被占用

**解决方案**:

```bash
# 升级 Python
sudo apt update
sudo apt install python3.11

# 重新安装依赖
pip install --upgrade -r backend/requirements.txt

# 释放端口
sudo lsof -ti:8000 | xargs kill -9
```

#### 2. LLM API 调用失败

**症状**: 报告生成时出现 "LLM Generation Error"

**排查步骤**:

```bash
# 检查 API Key
echo $LLM_API_KEY

# 测试 API 连接
curl -X POST https://api.deepseek.com/v1/chat/completions \
  -H "Authorization: Bearer $LLM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "deepseek-chat", "messages": [{"role": "user", "content": "test"}]}'
```

**常见原因**:

- API Key 无效或过期
- 网络连接问题
- API 服务限流

**解决方案**:

```bash
# 更新 API Key
nano .env
# 修改 LLM_API_KEY=sk-xxxxxxxxx

# 重启服务
pkill -f uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### 3. 图表生成失败

**症状**: 图表显示"无数据"或生成失败

**排查步骤**:

```bash
# 检查中文字体
ls -lh 方正仿宋_GB2312.ttf

# 检查数据
head -5 backend/reports/成绩temp.xlsx.csv

# 查看日志
tail -100 /tmp/uvicorn.log | grep -i chart
```

**常见原因**:

- 中文字体未安装或路径错误
- 数据格式不正确
- Matplotlib 缓存问题

**解决方案**:

```bash
# 安装字体
sudo apt install fonts-noto-cjk

# 清除 Matplotlib 缓存
rm -rf ~/.cache/matplotlib/

# 更新配置
nano .env
# CHINESE_FONT_PATH=/usr/share/fonts/noto/NotoSansCJK-Regular.ttc
```

### 前端问题

#### 1. npm install 失败

**症状**: `npm install` 提示权限错误或依赖冲突

**排查步骤**:

```bash
# 清除缓存
npm cache clean --force

# 删除 node_modules
rm -rf node_modules package-lock.json

# 重新安装
npm install
```

#### 2. API 连接失败

**症状**: 前端无法连接后端 API

**排查步骤**:

```bash
# 检查环境变量
cat frontend/.env

# 检查后端是否运行
curl http://localhost:8000/api/health

# 检查 CORS 配置
cat backend/.env | grep CORS_ORIGINS
```

**解决方案**:

```bash
# 更新前端配置
nano frontend/.env
# VITE_API_BASE_URL=http://your-backend-ip:8000

# 重启前端
npm run dev
```

---

## 常见问题

### Q1: Docker 构建失败

**问题**: `docker build` 报错

**原因**: 网络问题、Docker 镜像源问题

**解决方案**:

```bash
# 配置 Docker 镜像加速
sudo nano /etc/docker/daemon.json

{
  "registry-mirrors": [
    "https://docker.mirrors.ustc.edu.cn"
  ]
}

sudo systemctl restart docker
```

### Q2: 上传大文件超时

**问题**: 上传 >5MB 的文件时超时

**解决方案**:

```bash
# Nginx 增加超时时间
nano /etc/nginx/sites-available/scoremaster

client_max_body_size 20M;
proxy_connect_timeout 300s;
proxy_send_timeout 300s;
proxy_read_timeout 300s;

sudo systemctl restart nginx
```

### Q3: 跨域 (CORS) 错误

**问题**: 前端访问后端 API 时控制台报 CORS 错误

**解决方案**:

```bash
# 检查后端 CORS 配置
cat backend/.env | grep CORS

# 确保前端地址在允许列表中
CORS_ORIGINS=http://localhost:5173,http://your-frontend-domain
```

### Q4: SSE 连接断开

**问题**: 分析过程中进度条突然停止

**原因**: 反向代理未正确配置 SSE

**解决方案**:

```nginx
# Nginx SSE 配置
location /api/analyze-v2-stream {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Connection '';
    proxy_http_version 1.1;
    proxy_buffering off;
    chunked_transfer_encoding off;
    proxy_read_timeout 600s;
}
```

### Q5: 报告下载失败

**问题**: 点击下载按钮无响应或失败

**排查步骤**:

```bash
# 检查文件是否存在
ls -lh backend/reports/

# 检查文件权限
ls -la backend/reports/成绩temp.docx

# 查看后端日志
tail -50 /tmp/uvicorn.log | grep download
```

**解决方案**:

```bash
# 确保目录权限正确
sudo chmod -R 755 backend/reports
sudo chown -R www-data:www-data backend/reports
```

---

## 性能优化

### 后端优化

1. **启用 Gzip 压缩**

```python
# main.py
from fastapi.middleware.gzip import GZipMiddleware

app.add_middleware(GZipMiddleware, minimum_size=1000)
```

2. **静态文件缓存**

```nginx
# nginx.conf
location /static/ {
    expires 30d;
    add_header Cache-Control "public, immutable";
}
```

3. **数据库连接池**（如果使用数据库）

```python
# config.py
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)
```

### 前端优化

1. **代码分割**

```jsx
// 使用 React.lazy
const AnalysisStep = React.lazy(() => import('./components/AnalysisStep'));
```

2. **图片优化**

```jsx
// 使用 lazy loading
<img src={chartImage} loading="lazy" alt="图表" />
```

3. **CDN 加速**

```html
<!-- index.html -->
<script src="https://cdn.jsdelivr.net/npm/react@18/umd/react.production.min.js"></script>
```

---

## 监控与日志

### 后端日志

```bash
# 查看实时日志
tail -f /tmp/uvicorn.log

# 查看错误日志
grep ERROR /tmp/uvicorn.log

# 日志轮转配置
/etc/logrotate.d/scoremaster
```

### 前端日志

```bash
# 查看浏览器控制台
# F12 → Console

# 错误追踪
window.addEventListener('error', (event) => {
  console.error('Error:', event.error);
});
```

### 性能监控

```bash
# 使用 Prometheus + Grafana
docker-compose -f docker-compose.monitoring.yml up -d
```

---

## 安全最佳实践

1. **敏感信息保护**

```bash
# 不要把 .env 提交到 Git
echo ".env" >> .gitignore
echo "backend/.env" >> .gitignore
```

2. **定期更新依赖**

```bash
# 检查过时依赖
pip list --outdated
npm outdated

# 更新依赖
pip install --upgrade -r requirements.txt
npm update
```

3. **启用 HTTPS**

```bash
# 使用 Let's Encrypt 免费 SSL 证书
sudo certbot --nginx -d your-domain.com
```

---

## 参考资源

- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [React 官方文档](https://react.dev/)
- [LangExtract 文档](https://github.com/google/langextract)
- [Docker 文档](https://docs.docker.com/)
- [Nginx 文档](https://nginx.org/en/docs/)

---

## 获取帮助

- 提交 Issue: [GitHub Issues](https://github.com/your-repo/issues)
- 查看文档: [docs/](../docs/)
- 联系支持: your-email@example.com
