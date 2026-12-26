# 60W 低压反激 DC-DC 变换器（18–32V → 12V/5A）

> **状态声明**：本项目目前为**纸面计算、原理图连接表/BOM 与 LTspice 仿真阶段**，**尚未打样、尚未焊接、尚未上电实测**。仓库中所有效率、应力、环路裕度与波形数值均为理论计算或仿真结果，**不是硬件实测数据**。
>
> **安全与绝缘声明**：输入为安全低压直流（18–32V DC），变压器设计仅满足**功能性绝缘**，**严禁直接用于市电或高压母线**，不得宣称满足市电安规要求。

## 规格概要

- 输入电压：18–32V DC
- 输出电压/电流：12V / 5A（60W）
- 控制方案：UCC28C43（或 UC3843）峰值电流模式 + TL431 + PC817 光耦反馈
- 开关频率：100 kHz
- 变压器：PQ26/25（PC40 级），Np : Ns : Naux = 8 : 5 : 5，Lm = 14 µH ±10%
- 关键参数：Rcs = 75 mΩ（4×0.3 Ω 并联），RCD 吸收 620 Ω / 220 nF，输出 3×470 µF，软启动下拉电阻 R30 = 62 kΩ（避免短路磁芯饱和，禁用 330 kΩ）

## 参考与借鉴说明

- 仓内的学习分析笔记（`cargo-truck-*.md`、`仓库核对_2026-10-25.md`）参考了开源项目：[maximyudayev/cargo-truck-12v-60w-flyback-converter](https://github.com/maximyudayev/cargo-truck-12v-60w-flyback-converter)（KU Leuven 电力电子课程项目，**GNU GPL-3.0** 许可证）。本仓库**不包含**该上游项目的源码、原理图、PCB 或报告文件。
- 本仓库自有设计脚本、网表与文档采用 **MIT** 许可证（见 [LICENSE](LICENSE)）。
- 为尊重原厂版权，本仓库已**排除**以下 ADI / 厂商官方参考资料（需要时请前往官方站点自行下载查阅）：
  - `DC2793A-3-SCH.pdf`
  - `DC2793A.pdf`
  - `DC2793A.zip`
  - `how-to-design-a-noopto-flyback-converter-with-secondaryside-synchronous-rectification.pdf`
  - `LT8316-PQ2620-Datasheet-ver6.pdf`

## 文件导航

| 文件 | 说明 |
|---|---|
| `flyback_60w_calc.py` | 10 步参数核算与自动校验脚本（21/21 自检） |
| `Flyback_60W_Switching_Tran.cir` | 开关级瞬态 LTspice 仿真网表 |
| `TL431_PC817_TypeII_AC.cir` | TL431 + PC817 Type II 环路 AC 仿真网表 |
| `60W低压反激_10步计算与变压器绕制表.md` | 详细计算推导与变压器绕制规范 |
| `60W反激_原理图连接表与BOM.md` | 原理图连接关系与 BOM 清单 |
| `60W反激_保护与输入滤波设计.md` | 保护、软启动、短路仿真与输入滤波设计 |
| `60W反激_AD_PCB审图清单.md` | PCB 布局与审图核对表 |
| `TL431_光耦环路推导与LTspice使用说明.md` | 光耦补偿环路推导与 LTspice 说明 |
| `cargo-truck-学习路径.md` / `cargo-truck-项目整体分析.md` / `仓库核对_2026-10-25.md` | 开源项目对比分析与学习笔记 |
| `A板_辅助反激_自建任务书_2026-10-25.md` / `反激_桌面站适配与学习资料_2026-10-25.md` | 方案演化与扩展学习资料 |

## 本地复现与验证

```powershell
# 运行 10 步核算脚本（期望 21/21 通过）
python flyback_60w_calc.py

# LTspice 批处理仿真（建议先将 .cir 复制到临时目录再运行，避免残留 .raw）
D:\LTspice\LTspice.exe -b Flyback_60W_Switching_Tran.cir
D:\LTspice\LTspice.exe -b TL431_PC817_TypeII_AC.cir
```
