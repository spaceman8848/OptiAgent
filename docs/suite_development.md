# Robot Framework Suite 开发规范

## 概述

Suite 用于编排**复杂多步骤测试**，当测试涉及以下情况时使用 Suite 而非单个 Skill：

- 多个温度/电压条件矩阵
- 需要等待（温度稳定、老化时间）
- 步骤有先后依赖关系
- 需要循环或条件判断

## Suite 文件位置

```
station/suites/
├── resources/
│   └── common_keywords.robot   # 共享 Keywords
├── temp_optical.robot           # 预定义 Suite
├── temp_full.robot
└── generated/                   # AI 动态生成的 Suite（临时）
```

## 基本结构

```robot
*** Settings ***
Documentation    简要描述测试套件的功能
Resource         resources/common_keywords.robot
Library          station.rf_skill_library.SkillLibrary

Suite Setup      Initialize Test Environment
Suite Teardown   Cleanup Test Environment

*** Variables ***
${MODULE_TYPE}      SFP28-100G-SR
${SESSION_ID}       default
@{TEMPERATURES}     -5    25    85
${STABLE_WAIT}      900    # 秒

*** Test Cases ***
温度光性能测试
    [Documentation]    在多个温度条件下测试光参数
    FOR    ${temp}    IN    @{TEMPERATURES}
        设置温度并等待稳定    ${temp}    ${STABLE_WAIT}
        测量Tx功率    ${MODULE_TYPE}    ${SESSION_ID}
        测量Rx功率    ${MODULE_TYPE}    ${SESSION_ID}
        测量消光比    ${MODULE_TYPE}    ${SESSION_ID}
    END

*** Keywords ***
设置温度并等待稳定
    [Arguments]    ${target_temp}    ${wait_seconds}
    Log    Setting temperature to ${target_temp}°C
    ${result}=    Run Skill    set_temperature    target=${target_temp}
    Should Be Equal As Strings    ${result.status}    PASS
    Sleep    ${wait_seconds}s

测量Tx功率
    [Arguments]    ${module_type}    ${session_id}
    ${result}=    Run Skill    tx_power_test    module_type=${module_type}    session_id=${session_id}
    Log    Tx Power: ${result.value} ${result.unit} — ${result.status}
    [Return]    ${result}
```

## 使用 SkillLibrary

`station.rf_skill_library.SkillLibrary` 提供以下 Keywords：

| Keyword | 参数 | 说明 |
|---------|------|------|
| `Run Skill` | `skill_name`, `**kwargs` | 执行一个 Skill，返回 SkillResult |
| `Should Pass` | `result` | 断言结果为 PASS |
| `Get Measurement Value` | `result` | 获取测量值（float） |

## 参数传递

Suite 通过 Robot Framework 变量接收外部参数：

```bash
# 命令行传参
robot --variable MODULE_TYPE:QSFP28-100G --variable SESSION_ID:abc123 temp_optical.robot
```

在 OptiAgent 中，Station Agent 自动传入 `SESSION_ID` 变量。

## 结果处理

Suite 执行完成后生成：
- `output.xml` — 解析入库
- `log.html` — 工程师调试
- `report.html` — 概览

Station Agent 自动上传 `output.xml` 到服务器解析。

## 编写规范

1. **每个 Test Case 描述一个完整的测试条件**（如一个温度下的所有测试项）
2. **Keyword 要有 `[Documentation]` 和 `[Arguments]` 标注**
3. **关键步骤要有 `Log` 输出**，便于调试
4. **错误处理**：用 `Run Keyword And Continue On Failure` 避免一个失败中断整个 Suite
5. **变量命名**：使用 `${UPPER_CASE}` 表示全局变量，`${lower_case}` 表示局部变量
