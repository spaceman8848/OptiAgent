# 硬件驱动开发规范

## 概述

硬件驱动层负责与实际测试仪表和模块接口通信，对上层 Skills 屏蔽底层通信细节。

## 架构

```
AbstractInstrumentDriver     # 仪表驱动抽象基类
    ├── VISADriver            # GPIB/USB/LAN 仪表（使用 PyVISA）
    ├── TCPDriver             # TCP/IP 通信仪表（温箱等）
    └── SerialDriver          # 串口通信仪表

AbstractModuleDriver          # 模块接口抽象基类
    ├── I2CDriver             # I2C 读写（SFP/QSFP 等）
    └── MDIODriver            # MDIO 读写（PHY 芯片等）
```

## 新增仪表驱动

### 示例：添加 Agilent 8153A 光功率计

```python
# station/drivers/agilent_8153a.py
from station.drivers.visa_driver import VISADriver
from typing import Optional


class Agilent8153ADriver(VISADriver):
    """Driver for Agilent/Keysight 8153A Lightwave Multimeter."""

    SUPPORTED_MODELS = ["8153A", "8153B"]

    def get_power_dbm(self, slot: int = 1) -> float:
        """Read optical power in dBm from specified slot."""
        resp = self.query(f":SENS{slot}:POW:UNIT DBM; :FETCH{slot}:POW?")
        return float(resp.strip())

    def set_wavelength(self, wavelength_nm: int, slot: int = 1) -> None:
        """Set measurement wavelength."""
        self.send_command(f":SENS{slot}:POW:WAV {wavelength_nm}NM")

    def zero_calibration(self, slot: int = 1) -> None:
        """Perform zero calibration."""
        self.send_command(f":SENS{slot}:CORR:COLL:ZERO")
        # Wait for calibration to complete
        import time; time.sleep(2.0)
```

### 在 station_config.yaml 中声明

```yaml
instruments:
  - type: OPM
    model: Agilent_8153A
    address: GPIB0::18::INSTR
    driver_class: station.drivers.agilent_8153a.Agilent8153ADriver
    capabilities: [tx_power_test, rx_power_test]
```

### 在 ResourceManager 中注册

ResourceManager 会根据 `driver_class` 字段自动实例化对应 Driver。如未指定，根据 `type` 自动选择默认驱动。

## 模拟模式

所有 Driver 在初始化时检查是否有真实硬件：

```python
class MyDriver(VISADriver):
    def connect(self) -> bool:
        if self._simulation_mode:
            self._connected = True
            return True
        try:
            import pyvisa
            rm = pyvisa.ResourceManager()
            self._inst = rm.open_resource(self.address)
            self._connected = True
            return True
        except Exception as e:
            logger.warning(f"Cannot connect to {self.address}: {e}")
            self._simulation_mode = True
            self._connected = True  # Pretend connected in simulation
            return True
```

## 规则

1. **构造函数只存储参数，不建立连接**
2. **connect() 应是幂等的**（多次调用无副作用）
3. **所有通信方法都要有超时参数**
4. **模拟模式下返回真实范围内的随机数**，便于端到端测试
5. **Driver 不应了解业务逻辑**，只提供底层通信方法
6. **VISA 地址格式**：`GPIB0::7::INSTR`, `USB0::0xXXXX::INSTR`, `TCPIP::192.168.1.x::INSTR`

## 连接字符串格式

| 接口 | 格式示例 |
|------|---------|
| GPIB | `GPIB0::7::INSTR` |
| USB  | `USB0::0x0957::0x1754::MY12345678::INSTR` |
| LAN (VXI-11) | `TCPIP0::192.168.1.100::inst0::INSTR` |
| LAN (Socket)  | `TCPIP0::192.168.1.100::5025::SOCKET` |
| TCP (custom)  | `TCP::192.168.1.200::5025` |
| Serial | `COM3::9600` |
