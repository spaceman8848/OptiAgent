# Skill 开发规范

## 概述

Skill 是 OptiAgent 的原子执行单元，运行在机台端（Station PC）。每个 Skill 对应一项具体的测试操作，例如测量 Tx 功率、读取 DDM 信息等。

## 快速开始

### 1. 在对应分类目录下创建新文件

```
station/skills/
├── optical/      # 光学测试
├── electrical/   # 电学测试
├── module/       # 模块读写
└── environment/  # 环境控制
```

### 2. 继承 BaseSkill 并实现 execute()

```python
# station/skills/optical/my_new_skill.py
from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus


class MyNewSkill(BaseSkill):
    # 必填：唯一标识符（英文、下划线）
    name = "my_new_test"

    # 必填：中文描述，供 AI 意图识别使用
    description = "测量XXX参数"
    description_en = "Measure XXX parameter"

    # 参数定义（供文档和 AI 参数提取使用）
    parameters = {
        "module_type": {"type": "str", "default": None, "description": "模块型号，用于规格比对"},
        "timeout": {"type": "int", "default": 10, "description": "超时时间（秒）"},
    }

    def execute(self, module_type: str = None, timeout: int = 10, **kwargs) -> SkillResult:
        # 1. 获取仪表
        instrument = self.resource_manager.get_instrument("OPM")
        if instrument is None:
            return SkillResult(
                skill_name=self.name,
                measurement_name="XXX",
                status=TestStatus.ERROR,
                message="仪表 OPM 未连接",
            )

        # 2. 执行测量
        raw = instrument.query(":MEASURE:XXX?")
        value = float(raw.strip())

        # 3. 查询规格（可选）
        spec_min, spec_max = None, None
        if module_type:
            spec_min, spec_max = self.get_spec(module_type, "my_test_item")

        # 4. 返回标准化结果
        return SkillResult(
            skill_name=self.name,
            measurement_name="XXX",
            value=value,
            unit="dBm",
            spec_min=spec_min,
            spec_max=spec_max,
            # passed 和 status 会由 SkillResult 自动计算
        )
```

### 3. 在 `__init__.py` 中注册

```python
# station/skills/optical/__init__.py
from .my_new_skill import MyNewSkill

__all__ = [..., "MyNewSkill"]
```

## BaseSkill 提供的功能

| 功能 | 说明 |
|------|------|
| 自动日志 | run() 自动记录开始/结束/耗时 |
| 异常捕获 | execute() 内的异常自动转为 ERROR 结果 |
| 规格比对 | SkillResult 自动计算 passed/status |
| 数据入库 | 有 session_id 时自动保存到 DB |
| get_spec() | 从 shared/specs/ 加载规格数据 |

## 规则

1. **只在 execute() 中写测试逻辑**，不要在 `__init__` 里访问硬件
2. **始终返回 SkillResult**，不要 raise 或 return None
3. **支持模拟模式**：`resource_manager` 为 None 或仪表不存在时返回模拟数据
4. **单一职责**：一个 Skill 只做一件事
5. **参数有默认值**：确保无参数调用时也能正常工作（使用模拟值）

## 模拟模式示例

```python
def execute(self, **kwargs) -> SkillResult:
    instrument = self.resource_manager.get_instrument("OPM") if self.resource_manager else None

    if instrument is None:
        # 模拟模式：返回仿真数据
        import random
        value = round(-3.0 + random.gauss(0, 0.2), 3)
    else:
        raw = instrument.query(":FETCH:POWER?")
        value = float(raw.strip())

    return SkillResult(skill_name=self.name, measurement_name="Tx Power",
                       value=value, unit="dBm")
```

## 测试你的 Skill

```bash
cd OptiAgent
python -c "
from station.skills.optical.my_new_skill import MyNewSkill
skill = MyNewSkill()  # no resource_manager = simulation mode
result = skill.run(session_id='test-001')
print(result)
"
```
