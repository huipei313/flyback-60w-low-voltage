# 60W 低压反激：原理图连接表与 BOM

> 用途：照着这份表在 AD 里直接画原理图。功率级、采样和反馈取值来自[10 步计算与变压器绕制表](60W低压反激_10步计算与变压器绕制表.md)和 [TL431 说明](TL431_光耦环路推导与LTspice使用说明.md)；保护和输入滤波取值来自[保护与输入滤波设计](60W反激_保护与输入滤波设计.md)。
> 状态：**没有采购预算，先别下单。** 本文只供画图和核对，料号未经实物验证，也不写价格。
> 画完按[AD 审图清单](60W反激_AD_PCB审图清单.md)逐项检查。

## 0. 画之前先知道的五件事

1. 网络名照抄本文，分 `PRI`（原边）和 `SEC`（副边）两类，AD 里按类设 6 mm 间距规则。
2. **跨隔离带的器件现在有三个**：T1、U2（反馈光耦）、U4（过压光耦），另加 DNP 的 CY1。审图清单已同步。
3. PGND 和 AGND 只在 NT1 一点相连，位置在 Rcs 下端旁边。芯片的 GND 脚接 AGND。
4. 位号后标 DNP 的只画焊盘，首版不装。
5. TL431、三极管、MOS 的脚序按所选型号的手册核对，不同厂家可能是镜像。

## 1. 网络名

| 类 | 网络 |
|---|---|
| PRI 功率 | `VIN_J` 输入端子，`VIN_F` 保险丝后，`VIN_P` 防反接后，`VIN` 滤波后母线，`DRAIN`，`CLP`，`SRC`，`PGND` |
| PRI 控制 | `DRV`，`GATE`，`AUX`，`AUX_R`，`VDD_S`，`VDD`，`VREF`，`COMP`，`SS`，`CS`，`RTCT`，`RAMP_E`，`RAMP_C`，`UV_DIV`，`UV_IN`，`UV_REF`，`RUN`，`Q2_G`，`AGND` |
| SEC | `SEC_A`，`VOUT`，`VSNS`，`LED_A`，`K`，`REF`，`OV_A`，`OV_K`，`SGND` |

## 2. 分模块连接表

写法：`引脚 → 网络`。两脚元件写成 `网络A — 网络B`。

### 2.1 输入：保险丝、防反接、TVS、滤波器

| 位号 | 值 | 连接 |
|---|---|---|
| J1 | 2 位 5.08 端子 | 1 → VIN_J；2 → PGND |
| F1 | 8 A 慢断，带座或可拆 | VIN_J — VIN_F（兼作“可断开的输入电流测量位”） |
| Q2 | −60 V PMOS，TO-252 | **D → VIN_F；S → VIN_P**；G → Q2_G |
| R1 | 100 k | Q2_G — PGND |
| D1 | 12 V 稳压管 | K → VIN_P；A → Q2_G |
| D2 | SMCJ33A | K → VIN_P；A → PGND |
| L1 | 4.7 µH | VIN_P — VIN |
| C1–C4 | 10 µF/100 V ×4 | VIN — PGND（紧贴 T1 脚 3 和 Rcs 下端） |
| C5 | 220 µF/63 V | + → CDMP；− → PGND |
| R2 | 0.33 Ω/1 W | VIN — CDMP（和 C5 串联，是阻尼支路，不能省） |
| C6 | 100 nF/100 V | VIN — PGND |

`CDMP` 是 R2 与 C5 之间的内部节点，归入 PRI 功率类。

### 2.2 功率级

| 位号 | 值 | 连接 |
|---|---|---|
| T1 | PQ26/25，8:5:5，14 µH | 1 → DRAIN；**2 不接**；3 → VIN；5 → AUX；6 → PGND；7、8 → SEC_A；11、12 → SGND；4、9、10 空 |
| Q1 | IPA083N10N5 | 1(G) → GATE；2(D) → DRAIN；3(S) → SRC |
| R3–R6 | 0.3 Ω/1 W ×4 | SRC — PGND（并联 75 mΩ） |
| R7 | 10 Ω | DRV — GATE |
| R8 + D3 | 0 Ω + 1N4148W，**DNP** | GATE → R8 → D3 阳极；D3 阴极 → DRV（加快关断） |
| R9 | 10 k | GATE — SRC |
| D4 | ES2D | A → DRAIN；K → CLP |
| R10–R17 | 4.99 k/1 W ×8 | CLP — VIN（并联约 624 Ω） |
| C7 | 220 nF/100 V X7R | CLP — VIN |
| R18 + C8 | 0 Ω 起 + 220 pF/200 V，**DNP** | DRAIN — R18 — C8 — SRC |
| D5 | STPS30L60CT | 1、3(A) → SEC_A；2(K) 和背板 → VOUT |
| R19 + C9 | 47 Ω + 220 pF/100 V，**DNP** | SEC_A — R19 — C9 — VOUT |
| C10–C12 | 470 µF/16 V 聚合物 ×3 | VOUT — SGND |
| C13、C14 | 10 µF/25 V X7R ×2 | VOUT — SGND |
| R20 | 680 Ω/0.5 W，**DNP** | VOUT — SGND |
| J2 | 2 位 5.08 端子 | 1 → VOUT；2 → SGND |
| CY1 | 2.2 nF，**DNP** | PGND — SGND |

### 2.3 VDD 与控制器

| 位号 | 值 | 连接 |
|---|---|---|
| R21 | 22 k/1206 | VIN — VDD_S |
| D6 | ES1D | A → AUX；K → AUX_R |
| R22 | 10 Ω | AUX_R — VDD_S |
| JP1 | 0 Ω/0805 | VDD_S — VDD（拆掉后可从 J3 单独供电） |
| J3 | 2 针 | 1 → VDD；2 → AGND（外接 12 V，限流 50 mA） |
| C15 | 150 µF/35 V | VDD — AGND |
| C16 | 100 nF/50 V | VDD — AGND（紧贴 U1 脚 7、5） |
| D7 | 16 V 稳压管 | K → VDD；A → AGND |
| U1 | UCC28C43 | 1 → COMP；2(FB) → AGND；3 → CS；4 → RTCT；5 → AGND；6 → DRV；7 → VDD；8 → VREF |
| C17 | 1 µF/16 V | VREF — AGND |
| R23 | 17.4 k 1% | VREF — RTCT |
| C18 | 1.0 nF C0G | RTCT — AGND |
| Q3 | MMBT3904 | B → RTCT；C → VREF；E → RAMP_E |
| R24 | 1 k | RAMP_E — AGND |
| C19 | 4.7 nF C0G/X7R | RAMP_E — RAMP_C |
| R25 | 2.7 k | RAMP_C — CS |
| R26 | 1 k | SRC — CS（从 Rcs 上端开尔文引线） |
| R27 | 33 k | VREF — CS |
| C20 | 220 pF C0G | CS — AGND（紧贴脚 3） |
| R28 | 1 k | VREF — COMP |
| C21 | 1 nF C0G | COMP — AGND |
| J4 | 2 针 | 1 → COMP；2 → AGND（短接即停机） |
| NT1 | Net-Tie 或 0 Ω | PGND — AGND（Rcs 下端旁） |

### 2.4 软启动与输入欠压锁定

| 位号 | 值 | 连接 |
|---|---|---|
| R29 | 33 k | VREF — SS |
| R30 | **62 k**（压低短路峰值，见保护文档 4.2；330 k 会让变压器在最坏短路时饱和） | SS — AGND |
| C22 | 100 nF X7R | SS — AGND |
| D8 | 1N4148W | A → SS；K → VREF |
| Q4 | MMBT3906 | **E → COMP；B → SS；C → AGND** |
| U3 | LMV331 | 1(IN+) → UV_IN；2 → AGND；3(IN−) → UV_REF；4(OUT) → RUN；5 → VREF |
| R31 | 100 k 1% | VIN — UV_DIV |
| R32 | 8.25 k 1% | UV_DIV — AGND |
| R33 | 270 k 1% | RUN — UV_DIV（回差） |
| R34 | 10 k | UV_DIV — UV_IN |
| C23 | 1 nF | UV_IN — AGND |
| R35 | 30 k 1% | VREF — UV_REF |
| R36 | 10 k 1% | UV_REF — AGND |
| C24 | 10 nF | UV_REF — AGND |
| R37 | 10 k | VREF — RUN |
| D9 | BAT54 | **A → SS；K → RUN**（RUN 为低时把 SS 拉低） |
| C25 | 100 nF | VREF — AGND（紧贴 U3 脚 5） |

### 2.5 副边反馈

| 位号 | 值 | 连接 |
|---|---|---|
| R38 | 0 Ω/0805 | VOUT — VSNS（R_inj，环路测试时换 10–50 Ω） |
| R39 | 300 Ω | VSNS — LED_A |
| R40 | 1 k | LED_A — K |
| U2 | PC817 B 档 | 1(A) → LED_A；2(K) → K；3(E) → AGND；4(C) → COMP |
| U5 | TL431 | CATHODE → K；REF → REF；ANODE → SGND |
| R41 | 9.53 k 1% | VSNS — REF |
| R42 | 2.49 k 1% | REF — SGND |
| C26 | 47 nF | K — REF |

### 2.6 独立过压保护

| 位号 | 值 | 连接 |
|---|---|---|
| R43 | 220 Ω | **VOUT** — OV_A（不要从 VSNS 取，否则和主反馈共用 R38） |
| R44 | 4.7 k | OV_A — OV_K |
| U4 | PC817 B 档 | 1(A) → OV_A；2(K) → OV_K；3(E) → AGND；4(C) → SS |
| D10 | 13 V/2% 稳压管 | K → OV_K；A → SGND |

### 2.7 测试点

VIN、PGND、VDD、VREF、COMP、SS、RUN、CS（芯片脚侧）、SRC、GATE、DRAIN；VOUT、SGND、REF、K、SEC_A、VSNS。高频点旁 5 mm 内各配一个地焊盘。

## 3. 画完先查这十条

- [ ] Q2 的 D 朝输入、S 朝负载。画反后体二极管一直导通，防反接失效
- [ ] D1 阴极在 S 侧；没有 D1 时 32 V 会全部加在 Q2 的 G–S 上，超过它的 ±20 V 级额定
- [ ] T1 脚 5 接 D6 阳极，脚 6 接 PGND；接反后辅助绕组按正激方向输出
- [ ] U1 的 FB（脚 2）接 AGND，不悬空
- [ ] Q4 是 PNP，发射极朝 COMP
- [ ] D8 阴极朝 VREF，D9 阴极朝 RUN，两只方向不同
- [ ] U2 的集电极接 COMP，U4 的集电极接 **SS**，两只不能互换
- [ ] R43 取自 VOUT，R39 和 R41 取自 VSNS
- [ ] R2 与 C5 串联。直接把 C5 并在母线上会减弱阻尼
- [ ] U2、U4 的 3、4 脚侧全是 PRI 网络，1、2 脚侧全是 SEC 网络

## 4. BOM（候选，未采购）

核对状态的含义：

- **已核对**：参数在原厂手册正文中读到。
- **检索核对**：参数来自原厂产品页或分销商页面的检索摘要，没有打开手册全文，下单前要再看一次手册。
- **待核对**：只有规格要求，料号或关键参数还没有查证。

### 4.1 半导体

| 位号 | 候选料号 | 关键参数 | 封装 | 数量 | 核对 |
|---|---|---|---|---:|---|
| U1 | UCC28C43DR（TI） | UVLO 8.4/7.6 V 典型，VDD 绝对最大 20 V，$D_{max}$ 96% 典型 | SOIC-8 | 1 | 已核对（脚序同） |
| U3 | LMV331IDBVR（TI） | VCC 2.7–5.5 V，开集输出 | SOT-23-5 | 1 | 已核对（脚序 1 IN+、2 GND、3 IN−、4 OUT、5 VCC） |
| U5 | TL431（TI，DBZ） | 2.495 V 基准 | SOT-23-3 | 1 | 已核对：1 阴极、2 REF、3 阳极。**TL432 的 1、2 脚相反** |
| U2、U4 | EL817(B) 或 PC817 B 档 | CTR 130–260%（5 mA，5 V） | DIP-4 | 2 | CTR 检索核对；VCEO（35 V 或 80 V，因厂家而异）和脚序待核对 |
| Q1 | IPA083N10N5XKSA1（Infineon） | 100 V，8.3 mΩ，Qg 37 nC | TO-220 FullPAK | 1 | 检索核对；不要误买 IPA083N10NM5S |
| Q2 | SQD50P06-15L（Vishay） | −60 V，15.5 mΩ@−10 V | TO-252 | 1 | 检索核对；$V_{GS}$ 上限和脉冲电流待核对 |
| Q3 | MMBT3904 | NPN，40 V | SOT-23 | 1 | 脚序待核对 |
| Q4 | MMBT3906（onsemi 或 Nexperia） | PNP，−40 V；1 B、2 E、3 C | SOT-23 | 1 | 脚序检索核对；$V_{EBO}$ 待核对 |
| D5 | STPS30L60CT（ST） | 60 V，2×15 A，125 °C/15 A 时 $V_F$ 最大 0.56 V | TO-220AB | 1 | 检索核对，ST 标为在产；125 °C 漏电较大（60 V 时约 77–130 mA），散热片不能省 |
| D4 | ES2D | 200 V，2 A，trr 约 20 ns | SMB | 1 | 检索核对 |
| D6 | ES1D | 200 V，1 A | SMA | 1 | 检索核对；trr 待核对 |
| D2 | SMCJ33A（Littelfuse） | 33 V 关态，36.7–40.6 V 击穿，53.3 V 钳位@28.2 A | SMC | 1 | 检索核对 |
| D1 | BZT52C12 | 12 V | SOD-123 | 1 | 待核对 |
| D7 | BZT52C16 | 16 V，约 15.3–17.1 V | SOD-123 | 1 | 检索核对；上限低于 VDD 绝对最大值 20 V |
| D10 | BZX84-B13（Nexperia） | 13 V ±2% | SOT-23 | 1 | 检索核对；脚序待核对 |
| D8（D3 DNP） | 1N4148W | 开关二极管 | SOD-123 | 1 | 检索核对；各厂家 VR 标 75 或 100 V |
| D9 | BAT54（单管） | 30 V，200 mA；1 脚 A，3 脚 K，2 脚空 | SOT-23 | 1 | 检索核对；不要买成 BAT54A/C/S |

### 4.2 磁性件、保险丝、端子

| 位号 | 候选料号 | 关键参数 | 数量 | 核对 |
|---|---|---|---:|---|
| T1 磁芯 | PQ26/25-3C95（Ferroxcube，无气隙）或 PC40 级同规格 | 按绕制表磨中柱到约 0.85 mm 总气隙，$L_m$ = 14 µH | 1 副 | 检索核对 |
| T1 骨架 | CPV-PQ26/25-1S-12P-Z | 立式 12 脚 | 1 | 检索核对；脚距按实物量 |
| L1 | XAL1010-472ME（Coilcraft） | 4.7 µH，DCR 5.7 mΩ 最大，$I_{sat}$ 25 A 级 | 1 | 检索核对 |
| F1 | 0452008.MRL（Littelfuse 452，慢断） | 8 A | 1 | 额定电流检索核对；电压等级（60 V DC 或 75 V）和 $I^2t$ 各页面不一致，待核对 |
| J1、J2 | 5.08 mm 2 位端子，≥10 A | | 2 | 待核对 |
| J3、J4 | 2.54 mm 排针 2 位 | | 2 | — |
| 散热片 | TO-220，≤15 K/W | Q1、D5 各一只，D5 背板是 VOUT，与 Q1 共用时必须绝缘 | 2 | 待核对 |

### 4.3 电容

| 位号 | 规格 | 候选料号 | 封装 | 数量 | 核对 |
|---|---|---|---|---:|---|
| C1–C4 | 10 µF/100 V X7S | C5750X7S2A106M230KB（TDK） | 2220 | 4 | 规格检索核对；**32 V 偏压下的有效容量待核对**，设计按总有效 14–24 µF 校核 |
| C5 | 220 µF/63 V 低阻抗 | EEU-FR1J221（Panasonic） | 径向 | 1 | 检索核对；ESR 各页面给 12 或 33 mΩ，待核对 |
| C6 | 100 nF/100 V X7R | — | 0805 | 1 | 待核对 |
| C7 | 220 nF/100 V X7R | — | 1210 | 1 | 待核对；偏压 44 V 时的容量要查曲线 |
| C10–C12 | 470 µF/16 V，≤12 mΩ，≥5 A | APSF160ELL471MJB5S（Chemi-Con） | Ø10×11.5，脚距 5 | 3 | 检索核对：10 mΩ、6.1 A@100 kHz，在产。Panasonic 16SEPC470M 参数相同，但已标为不推荐新设计 |
| C13、C14 | 10 µF/25 V X7R | — | 1206 | 2 | 待核对 |
| C15 | 150 µF/35 V | EEU-FM1V151（Panasonic） | Ø8×11.5，脚距 3.5 | 1 | 检索核对 |
| C16、C25 | 100 nF/50 V X7R | — | 0603 | 2 | — |
| C17 | 1 µF/16 V X7R | — | 0603 | 1 | — |
| C18、C21 | 1.0 nF/50 V **C0G** | — | 0603 | 2 | — |
| C19 | 4.7 nF/50 V C0G 或 X7R | — | 0603 | 1 | — |
| C20 | 220 pF/50 V C0G | — | 0603 | 1 | — |
| C22 | 100 nF/50 V X7R | — | 0603 | 1 | — |
| C23 | 1 nF/50 V | — | 0603 | 1 | — |
| C24 | 10 nF/50 V X7R | — | 0603 | 1 | — |
| C26 | 47 nF/50 V X7R | — | 0603 | 1 | — |
| C8、C9、CY1 | 见 2.2 | — | 0805/1206 | DNP | — |

### 4.4 电阻

| 位号 | 值 | 封装/功率 | 数量 | 备注 |
|---|---|---|---:|---|
| R3–R6 | 0.3 Ω 1% | 2512/1 W | 4 | 候选 WSL2512R3000FEA（Vishay），检索核对。**R0300 是 30 mΩ，别选错** |
| R10–R17 | 4.99 k 1% | 2512/1 W | 8 | CRCW2512 系列，1 W/500 V 检索核对；每只满载约 0.39 W（漏感 2% 时） |
| R2 | 0.33 Ω | 2512/1 W | 1 | 抗浪涌型，待核对 |
| R21 | 22 k | 1206/0.25 W | 1 | 承受母线电压，满载约 19 mW |
| R7 | 10 Ω | 0805 | 1 | 栅极电阻 |
| R22 | 10 Ω | 0805 | 1 | |
| R31 | 100 k 1% | 0805 | 1 | |
| R32 / R33 / R35 / R36 | 8.25 k / 270 k / 30 k / 10 k，均 1% | 0603 | 各 1 | 欠压门限，不要换成 5% |
| R23 | 17.4 k 1% | 0603 | 1 | 定频率 |
| R41 / R42 | 9.53 k / 2.49 k，均 1% | 0603 | 各 1 | 定输出电压 |
| R1 | 100 k | 0805 | 1 | |
| R9、R34、R37 | 10 k | 0603 | 3 | |
| R24、R26、R28、R40 | 1 k | 0603 | 4 | |
| R25 | 2.7 k | 0603 | 1 | |
| R27、R29 | 33 k | 0603 | 2 | |
| R30 | 62 k 1% | 0603 | 1 | 不要用 330 k，除非变压器 100 °C 饱和电流 ≥22 A |
| R39 | 300 Ω | 0805 | 1 | |
| R43 | 220 Ω | 0805 | 1 | |
| R44 | 4.7 k | 0603 | 1 | |
| R38、JP1 | 0 Ω | 0805 | 2 | |
| R8、R18、R19、R20 | 见 2.2 | 0805/1206 | DNP | |

## 5. 核对来源

- [TI UCC28C43 数据手册](https://www.ti.com/lit/ds/symlink/ucc28c43.pdf)、[TI LMV331 数据手册](https://www.ti.com/lit/ds/symlink/lmv331.pdf)、[TI TL431 数据手册](https://www.ti.com/lit/ds/symlink/tl431.pdf)
- [Infineon IPA083N10N5](https://infineon.com/cms/en/product/power/mosfet/n-channel/ipa083n10n5)、[Vishay SQD50P06-15L](https://www.vishay.com/docs/69098/sqd50p06.pdf)、[ST STPS30L60C](https://www.st.com/en/diodes-and-rectifiers/stps30l60c.html)
- [Littelfuse SMCJ33A](https://m.littelfuse.com/products/tvs-diodes/surface-mount/smcj/smcj33a.aspx)、[Littelfuse 452/454 系列](https://www.mouser.com/datasheet/2/240/Littelfuse_Fuse_452_454_Datasheet_pdf-693330.pdf)、[Coilcraft XAL1010](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal1010/)
- [onsemi ES2D](https://www.onsemi.com/pdf/datasheet/es2d-d.pdf)、[onsemi MMBT3906](https://www.onsemi.com/download/data-sheet/pdf/mmbt3906lt1-d.pdf)、[Diodes BZT52C16](https://www.diodes.com/part/view/BZT52C16)
- [Chemi-Con APSF160ELL471MJB5S（DigiKey）](https://www.digikey.ie/en/products/detail/chemi-con/APSF160ELL471MJB5S/3528479)、[Ferroxcube PQ26/25-3C95（DigiKey）](https://www.digikey.hk/en/products/detail/ferroxcube/PQ26-25-3C95/7041642)、[Vishay WSL2512R3000FEA（LCSC）](https://lcsc.com/datasheet/lcsc_datasheet_2304140030_Vishay-Intertech-WSL2512R3000FEA_C2076134.pdf)
