# OptiAgent — 光测智能体

> **用对话驱动测试，让光模块测试更智能**

OptiAgent 是一套以 AI 为核心的光模块智能测试平台，硬件工程师只需用中文描述需求，系统自动完成仪表控制、测试编排和报告生成。

---

## 整体架构

```
┌─────────────────────────────────────────────────────┐
│                    服务器                             │
│                                                     │
│  ┌─────────────────────────────────────────────┐    │
│  │         Chatbox UI (React + Vite)            │    │
│  └─────────────────────────────────────────────┘    │
│                      │                              │
│  ┌───────────────────▼─────────────────────────┐    │
│  │         FastAPI  :8000                       │    │
│  │     REST 接口 + WebSocket 实时通信           │    │
│  └──────┬──────────────────────┬───────────────┘    │
│         │                      │                    │
│  ┌──────▼──────┐    ┌──────────▼──────────────┐     │
│  │  AI Agent   │    │    Station Manager       │     │
│  │  意图/路由  │    │  注册表/能力/锁管理      │     │
│  └─────────────┘    └─────────────────────────┘     │
│                                                     │
│  ┌─────────────────────────────────────────────┐    │
│  │    Ollama + Qwen2.5:14b（本地 AI 推理）       │    │
│  └─────────────────────────────────────────────┘    │
│                                                     │
│  ┌─────────────────────────────────────────────┐    │
│  │              PostgreSQL                      │    │
│  └─────────────────────────────────────────────┘    │
└───────────────────────┬─────────────────────────────┘
                        │ 局域网
           REST API + WebSocket
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ STATION-PC-A │ │ STATION-PC-B │ │ STATION-PC-C │
│ Station Agent│ │ Station Agent│ │ Station Agent│
│ Skills 库    │ │ Skills 库    │ │ Skills 库    │
│ RF Suites    │ │ RF Suites    │ │ RF Suites    │
│ 硬件驱动层   │ │ 硬件驱动层   │ │ 硬件驱动层   │
└──────────────┘ └──────────────┘ └──────────────┘
```

---

## 快速开始

### 方式一：Docker Compose（推荐）

```bash
git clone <repo> OptiAgent && cd OptiAgent
cp .env.example .env
docker compose up -d

# 首次需要下载 AI 模型（约 8-9GB）
docker exec optia-ollama ollama pull qwen2.5:14b

# 访问 UI
open http://localhost:8000/app
```

### 方式二：手动启动（开发模式）

**前置要求**：Python 3.11+、Node.js 18+、Ollama

```bash
# 安装 Python 依赖
pip install -r requirements.server.txt

# 启动服务器
uvicorn server.api.main:app --reload --port 8000

# 新终端：启动机台 Agent（模拟模式）
SIMULATION_MODE=true uvicorn station.station_agent:app --reload --port 8001

# 新终端：启动前端开发服务器
cd ui && npm install && npm run dev
# → http://localhost:3000
```

---

## 核心功能

| 功能 | 说明 |
|------|------|
| 自然语言交互 | 中文描述需求，AI 理解并执行 |
| 意图置信度路由 | >80% 直接执行，50-80% 确认，<50% 追问 |
| 分布式机台管理 | 多台机台注册、能力声明、占用锁 |
| 模拟模式 | 无真实硬件时全功能演示 |
| 三类报告 | 工程师 HTML / 客户 PDF / 管理层 Dashboard |
| 断点续测 | 中断后从最近检查点恢复 |
| RF Suite 编排 | 复杂多步骤测试（高低温矩阵、老化等） |
| AI 动态生成 Suite | 根据自然语言描述实时生成 .robot 文件 |

---

## 项目结构

```
OptiAgent/
├── server/          # 服务器端（FastAPI + AI Agent）
│   ├── api/         # REST + WebSocket 路由
│   ├── agent/       # 意图引擎、路由、会话管理
│   ├── station_manager/  # 机台注册表、锁管理
│   ├── report/      # 报告生成（HTML/PDF/Dashboard）
│   └── db/          # 数据库模型与迁移
├── station/         # 机台端（Station Agent + Skills）
│   ├── core/        # BaseSkill、ResourceManager、CheckpointManager
│   ├── skills/      # 测试 Skills（光学/电学/模块/环境）
│   ├── suites/      # Robot Framework 测试套件
│   └── drivers/     # 硬件驱动（VISA/TCP/I2C/MDIO）
├── shared/          # 服务器和机台共用代码
│   ├── models/      # Pydantic 数据模型
│   ├── terminology/ # 光学专业术语词典
│   ├── few_shots/   # AI 意图示例库
│   └── specs/       # MSA 规格数据库（SFP28/QSFP28/QSFP-DD/OSFP）
├── ui/              # React 前端（Chatbox）
├── tests/           # pytest 单元测试
└── docs/            # 开发文档
```

---

## Skills 列表

| 分类 | Skill 名称 | 功能 |
|------|-----------|------|
| 光学 | `tx_power_test` | 发射光功率 (Tx Power) |
| 光学 | `rx_power_test` | 接收光功率 (Rx Power) |
| 光学 | `extinction_ratio_test` | 消光比 (ER) |
| 光学 | `tdecq_test` | TDECQ 测试 |
| 光学 | `eye_diagram_test` | 眼图测试 |
| 光学 | `sensitivity_test` | 接收灵敏度 |
| 电学 | `voltage_test` | 供电电压 |
| 电学 | `current_test` | 工作电流 |
| 电学 | `power_consumption_test` | 功耗 |
| 模块 | `module_info_read` | 读取 MSA 基本信息 |
| 模块 | `ddm_read` | 读取实时 DDM 数据 |
| 模块 | `register_read/write` | 寄存器读写 |
| 环境 | `set_temperature` | 设置温箱温度 |
| 环境 | `wait_temperature_stable` | 等待温度稳定 |

---

## 技术栈

| 模块 | 选型 |
|------|------|
| LLM | Ollama + Qwen2.5:14b（本地部署，数据不出内网）|
| 后端 | FastAPI + uvicorn（异步，REST + WebSocket）|
| 前端 | React 18 + Vite + ECharts |
| 测试编排 | Robot Framework 6.x |
| 硬件通信 | PyVISA（GPIB/USB/LAN）+ 自研 TCP/I2C 驱动 |
| 数据库 | PostgreSQL（历史数据 / 规格库 / 断点记录）|
| 报告 | Jinja2 + WeasyPrint（PDF）+ ECharts（Dashboard）|
| 容器化 | Docker + Docker Compose |

---

## 开发指南

- [Skill 开发规范](docs/skill_development.md)
- [Suite 开发规范](docs/suite_development.md)
- [驱动开发规范](docs/driver_development.md)
- [部署指南](docs/deployment.md)

---

## 测试

```bash
# 运行全部测试（无需硬件，无需 Ollama）
pytest tests/ -v

# 运行特定测试
pytest tests/test_base_skill.py -v
pytest tests/test_session_manager.py -v
```

---

## 贡献

1. Fork 项目并创建 feature 分支
2. 按照 [Skill 开发规范](docs/skill_development.md) 编写新 Skill
3. 补充对应单元测试（`tests/test_skills.py`）
4. 更新 `shared/terminology/optics_terms.json` 和 `shared/few_shots/examples.json`
5. 提交 Pull Request

---

*OptiAgent v1.0 — AI-driven optical module testing platform*
