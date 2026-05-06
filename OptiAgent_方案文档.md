# OptiAgent — AI驱动的光模块智能测试平台

**项目全称**：OptiAgent 光测智能体  
**项目简称**：OptiAgent  
**定位**：AI驱动的光模块测试平台，支持自然语言交互、分布式机台管理、智能测试编排与专业报告输出  
**口号**：用对话驱动测试，让光模块测试更智能

---

## 目录

1. [项目背景与目标](#1-项目背景与目标)
2. [整体架构](#2-整体架构)
3. [各层详细设计](#3-各层详细设计)
   - 3.1 交互层
   - 3.2 Agent层
   - 3.3 Skills库
   - 3.4 Robot Framework Test Suites
   - 3.5 基础设施层
   - 3.6 数据层
   - 3.7 报告层
4. [分布式架构设计](#4-分布式架构设计)
   - 4.1 服务器与机台分工
   - 4.2 机台注册与服务发现
   - 4.3 能力声明机制
   - 4.4 多用户隔离
5. [关键流程设计](#5-关键流程设计)
   - 5.1 简单测试流程
   - 5.2 复杂测试流程
   - 5.3 模块型号识别流程
   - 5.4 异常恢复与断点续测
   - 5.5 AI动态生成Suite
6. [项目目录结构](#6-项目目录结构)
7. [技术选型](#7-技术选型)
8. [开发路线](#8-开发路线)

---

## 1. 项目背景与目标

### 背景

光模块测试涉及大量仪表控制（光功率计、DCA、误码仪、温箱等）和模块读写（I2C/MDIO寄存器、MSA信息）操作，传统测试方式存在以下问题：

- 测试脚本分散，缺乏统一框架
- 硬件工程师无法独立操作，依赖测试开发人员
- 测试报告格式不统一，无法满足客户/管理层多样需求
- 无历史数据积累，无法做趋势分析
- 测试机台资源管理混乱，多人协作困难

### 目标

构建一套以AI为核心驱动的光模块测试平台，实现：

- **自然语言交互**：硬件工程师用中文描述需求，AI理解并执行
- **智能测试编排**：支持简单单步测试和复杂多条件测试套件
- **分布式机台管理**：服务器统一管理多台测试机台
- **标准化输出**：面向工程师、客户、管理层三类受众的差异化报告
- **历史数据分析**：积累测试数据，支持良率趋势和参数分布分析
- **协作开发**：不同工程师按规范扩展Skills，框架统一管理

---

## 2. 整体架构

```
┌─────────────────────────────────────────────────────┐
│                    服务器                             │
│                                                     │
│  ┌─────────────────────────────────────────────┐    │
│  │              Chatbox UI (React)              │    │
│  │         多用户 / 会话隔离 / 实时进度           │    │
│  └─────────────────────────────────────────────┘    │
│                      │                              │
│  ┌───────────────────▼─────────────────────────┐    │
│  │              FastAPI 后端                    │    │
│  │        REST接口 + WebSocket实时通信           │    │
│  └──────┬──────────────────────┬───────────────┘    │
│         │                      │                    │
│  ┌──────▼──────┐    ┌──────────▼──────────────┐     │
│  │  AI Agent   │    │    Station Manager       │     │
│  │  （每用户）  │    │  注册表/能力查询/锁管理   │     │
│  └─────────────┘    └─────────────────────────┘     │
│                                                     │
│  ┌─────────────────────────────────────────────┐    │
│  │    Ollama + Qwen2.5:14b（共享/无状态）        │    │
│  └─────────────────────────────────────────────┘    │
│                                                     │
│  ┌─────────────────────────────────────────────┐    │
│  │              PostgreSQL                      │    │
│  │  测试结果/历史数据/规格库/术语词典/断点记录    │    │
│  └─────────────────────────────────────────────┘    │
└───────────────────────┬─────────────────────────────┘
                        │ 局域网（主机名解析）
           REST API + WebSocket
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ STATION-PC-A │ │ STATION-PC-B │ │ STATION-PC-C │
│              │ │              │ │              │
│ Station Agent│ │ Station Agent│ │ Station Agent│
│ Skills库     │ │ Skills库     │ │ Skills库     │
│ RF Suites    │ │ RF Suites    │ │ RF Suites    │
│ 硬件驱动层   │ │ 硬件驱动层   │ │ 硬件驱动层   │
│              │ │              │ │              │
│ DCA OPM BERT │ │ OPM BERT     │ │ DCA OPM      │
│ TEMP I2C     │ │ TEMP I2C     │ │ TEMP I2C     │
└──────────────┘ └──────────────┘ └──────────────┘
```

---

## 3. 各层详细设计

### 3.1 交互层

**Chatbox UI**

- 基于React开发的轻量Chatbox，部署在服务器
- 支持测试进度实时流式输出（WebSocket）
- 支持中间确认交互（断点询问、参数确认等）
- 测试结果内嵌展示（ECharts图表、Pass/Fail状态）
- 支持多用户同时登录，会话相互隔离

**Ollama LLM**

- 本地部署，数据不出内网，符合企业安全要求
- 推荐模型：Qwen2.5:14b（中文理解强、指令跟随好）
- 只承担意图理解和参数提取，不承担测试逻辑
- 多用户共享，无状态服务

---

### 3.2 Agent层

Agent层是系统的核心调度层，每个用户会话对应一个独立的Agent实例。

**意图理解引擎**

三道处理机制确保准确性：

```
用户输入
   │
   ▼
第一道：专业术语预处理（术语词典）
   TDECQ → 发射机色散眼图闭合度Q值
   OMA   → 光调制幅度
   VECP  → 垂直眼图闭合度惩罚
   │
   ▼
第二道：Ollama意图解析（携带Few-shot示例）
   输出：{ skill/suite, params, confidence }
   │
   ▼
第三道：置信度判断
   confidence > 0.8  → 直接执行
   confidence 0.5~0.8 → 向用户确认参数
   confidence < 0.5  → 告知用户并请求澄清
```

**路由决策**

```
意图解析结果
      │
      ├── 单一测试动作     → 直接调用 Python Skill
      ├── 多步骤/多条件   → RF Test Suite 编排
      ├── 数据查询/可视化  → Report/Viz Skill
      └── 模块型号未知    → 先执行 ModuleInfoSkill
                            读取MSA → 型号仍未知 → Chatbox追问
```

**会话管理**

- 每个用户独立会话上下文和对话历史
- 会话级别绑定机台（用户声明"我用STATION-PC-A"后，后续操作自动路由）
- 断点续测状态跟踪

---

### 3.3 Skills库

Skills是系统的原子执行单元，运行在机台端。所有Skill继承统一BaseSkill基类。

**BaseSkill基类提供**

- 自动日志记录
- 统一异常处理
- 结果格式标准化
- 规格自动比对（Pass/Fail判断）
- 测试数据自动入库

**开发者只需提供**

- `name`：Skill名称（唯一标识）
- `description`：给AI看的功能描述（中英文）
- `parameters`：参数定义、类型和默认值
- `execute()`：测试逻辑实现

**Skills分类**

| 分类 | Skill | 功能 |
|------|-------|------|
| 光学测试 | tx_power_test | 发射光功率测量 |
| | rx_power_test | 接收光功率测量 |
| | sensitivity_test | 接收灵敏度测试 |
| | overload_test | 过载光功率测试 |
| | extinction_ratio_test | 消光比测试 |
| | tdecq_test | TDECQ测试 |
| | oma_test | OMA测量 |
| | eye_diagram_test | 眼图测试 |
| 电学测试 | voltage_test | 供电电压测试 |
| | current_test | 工作电流测试 |
| | power_consumption_test | 功耗测试 |
| 模块读写 | module_info_read | 读取MSA基本信息 |
| | ddm_read | 读取实时DDM数据 |
| | register_read | 寄存器读取 |
| | register_write | 寄存器写入 |
| | threshold_config | 告警门限配置 |
| 环境控制 | set_temperature | 设置温箱温度 |
| | wait_temperature_stable | 等待温度稳定 |
| | get_temperature | 读取当前温度 |
| 报告可视化 | generate_report | 生成指定格式报告 |
| | visualize | 自然语言驱动图表生成 |
| | query_history | 查询历史测试数据 |

---

### 3.4 Robot Framework Test Suites

RF在框架中只承担一个职责：**编排复杂多步骤测试**。

**Suite触发条件**

- 涉及多个温度/电压等测试条件矩阵
- 需要等待（温度稳定/老化时间）
- 测试步骤有明确先后依赖关系
- 需要条件循环（FOR循环测试矩阵）
- 需要中途条件判断（IF/ELSE分支）

**Suite来源**

- **预定义Suite库**（静态）：已验证、稳定、常用测试序列，直接执行
- **AI动态生成Suite**（动态）：用户描述特殊需求，AI根据机台能力实时生成，确认后执行

**预定义Suite库**

| Suite文件 | 功能 |
|-----------|------|
| temp_optical.robot | 高低温光性能测试 |
| temp_electrical.robot | 高低温电性能测试 |
| temp_full.robot | 高低温全项测试 |
| sensitivity_sweep.robot | 灵敏度扫描测试 |
| power_sweep.robot | 光功率扫描测试 |
| burn_in.robot | 老化测试 |

**RF输出处理**

```
RF执行完成
    ├── log.html     → 工程师调试用（RF原生，直接使用）
    ├── report.html  → 工程师概览（RF原生，直接使用）
    └── output.xml   → 解析入库 → 用于后续报告和可视化
```

---

### 3.5 基础设施层

**资源管理器**

统一管理所有硬件资源的连接生命周期：

```
ResourceManager
    ├── 仪表池
    │     ├── 光功率计   VISA地址 → 连接实例
    │     ├── DCA        VISA地址 → 连接实例
    │     ├── 误码仪     VISA地址 → 连接实例
    │     └── 温箱       TCP地址  → 连接实例
    └── 模块接口池
          ├── I2C接口   → 连接实例
          └── MDIO接口  → 连接实例
```

职责：
- 测试开始时统一初始化所需资源
- 测试结束时统一释放
- 独占锁（当前阶段单用户，预留多用户扩展接口）
- 连接健康检查（定时心跳）
- 断线自动重连（可配置重试次数）

**硬件驱动抽象层**

```
AbstractInstrumentDriver（抽象基类）
    ├── VISADriver     GPIB/USB/LAN仪表
    ├── TCPDriver      TCP/IP通信仪表
    └── SerialDriver   串口通信仪表

AbstractModuleDriver（抽象基类）
    ├── I2CDriver      I2C读写
    └── MDIODriver     MDIO读写
```

设计原则：上层Skills只调用抽象接口，新增仪表只需实现对应Driver，不影响任何已有Skills。

**异常处理与恢复机制**

| 级别 | 异常类型 | 处理方式 |
|------|---------|---------|
| Level 1 | 仪表通信超时、读数异常、临时连接中断 | 自动重试/重连 |
| Level 2 | 测试结果超规格、温箱未达目标、模块无响应 | Chatbox询问用户决策 |
| Level 3 | 仪表硬件故障、数据库写入失败、关键资源不可用 | 记录现场+安全退出 |

---

### 3.6 数据层

**PostgreSQL数据库核心表**

| 表名 | 主要字段 | 说明 |
|------|---------|------|
| test_sessions | session_id, module_id, module_type, start_time, end_time, status, operator | 测试会话 |
| test_results | result_id, session_id, skill_name, measurement_name, value, unit, spec_min, spec_max, passed | 测试结果 |
| checkpoints | session_id, suite_name, last_step, completed_conditions, saved_state | 断点记录 |
| module_specs | module_type, test_item, spec_min, spec_max, unit, standard_ref | 规格数据库 |
| terminology | term, aliases, full_name, description, related_skills | 术语词典 |
| station_registry | station_id, hostname, ip, capabilities, status, last_heartbeat | 机台注册表 |

**规格数据库**

内置主流光模块MSA规格：SFP/SFP+/SFP28、QSFP28/QSFP-DD、OSFP、CFP/CFP2/CFP4。规格可通过管理界面维护更新，测试时自动匹配模块型号加载对应规格。

---

### 3.7 报告层

**三类报告定位**

| 报告类型 | 来源 | 受众 | 格式 | 内容 |
|---------|------|------|------|------|
| 工程师报告 | RF原生输出 | 测试/硬件工程师 | HTML | 完整执行步骤、每次测量值、错误日志 |
| 客户报告 | 自研（Jinja2） | 客户 | PDF | MSA规范格式、测量值/规格/Pass/Fail、公司Logo |
| 管理层报告 | 自研（ECharts） | 管理层 | Web Dashboard | 良率趋势、批次对比、失效分析 |

---

## 4. 分布式架构设计

### 4.1 服务器与机台分工

**服务器端负责**：Ollama推理、AI Agent、会话管理、Station Manager、PostgreSQL数据库、报告生成、Chatbox UI

**机台端负责**：Station Agent（注册/通信）、Skills执行、RF Suite执行、硬件驱动、仪表控制、模块读写

### 4.2 机台注册与服务发现

由于机台IP不固定，采用**主机名 + 启动主动注册**的方式解决服务发现问题：

```
Station Agent启动时向服务器注册：
{
  "station_id":  "STATION-PC-A",
  "hostname":    "STATION-PC-A",
  "ip":          "192.168.1.xxx",   ← 当前实际IP
  "capabilities": [...],
  "timestamp":   "2025-01-01T08:00:00"
}
```

- IP变化时重启Station Agent自动更新注册信息
- 服务器同时保存hostname，作为备用解析方式
- 定时心跳维护在线状态

**机台选择流程**

```
用户明确指定机台 → 直接路由
         │
用户未指定 → Agent根据测试能力自动筛选空闲机台
         │
多个可用机台 → Chatbox列出选项，用户选择
         │
目标机台忙碌 → 提示等待时间 + 推荐替代机台
```

### 4.3 能力声明机制

每台机台本地维护`station_config.yaml`，声明已连接仪表和支持的测试能力：

```yaml
station_id: STATION-PC-A
location: Lab1-工位3

instruments:
  - type: DCA
    model: Keysight_86100D
    address: GPIB0::7::INSTR
    capabilities: [tdecq_test, eye_diagram_test, oma_test]

  - type: OPM
    model: Keysight_8163B
    address: GPIB0::20::INSTR
    capabilities: [tx_power_test, rx_power_test]

  - type: TEMP_CHAMBER
    model: ESPEC_SH241
    address: TCP::192.168.1.200
    capabilities: [set_temperature, wait_temperature_stable]

module_interfaces:
  - type: I2C
    capabilities: [module_info_read, ddm_read, register_read, register_write]
```

**缺少仪表时的处理**

```
用户："测TDECQ" → 当前机台无DCA
Chatbox提示：
  "当前机台没有DCA，无法测TDECQ
   可以：
   ① 换用STATION-PC-A（有DCA，当前空闲）
   ② 只测其他光参数（Tx功率/消光比等）"
```

### 4.4 多用户隔离

三个层面的隔离保证多用户并发安全：

**会话隔离**：每个用户独立会话上下文、对话历史、测试结果缓存

**Station锁定**：一个Station同时只能被一个用户占用，抢占时提示等待或换台

**数据隔离**：数据库按session_id隔离，用户只能查看自己的测试结果，管理员可查看全部

---

## 5. 关键流程设计

### 5.1 简单测试流程

```
用户 → Chatbox输入自然语言
  → Agent意图解析（术语预处理 + Ollama + 置信度判断）
  → Station Manager选台并锁定
  → REST下发指令到Station Agent
  → Station执行对应Skill
  → WebSocket实时上报进度到Chatbox
  → 测试结果入库
  → 生成报告
  → Chatbox展示结果
```

### 5.2 复杂测试流程

```
用户 → Chatbox输入复杂测试需求
  → Agent判断需要Suite编排
  → 查找预定义Suite库
    ├── 匹配成功 → 直接使用预定义Suite
    └── 无匹配   → AI动态生成Suite → 展示给用户确认
  → Station Manager选台/锁定/能力校验
  → REST下发Suite文件到Station Agent
  → Station执行RF Suite
    └── 中途需决策 → WebSocket推送询问到Chatbox
                  ← 用户回答后继续执行
  → output.xml上传服务器解析入库
  → 生成三类报告
  → Chatbox展示汇总结果
```

### 5.3 模块型号识别流程

```
测试开始
  → 自动读取MSA A0h/A2h区域
  ├── 识别成功 → 加载对应规格 → 开始测试
  └── 识别失败或不完整
        → Chatbox追问："未能识别模块型号，请问是哪款模块？"
        ├── 用户回答 → 匹配规格库 → 开始测试
        └── 规格库无此型号
              → "暂无此型号规格，是否手动输入规格？"
              或 "仅记录测量值，不做Pass/Fail判断"
```

### 5.4 异常恢复与断点续测

```
测试中断（断电/仪表掉线/网络中断）
  → 写入断点记录到数据库
     { session_id, suite_name, last_completed_step,
       completed_conditions, timestamp }
  → Chatbox通知用户测试已中断

用户重新连接后
  → Agent检测到数据库中有未完成任务
  → Chatbox询问：
    "发现STATION-PC-A上有未完成的测试
     （高低温光性能测试，已完成高温85°C部分）
     是否从断点继续？"
  ├── 用户确认继续 → 从最近检查点恢复执行
  └── 用户选择放弃 → 标记会话为已终止，保留已有数据
```

### 5.5 AI动态生成Suite

**触发条件**：用户描述的测试需求在预定义Suite库中无匹配

**生成流程**

```
用户："分别在25°C、45°C、85°C下测Tx功率、消光比和TDECQ，
      每个温度稳定10分钟后测试"

Step1: 解析需求
  • 温度条件：[25, 45, 85]°C
  • 测试项目：[tx_power, extinction_ratio, tdecq]
  • 等待时间：10分钟

Step2: 查询机台能力
  • set_temperature    ✅
  • tx_power_test      ✅
  • extinction_ratio   ✅
  • tdecq_test         ✅

Step3: Ollama生成.robot文件
  （基于可用Keywords库和规格数据库）

Step4: 展示给用户确认
  "已生成测试套件：
   • 3个温度条件：25/45/85°C
   • 每温度等待稳定10分钟
   • 3个测试项目
   • 预计总时长约2.5小时
   是否执行？"

Step5: 用户确认 → 下发到机台执行
```

---

## 6. 项目目录结构

```
optical-test-framework/
│
├── server/                          # 服务器端
│   ├── api/                         # FastAPI主程序
│   │   ├── main.py                  # 入口
│   │   ├── routes/
│   │   │   ├── chat.py              # Chatbox接口
│   │   │   ├── station.py           # 机台管理接口
│   │   │   └── report.py            # 报告接口
│   │   └── websocket/
│   │       └── progress.py          # 实时进度推送
│   │
│   ├── agent/                       # AI Agent
│   │   ├── agent.py                 # 主入口
│   │   ├── intent_engine.py         # 意图理解
│   │   ├── suite_generator.py       # 动态Suite生成
│   │   ├── router.py                # 路由决策
│   │   └── session_manager.py       # 会话管理
│   │
│   ├── station_manager/             # 机台管理
│   │   ├── registry.py              # 注册表
│   │   ├── capability_checker.py    # 能力校验
│   │   └── lock_manager.py          # 占用锁/排队
│   │
│   ├── report/                      # 报告生成
│   │   ├── generator.py             # 报告生成器
│   │   ├── viz_engine.py            # 可视化引擎
│   │   └── templates/               # Jinja2模板
│   │       ├── engineer.html
│   │       ├── customer_msa.html
│   │       └── management.html
│   │
│   └── db/                          # 数据层
│       ├── models.py                # 数据模型
│       ├── migrations/              # 数据库迁移
│       └── queries.py               # 常用查询
│
├── station/                         # 机台端
│   ├── station_agent.py             # 机台Agent主程序
│   ├── station_config.yaml          # 本地能力配置
│   │
│   ├── core/                        # 机台核心
│   │   ├── base_skill.py            # Skill基类
│   │   ├── resource_manager.py      # 资源管理器
│   │   └── checkpoint.py            # 断点续测
│   │
│   ├── skills/                      # Skills库（多人协作开发）
│   │   ├── optical/
│   │   │   ├── tx_power.py
│   │   │   ├── rx_power.py
│   │   │   ├── sensitivity.py
│   │   │   ├── extinction_ratio.py
│   │   │   ├── tdecq.py
│   │   │   └── eye_diagram.py
│   │   ├── electrical/
│   │   │   ├── voltage.py
│   │   │   ├── current.py
│   │   │   └── power_consumption.py
│   │   ├── module/
│   │   │   ├── module_info.py
│   │   │   ├── ddm_read.py
│   │   │   └── register_rw.py
│   │   └── environment/
│   │       ├── temperature.py
│   │       └── wait_stable.py
│   │
│   ├── suites/                      # RF Test Suites
│   │   ├── resources/
│   │   │   └── common_keywords.robot
│   │   ├── temp_optical.robot
│   │   ├── temp_electrical.robot
│   │   ├── temp_full.robot
│   │   ├── sensitivity_sweep.robot
│   │   ├── power_sweep.robot
│   │   ├── burn_in.robot
│   │   └── generated/               # AI动态生成的Suite
│   │
│   └── drivers/                     # 硬件驱动层
│       ├── abstract_driver.py       # 驱动抽象基类
│       ├── visa_driver.py           # VISA/GPIB
│       ├── tcp_driver.py            # TCP通信
│       ├── i2c_driver.py            # I2C读写
│       └── mdio_driver.py           # MDIO读写
│
├── shared/                          # 服务器和机台共用
│   ├── models/                      # 共用数据模型
│   │   ├── skill_result.py
│   │   ├── station_info.py
│   │   └── test_session.py
│   ├── terminology/
│   │   └── optics_terms.json        # 专业术语词典
│   ├── few_shots/
│   │   └── examples.json            # AI意图示例库
│   └── specs/                       # MSA规格数据库
│       ├── sfp28_100g.json
│       ├── qsfp28_100g.json
│       ├── qsfp_dd_400g.json
│       └── osfp_800g.json
│
├── ui/                              # Chatbox前端
│   └── src/
│       ├── components/
│       │   ├── ChatBox.jsx
│       │   ├── StationSelector.jsx
│       │   ├── ProgressPanel.jsx
│       │   └── ReportViewer.jsx
│       └── App.jsx
│
└── docs/                            # 开发文档
    ├── skill_development.md         # Skill开发规范
    ├── suite_development.md         # Suite开发规范
    ├── driver_development.md        # 驱动开发规范
    └── deployment.md                # 部署指南
```

---

## 7. 技术选型

| 模块 | 选型 | 理由 |
|------|------|------|
| LLM | Ollama + Qwen2.5:14b | 本地部署/数据安全/中文理解强/指令跟随好 |
| 后端 | FastAPI | 轻量/异步/同时支持REST和WebSocket |
| 前端 | React | Chatbox + 实时进度展示 |
| 测试编排 | Robot Framework | 天然支持复杂Suite/循环/条件判断/标准报告 |
| 单步执行 | Python Skills | 灵活/易开发/易测试/多人协作友好 |
| 硬件通信 | PyVISA + 自研驱动 | 覆盖主流仪表协议（GPIB/USB/LAN） |
| 服务发现 | 主机名 + 启动注册 | 适配局域网IP不固定的场景 |
| 数据库 | PostgreSQL | 历史数据/趋势分析/多用户并发安全 |
| 报告引擎 | Jinja2 + WeasyPrint | PDF生成/高度定制/支持MSA格式 |
| 可视化 | ECharts | 图表丰富/支持自然语言驱动动态生成 |
| 通信协议 | REST + WebSocket | REST下发指令/WebSocket实时推送进度 |

---

## 8. 开发路线

### Phase 1 — 核心闭环（约4周）

- 搭建Chatbox + Ollama基础交互
- 实现BaseSkill + ResourceManager
- 开发3-5个核心Skills（Tx功率/DDM读取/模块信息）
- 打通RF Suite执行 + output.xml入库
- 实现Station注册和基础通信
- 验证完整端到端流程

### Phase 2 — Skills扩展（约4周）

- 补全Optical/Electrical Skills
- 完善意图理解（术语词典 + Few-shot示例积累）
- 实现断点续测机制
- 客户报告（MSA PDF格式）
- 完善能力校验和机台选择逻辑

### Phase 3 — 数据与可视化（约3周）

- 管理层Dashboard
- 自然语言驱动可视化（ECharts）
- 历史趋势分析
- AI动态Suite生成

### Phase 4 — 完善与优化（持续迭代）

- 补充Suite库（覆盖更多测试场景）
- 优化意图识别准确率
- 并发测试支持（多模块同时测试）
- 用户反馈迭代优化

---

*文档版本：v1.0*  
*项目名称：OptiAgent 光测智能体*  
*最后更新：2025年*
