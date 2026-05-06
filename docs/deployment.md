# 部署指南

## 架构拓扑

```
[服务器]  192.168.1.100
  ├── FastAPI  :8000   ← Chatbox 访问
  ├── Ollama   :11434  ← AI 推理
  └── PostgreSQL :5432 ← 数据持久化

[机台 A]  192.168.1.101
  └── Station Agent :8001 ← 接受服务器指令，控制仪表

[机台 B]  192.168.1.102
  └── Station Agent :8001
```

## 一、Docker Compose 部署（推荐）

### 前置要求

- Docker 24+, Docker Compose v2
- NVIDIA GPU（可选，用于 Ollama 加速）
- 8GB+ RAM（运行 Qwen2.5:14b 需要约 14GB VRAM 或 RAM）

### 步骤

```bash
# 1. 克隆项目
git clone <repo_url> OptiAgent
cd OptiAgent

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，设置 SECRET_KEY 等

# 3. 启动服务（服务器端）
docker compose up -d postgres ollama server

# 4. 下载 AI 模型（首次）
docker exec optia-ollama ollama pull qwen2.5:14b

# 5. 启动机台 Agent（在机台 PC 上）
docker compose up -d station_a

# 6. 访问 UI
# http://192.168.1.100:8000/app
```

## 二、手动部署

### 服务器端

```bash
# Python 3.11+
pip install -r requirements.server.txt

# 数据库初始化（可选）
# psql -U optia -d optia_agent -f server/db/migrations/init_db.sql

# 设置环境变量
export OLLAMA_URL=http://localhost:11434
export OLLAMA_MODEL=qwen2.5:14b

# 启动
uvicorn server.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 机台端

```bash
pip install -r requirements.station.txt

export SERVER_URL=http://192.168.1.100:8000
export STATION_ID=STATION-PC-A
export SIMULATION_MODE=true  # 无硬件时使用模拟模式

uvicorn station.station_agent:app --host 0.0.0.0 --port 8001
```

### 前端（开发模式）

```bash
cd ui
npm install
npm run dev  # http://localhost:3000
```

### 前端（生产构建）

```bash
cd ui
npm run build  # 输出到 ui/dist/
# FastAPI 会自动 serve ui/dist/
```

## 三、Ollama 配置

### 安装 Ollama

```bash
# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows / macOS: 下载官方安装包
```

### 下载推荐模型

```bash
ollama pull qwen2.5:14b    # 推荐（14B，中文理解强）
ollama pull qwen2.5:7b     # 轻量版（显存不足时）
```

### 验证

```bash
curl http://localhost:11434/api/generate -d '{
  "model": "qwen2.5:14b",
  "prompt": "你好",
  "stream": false
}'
```

## 四、网络配置

### 机台注册

机台启动时自动向服务器注册。如网络有防火墙，需开放：
- 服务器：`8000/tcp`（API），`11434/tcp`（Ollama，可选内网只）
- 机台：`8001/tcp`（Station Agent）

### 主机名解析

在服务器 `/etc/hosts` 中添加机台主机名（可选备用方案）：
```
192.168.1.101  STATION-PC-A
192.168.1.102  STATION-PC-B
```

## 五、生产注意事项

1. **SECRET_KEY**：在 `.env` 中设置强随机值 `openssl rand -hex 32`
2. **HTTPS**：建议在前面加 Nginx 反向代理并启用 TLS
3. **PostgreSQL**：生产环境修改默认密码
4. **Ollama**：默认监听 `0.0.0.0:11434`，内网部署需确认访问控制
5. **日志**：配置 `uvicorn --log-level info --access-log`
6. **进程守护**：使用 `systemd` 或 `supervisor` 管理进程

## 六、验证部署

```bash
# 检查服务器健康
curl http://localhost:8000/health

# 检查机台注册
curl http://localhost:8000/api/stations

# 发送测试消息
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test", "message": "你好"}'
```
