"""60W 低压反激参数化计算器：18-32V DC -> 12V/5A，UC3843/UCC28C43 + TL431 + PC817。

用法：
    python flyback_60w_calc.py              按 CORE_NAME 计算并自检
    python flyback_60w_calc.py --core EE25  临时换磁芯
    python flyback_60w_calc.py --all        只看各磁芯对比

单位：代码内部全部为 SI；仅磁芯/线规表用 mm、mm2、mm3。任何自检不通过时退出码为 1。
"""
import argparse
import math
import sys

# ============================== 1. 规格 ==============================
VIN_MIN, VIN_NOM, VIN_MAX = 18.0, 24.0, 32.0
VO, IO = 12.0, 5.0
VO_RIPPLE_PP = 0.120        # 1% Vo，清单未给纹波指标，此处为自定
T_AMB = 50.0
ETA = 0.82                  # 效率假设，末尾用损耗累加反校

# ============================== 2. 设计选择 ==============================
CORE_NAME = "PQ2625"
FSW = 100e3
D_TARGET = 0.53             # VIN_MIN 满载目标占空比
K_RIPPLE = 0.85             # VIN_MIN 满载时 dI / I_on平均；越大 Lm 越小、气隙储能越少
VF_SEC = 0.55               # 副边肖特基压降（热态估计）
VF_AUX = 0.70
V_ON_DROP = 0.50            # 原边 MOS + Rcs 导通压降
VAUX_TARGET = 12.0
NP_FORCE = NS_FORCE = LM_FORCE = None   # 实物定型后可填实际匝数/电感复核
LM_TOL = 0.10
LK_TARGET, LK_MAX = 0.015, 0.020        # 漏感/Lm：目标、拒收线（RCD 按拒收线设计）

# ============================== 3. 磁芯与骨架 ==============================
# ae/amin mm2, le mm, ve mm3, g 磁芯窗口高 mm；aw/bw/mlt = 骨架绕线面积/宽度/平均匝长
CORES = {
    # Ferroxcube PQ26/20 + CPV-PQ26/20-1S-12P；g 为估计值
    "PQ2620": dict(ae=121.0, amin=109.0, le=45.0, ve=5470.0, g=11.5, aw=31.1, bw=9.0, mlt=56.4),
    # Ferroxcube PQ26/25 + CPV-PQ26/25-1S-12P；g 为估计值
    "PQ2625": dict(ae=120.0, amin=108.0, le=54.3, ve=6530.0, g=16.1, aw=47.5, bw=13.6, mlt=56.4),
    # TDK E25/13/7 (B66317) + B66208；g、bw 为估计值
    "EE25": dict(ae=52.5, amin=51.5, le=57.5, ve=3020.0, g=17.4, aw=61.0, bw=15.0, mlt=50.0),
}
B_SAT_100C = 0.38           # PC40 @100C；换 PC95/N97 可改 0.41
B_SAT_DERATE = 0.90
MU_E_UNGAPPED = 1600.0      # 成品磁芯无气隙有效磁导率
PV_REF = 410e3              # W/m3 @100kHz/200mT/100C（PC40）
PV_ALPHA, PV_BETA = 1.4, 2.5

# ============================== 4. 绕组 ==============================
WIRES = {0.20: 0.239, 0.25: 0.297, 0.30: 0.355, 0.35: 0.410,   # 裸径: 2级漆包外径 mm
         0.40: 0.462, 0.45: 0.516, 0.50: 0.569, 0.60: 0.674}
J_MAX = 9.5                 # A/mm2；小磁芯短匝长可超过 4-6 的经验值，以温升自检为准
KU_MAX = 0.40
BUILD_MAX = 0.90            # 绕组总厚 / 骨架可用高度，手绕需留蓬松余量
WIDTH_MARGIN = 0.4          # mm，绕线宽度余量
TAPE_T = 0.06               # mm/层
# 安全低压输入，按功能绝缘；若改市电输入须换加强绝缘（3 层+挡墙或三重绝缘线）
TAPE_PS, TAPE_SS, TAPE_PA, TAPE_OUT = 2, 1, 1, 2   # 原-副、副边层间、原-辅、外包 层数
AUX_WIRE = 0.25
LEAD_LEN = 0.10             # m，每个绕组两端引线合计
AC_LOSS_MARGIN = 1.5        # 反激原副边不同时导通 + 气隙边缘磁通，Dowell 会低估
T_WIRE = 100.0

# ============================== 5. 控制器 UCC28C43（UC3843 引脚兼容） ==============================
VCS_MIN, VCS_TYP, VCS_MAX = 0.90, 1.00, 1.10
TD_CS_MAX = 70e-9           # UC3843 改 300e-9
VOSC_PP = 1.9               # UC3843 改 1.7
DMAX_IC = 0.96
VREF = 5.0
K_RTCT = 1.75               # f = K/(RT*CT)，由手册 10k/3.3nF/53kHz 反算；UC3843 用 1.72
CT_OSC = 1e-9
VDD_UVLO_OFF_MAX, VDD_REC_MAX = 8.2, 18.0
R_DRV_ON, R_DRV_OFF, RG_EXT = 10.0, 5.5, 10.0
R_CSF = 1000.0
V_CS_OFFSET = 0.15          # VREF 经 RP 注入的直流偏置，用来减小 Rcs 损耗；0 表示不装 RP
TAU_LEB = 150e-9
# 输出短路：占空比很小，隔直斜坡的贡献为负，等效限流点反而更高
D_SHORT = 0.05
R_SS_TOP, R_SS_BOT = 33e3, 62e3   # 软启动分压；PNP 同时把 COMP 钳在 VSS+VEB
V_EB_SS = 0.60
COMP_OFS_MIN, COMP_GAIN_MIN = 1.00, 2.85  # 假设的容差下限（典型 1.15V、3）
V_OUT_SHORT = 1.0                 # 短路时整流管压降 + 线路压降
I_LIM_MARGIN = 1.05         # 已按 VCS 下限 0.9V 计，另由 Lm-10% 自检兜底
R_CS_LIST = [0.05, 0.068, 0.082, 0.10, 0.12, 0.15, 0.18, 0.20, 0.22, 0.24, 0.27, 0.30, 0.33, 0.39, 0.47]
R_CS_PMAX = 1.0             # W，单只 2512 额定
R_CS_DERATE = 0.65

# ============================== 6. 功率器件 ==============================
# IPA083N10N5（TO-220 FullPAK）；RDS(on) 高温系数 KT 为估计值
MOS = dict(name="IPA083N10N5", bv=100.0, rds25=8.3e-3, kt=0.007, qsw=10e-9, qg=37e-9,
           qoss=53e-9, vpl=4.8, rg=1.2, rth_jc=4.1)
RTH_CS, RTH_SA = 1.0, 15.0  # 绝缘垫/硅脂、散热片
RTH_JA_BARE = 65.0          # TO-220 无散热片典型估值
TJ_LIMIT = 110.0
VDS_DERATE = 0.80
V_CLAMP_TARGET = 45.0
RCD_RIPPLE = 0.10
DIODE_VRRM, DIODE_RING = 60.0, 1.5
CAP = dict(c=470e-6, esr=12e-3, irip=5.0, v=16.0)  # 单只固态聚合物电容的代表值
CAP_IRIP_DERATE = 0.80
P_MISC = 0.5                # W，控制/驱动/假负载/走线

MU0 = 4e-7 * math.pi
E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
       3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]
E6 = [1.0, 1.5, 2.2, 3.3, 4.7, 6.8]
E96 = [round(10 ** (i / 96), 2) for i in range(96)]


def std(x, series, mode="near"):
    dec = math.floor(math.log10(x))
    vals = [s * 10.0 ** d for d in (dec - 1, dec, dec + 1) for s in series]
    if mode == "up":
        return min(v for v in vals if v >= x * 0.999)
    if mode == "down":
        return max(v for v in vals if v <= x * 1.001)
    return min(vals, key=lambda v: abs(math.log(v / x)))


def rho_cu(t):
    return 1.724e-8 * (1 + 0.00393 * (t - 20))


def skin_depth(f, t=T_WIRE):
    return math.sqrt(rho_cu(t) / (math.pi * f * MU0))


# ============================== 工作点 ==============================
def operating_point(vin, po, n, lm):
    ve, vor = vin - V_ON_DROP, n * (VO + VF_SEC)
    pin, io = po / ETA, po / VO
    d_ccm = vor / (vor + ve)
    p_crit = vin * d_ccm * (ve * d_ccm / (lm * FSW)) / 2 * ETA
    if po >= p_crit:
        d, mode = d_ccm, "CCM"
        d2 = 1 - d
        di = ve * d / (lm * FSW)
        ip_mid, is_mid = pin / (vin * d), io / d2
        ipk, ival = ip_mid + di / 2, ip_mid - di / 2
        ispk = is_mid + n * di / 2
        iprms = math.sqrt(d * (ip_mid ** 2 + di ** 2 / 12))
        isrms = math.sqrt(d2 * (is_mid ** 2 + (n * di) ** 2 / 12))
    else:
        mode = "DCM"
        d = math.sqrt(2 * pin * lm * FSW * ve / vin) / ve
        ipk = di = ve * d / (lm * FSW)
        ival, ip_mid = 0.0, ipk / 2
        d2 = lm * ipk * FSW / vor
        ispk = 2 * io / d2
        iprms, isrms = ipk * math.sqrt(d / 3), ispk * math.sqrt(d2 / 3)
    return dict(vin=vin, ve=ve, po=po, mode=mode, d=d, d2=d2, di=di, ipk=ipk, ival=ival,
                ip_mid=ip_mid, iprms=iprms, ispk=ispk, isrms=isrms, vor=vor, p_crit=p_crit,
                m1=ve / lm, m2=vor / lm)


# ============================== CS 网络（叠加定理） ==============================
def par(*rs):
    return 1 / sum(1 / r for r in rs if r)


class CsNet:
    """采样信号经 RCSF、斜坡经 CRAMP+RRAMP（隔直）、偏置经 RP 汇于 CS 脚。"""

    def __init__(self, rcs, r_ramp, rp):
        self.rcs, self.r_ramp, self.rp = rcs, r_ramp, rp
        self.r_th = par(R_CSF, r_ramp, rp)
        self.ga = self.r_th / R_CSF
        self.gb = self.r_th / r_ramp
        self.gdc = rp / (R_CSF + rp) if rp else 1.0
        self.vofs = VREF * R_CSF / (R_CSF + rp) if rp else 0.0
        self.s_osc = VOSC_PP * FSW / DMAX_IC

    def i_limit(self, vth, d, di):
        ramp_ac = VOSC_PP * (d / DMAX_IC - 0.5)
        # 采样均值 Rcs*d*(Ipk - di/2) 走直流增益 gdc，其余交流分量走 ga
        k = self.rcs * (self.gdc * d + self.ga * (1 - d))
        rest = self.vofs + self.gb * ramp_ac - self.rcs * (self.gdc - self.ga) * d * di / 2
        return (vth - rest) / k

    def mc(self, m1):
        return 1 + self.gb * self.s_osc / (self.ga * m1 * self.rcs)


def quality(mc, d):
    x = mc * (1 - d) - 0.5
    return 1 / (math.pi * x) if x > 0 else math.inf


def design_cs(op):
    mc_need = max((1 / math.pi + 0.5) / (1 - op["d"]), 1 + 0.5 * op["m2"] / op["m1"])
    s_osc = VOSC_PP * FSW / DMAX_IC
    rp = R_CSF * (VREF / V_CS_OFFSET - 1) if V_CS_OFFSET > 0 else None
    rcs = 0.05
    for _ in range(100):
        r_ramp = R_CSF * s_osc / ((mc_need - 1) * op["m1"] * rcs)
        i_now = CsNet(rcs, r_ramp, rp).i_limit(VCS_MIN, op["d"], op["di"])
        rcs *= (i_now / (op["ipk"] * I_LIM_MARGIN)) ** 0.7
    rcs_ideal = rcs
    options = [(r / k, -k, r) for k in (2, 3, 4) for r in R_CS_LIST
               if r / k <= rcs_ideal * 1.005 and op["iprms"] ** 2 * r / k / k <= R_CS_DERATE * R_CS_PMAX]
    if not options:
        raise ValueError("R_CS_LIST 中没有满足限流和功率降额的组合")
    rcs, k, r_each = max(options)
    r_ramp = std(R_CSF * s_osc / ((mc_need - 1) * op["m1"] * rcs), E24, "down")
    rp = std(rp, E24) if rp else None
    net = CsNet(rcs, r_ramp, rp)
    net.rcs_ideal, net.k, net.r_each, net.mc_need = rcs_ideal, -k, r_each, mc_need
    net.c_csf = std(TAU_LEB / net.r_th, E6)
    net.tau = net.r_th * net.c_csf
    net.c_ramp = std(10 / (2 * math.pi * FSW * (r_ramp + R_CSF)), E6, "up")
    return net


# ============================== 气隙 ==============================
def gap_length(core, n_turns, lm):
    """McLyman 边缘磁通修正迭代；返回 (理想气隙, 修正后气隙, F)，单位 mm。"""
    base = MU0 * n_turns ** 2 * core["ae"] * 1e-6 / lm * 1e3
    core_part = core["le"] / MU_E_UNGAPPED
    lg, f = base - core_part, 1.0
    for _ in range(60):
        if lg <= 0:
            return base - core_part, lg, f
        f = 1 + lg / math.sqrt(core["ae"]) * math.log(2 * core["g"] / lg)
        lg = base * f - core_part
    return base - core_part, lg, f


def al_from_gap(core, lg, mu_e=MU_E_UNGAPPED):
    f = 1 + lg / math.sqrt(core["ae"]) * math.log(2 * core["g"] / lg)
    return MU0 * core["ae"] * f / (lg + core["le"] / mu_e) * 1e6


# ============================== 绕组 ==============================
def dowell(d_wire, wires_per_layer, width, p, f):
    h = 0.886 * d_wire
    phi = h * 1e-3 / skin_depth(f) * math.sqrt(min(1.0, h * wires_per_layer / width))
    if phi < 1e-3:
        return 1.0
    a = (math.sinh(2 * phi) + math.sin(2 * phi)) / (math.cosh(2 * phi) - math.cos(2 * phi))
    b = (math.sinh(phi) - math.sin(phi)) / (math.cosh(phi) + math.cos(phi))
    return phi * (a + 2 * (p * p - 1) / 3 * b)


def trapezoid_harmonics(d, i_start, i_end, count=20, pts=2000):
    """占空比 d 内由 i_start 线性变到 i_end 的脉冲：返回直流值和各次谐波有效值平方。"""
    out = []
    wave = [i_start + (i_end - i_start) * (k + 0.5) / pts for k in range(pts)]
    for h in range(1, count + 1):
        w = 2 * math.pi * h * d / pts
        c = sum(v * math.cos(w * (k + 0.5)) for k, v in enumerate(wave)) * 2 * d / pts
        s = sum(v * math.sin(w * (k + 0.5)) for k, v in enumerate(wave)) * 2 * d / pts
        out.append((c * c + s * s) / 2)
    return d * (i_start + i_end) / 2, out


def pick_wire(turns, irms, bw, d_max):
    """在趋肤限制内选线径/股数：先求层数最少，再求最薄，最后求铜面积最大。"""
    best = None
    usable = bw - WIDTH_MARGIN
    for dia, od in WIRES.items():
        if dia > d_max:
            continue
        per_layer = int(usable / (turns * od))
        for m in range(1, 9):
            if per_layer >= 1:
                strands, layers, wpl = per_layer * m, m, per_layer * turns
            else:
                strands, layers = m, math.ceil(turns * m * od / usable)
                wpl = turns * m / layers
            area = strands * math.pi * dia ** 2 / 4
            if irms / area <= J_MAX:
                key = (layers, round(layers * od, 3), -area)
                if best is None or key < best[0]:
                    best = (key, dict(dia=dia, od=od, strands=strands, layers=layers, wpl=wpl,
                                      area=area, j=irms / area, height=layers * od))
                break
    if best is None:
        raise ValueError("线规表内没有满足电流密度的绕法")
    return best[1]


def design_winding(core, np_, ns, naux, op):
    d_max = 2 * skin_depth(FSW) * 1e3
    bw, mlt = core["bw"], core["mlt"] * 1e-3
    np1, np2 = math.ceil(np_ / 2), np_ // 2
    pri = pick_wire(np1, op["iprms"], bw, d_max)
    sec = pick_wire(ns, op["isrms"], bw, d_max)
    aux_od = WIRES[AUX_WIRE]
    n_tape = (2 * TAPE_PS + TAPE_SS * (sec["layers"] - 1) + TAPE_PA + TAPE_OUT
              + 2 * TAPE_SS * (pri["layers"] - 1))
    build = 2 * pri["height"] + sec["height"] + aux_od + n_tape * TAPE_T
    height = core["aw"] / bw
    cu = np_ * pri["area"] + ns * sec["area"] + naux * math.pi * AUX_WIRE ** 2 / 4

    def resistance(turns, area, t):
        return rho_cu(t) * (turns * mlt + LEAD_LEN) / (area * 1e-6)

    r_p, r_s = resistance(np_, pri["area"], T_WIRE), resistance(ns, sec["area"], T_WIRE)
    wave_p = trapezoid_harmonics(op["d"], op["ival"], op["ipk"])
    is_val = max(0.0, 2 * (op["po"] / VO) / op["d2"] - op["ispk"])
    wave_s = trapezoid_harmonics(op["d2"], op["ispk"], is_val)

    def copper(r_dc, wave, w, p):
        dc, harm = wave
        ac = sum(i2 * dowell(w["dia"], w["wpl"], bw, p, FSW * (k + 1)) for k, i2 in enumerate(harm))
        return r_dc * dc ** 2, r_dc * ac * AC_LOSS_MARGIN

    p_layers, s_layers = pri["layers"], max(1.0, sec["layers"] / 2)
    pp_dc, pp_ac = copper(r_p, wave_p, pri, p_layers)
    ps_dc, ps_ac = copper(r_s, wave_s, sec, s_layers)
    lk = (MU0 * np_ ** 2 * mlt / (4 * bw * 1e-3)
          * ((2 * pri["height"] + sec["height"]) / 3 + 2 * TAPE_PS * TAPE_T) * 1e-3)
    return dict(np1=np1, np2=np2, pri=pri, sec=sec, d_max=d_max, build=build, height=height,
                ku=cu / core["aw"], cu=cu, r_p=r_p, r_s=r_s, lk_est=lk,
                r_p20=resistance(np_, pri["area"], 20), r_s20=resistance(ns, sec["area"], 20),
                p_cu=pp_dc + pp_ac + ps_dc + ps_ac, pp=(pp_dc, pp_ac), ps=(ps_dc, ps_ac))


# ============================== RCD ==============================
def clamp_voltage(lk, ipk, vor, r):
    e = 0.5 * lk * ipk ** 2 * FSW
    return vor / 2 + math.sqrt(vor ** 2 / 4 + e * r)


# ============================== 主设计流程 ==============================
def design(core_name):
    core = CORES[core_name]
    po = VO * IO
    ve_min = VIN_MIN - V_ON_DROP
    n_ideal = D_TARGET / (1 - D_TARGET) * ve_min / (VO + VF_SEC)

    def electrical(np_, ns):
        n = np_ / ns
        vor = n * (VO + VF_SEC)
        d = vor / (vor + ve_min)
        i_mid = po / ETA / VIN_MIN / d
        lm = LM_FORCE or max(1e-6, round(ve_min * d / (K_RIPPLE * i_mid * FSW) * 1e6) * 1e-6)
        op = operating_point(VIN_MIN, po, n, lm)
        net = design_cs(op)
        t_delay = net.tau + TD_CS_MAX
        i_fault = 0.0
        for vin in (VIN_MIN, VIN_MAX):
            o = operating_point(vin, po, n, lm)
            i_fault = max(i_fault, net.i_limit(VCS_MAX, o["d"], o["di"]) + o["m1"] * t_delay)
        b_fault = lm * (1 + LM_TOL) * i_fault / (np_ * core["amin"] * 1e-6)
        m1 = (VIN_MAX - V_ON_DROP) / lm
        v_comp = VREF * R_SS_BOT / (R_SS_TOP + R_SS_BOT) + V_EB_SS
        vth = min(VCS_MAX, (v_comp - COMP_OFS_MIN) / COMP_GAIN_MIN)
        i_short = net.i_limit(vth, D_SHORT, m1 * D_SHORT / FSW) + m1 * t_delay
        b_short = lm * (1 + LM_TOL) * i_short / (np_ * core["amin"] * 1e-6)
        return dict(n=n, lm=lm, op=op, net=net, i_fault=i_fault, b_fault=b_fault, t_delay=t_delay,
                    i_short=i_short, b_short=b_short)

    if NP_FORCE and NS_FORCE:
        np_, ns = NP_FORCE, NS_FORCE
        el = electrical(np_, ns)
    else:
        for ns in range(2, 80):
            np_ = round(n_ideal * ns)
            if abs(np_ / ns / n_ideal - 1) > 0.04:
                continue
            el = electrical(np_, ns)
            if el["b_fault"] <= B_SAT_DERATE * B_SAT_100C:
                break
        else:
            raise ValueError("80 匝内找不到不饱和的匝数组合，请换更大的磁芯")

    r = dict(name=core_name, core=core, po=po, n_ideal=n_ideal, np=np_, ns=ns, **el)
    n, lm, op, net = r["n"], r["lm"], r["op"], r["net"]
    r["naux"] = naux = max(1, round((VAUX_TARGET + VF_AUX) / ((VO + VF_SEC) / ns)))
    r["vaux"] = naux * (VO + VF_SEC) / ns - VF_AUX
    r["ops"] = [operating_point(v, po, n, lm) for v in (VIN_MIN, VIN_NOM, VIN_MAX)]
    r["b_pk"] = lm * op["ipk"] / (np_ * core["amin"] * 1e-6)
    r["db"] = lm * op["di"] / (np_ * core["ae"] * 1e-6)
    r["lg0"], r["lg"], r["fringe"] = gap_length(core, np_, lm)
    r["al"] = lm / np_ ** 2

    w = r["w"] = design_winding(core, np_, ns, naux, op)
    r["p_core"] = (PV_REF * (FSW / 100e3) ** PV_ALPHA * (r["db"] / 2 / 0.2) ** PV_BETA * core["ve"] * 1e-9)
    r["p_xfmr"] = w["p_cu"] + r["p_core"]
    r["rth_xfmr"] = 53.0 * (core["ve"] / 1000) ** -0.54
    r["dt_xfmr"] = r["p_xfmr"] * r["rth_xfmr"]

    lk_max = LK_MAX * lm
    vor = op["vor"]
    e_f = 0.5 * lk_max * op["ipk"] ** 2 * FSW
    r["r_cl_ideal"] = V_CLAMP_TARGET * (V_CLAMP_TARGET - vor) / e_f
    r["r_cl"] = std(r["r_cl_ideal"], E24, "down")
    r["v_cl"] = clamp_voltage(lk_max, op["ipk"], vor, r["r_cl"])
    r["p_cl"] = r["v_cl"] ** 2 / r["r_cl"]
    r["p_cl_target"] = clamp_voltage(LK_TARGET * lm, op["ipk"], vor, r["r_cl"]) ** 2 / r["r_cl"]
    r["v_cl_fault"] = clamp_voltage(lk_max, r["i_fault"], vor, r["r_cl"])
    r["c_cl"] = std(1 / (RCD_RIPPLE * r["r_cl"] * FSW), E6, "up")
    r["vds"] = VIN_MAX + r["v_cl"]
    r["vds_fault"] = VIN_MAX + r["v_cl_fault"]
    r["vds_short"] = VIN_MAX + clamp_voltage(lk_max, r["i_short"], n * V_OUT_SHORT, r["r_cl"])

    t_on = MOS["qsw"] * (RG_EXT + R_DRV_ON + MOS["rg"]) / (r["vaux"] - MOS["vpl"])
    t_off = MOS["qsw"] * (RG_EXT + R_DRV_OFF + MOS["rg"]) / MOS["vpl"]

    def mos_thermal(o, rth):
        tj = T_AMB
        for _ in range(200):
            rds = MOS["rds25"] * (1 + MOS["kt"] * (min(tj, 300) - 25))
            p = dict(cond=o["iprms"] ** 2 * rds,
                     on=0.5 * (o["vin"] + vor) * o["ival"] * t_on * FSW,
                     off=0.5 * (o["vin"] + r["v_cl"]) * o["ipk"] * t_off * FSW,
                     oss=0.5 * MOS["qoss"] * (o["vin"] + vor) * FSW)
            tj = T_AMB + rth * sum(p.values())
        return p, sum(p.values()), tj

    r["t_on"], r["t_off"] = t_on, t_off
    r["rth_ja"] = MOS["rth_jc"] + RTH_CS + RTH_SA
    r["mos"] = max((mos_thermal(o, r["rth_ja"]) for o in r["ops"]), key=lambda x: x[2])
    r["tj_bare"] = max(mos_thermal(o, RTH_JA_BARE)[2] for o in r["ops"])
    p_mos = r["mos"][1]
    r["rth_ja_max"] = (TJ_LIMIT - T_AMB) / p_mos

    r["vr"] = VIN_MAX / n + VO
    r["p_diode"] = VF_SEC * IO
    r["icap"] = math.sqrt(op["isrms"] ** 2 - IO ** 2)
    n_rip = math.ceil(r["icap"] / (CAP["irip"] * CAP_IRIP_DERATE))
    r["esr_req"] = VO_RIPPLE_PP * 2 / 3 / op["ispk"]
    r["c_req"] = IO * op["d"] / (FSW * VO_RIPPLE_PP / 3)
    nc = r["ncap"] = max(n_rip, math.ceil(CAP["esr"] / r["esr_req"]), math.ceil(r["c_req"] / CAP["c"]))
    r["dv_esr"] = op["ispk"] * CAP["esr"] / nc
    r["dv_c"] = IO * op["d"] / (FSW * CAP["c"] * nc)
    r["p_cap"] = r["icap"] ** 2 * CAP["esr"] / nc
    r["f_esr"] = 1 / (2 * math.pi * CAP["esr"] * CAP["c"])
    r["f_rhpz"] = (1 - op["d"]) ** 2 * (VO / IO) * n ** 2 / (2 * math.pi * op["d"] * lm)

    r["p_rcs"] = op["iprms"] ** 2 * net.rcs
    r["losses"] = {"MOSFET": p_mos, "Rcs": r["p_rcs"], "RCD钳位": r["p_cl"], "副边二极管": r["p_diode"],
                   "变压器": r["p_xfmr"], "输出电容": r["p_cap"], "其他": P_MISC}
    r["eta"] = po / (po + sum(r["losses"].values()))
    r["checks"] = run_checks(r)
    return r


def run_checks(r):
    op, net, w, n, lm = r["op"], r["net"], r["w"], r["n"], r["lm"]
    out = []

    def check(name, ok, detail):
        out.append((bool(ok), name, detail))

    b_lim = B_SAT_DERATE * B_SAT_100C
    check("B_max < B_sat（限流最坏点）", r["b_fault"] <= b_lim,
          f"{r['b_fault'] * 1e3:.0f} mT <= {b_lim * 1e3:.0f} mT（Bsat {B_SAT_100C * 1e3:.0f} mT x {B_SAT_DERATE}）")
    check("B_max < B_sat（输出短路，不打折）", r["b_short"] <= B_SAT_100C,
          f"{r['b_short'] * 1e3:.0f} mT <= {B_SAT_100C * 1e3:.0f} mT，Ipk={r['i_short']:.1f} A")
    check("窗口填充率 Ku", w["ku"] <= KU_MAX, f"{w['ku']:.3f} <= {KU_MAX}")
    check("绕组总厚能装进骨架", w["build"] <= BUILD_MAX * w["height"],
          f"{w['build']:.2f} mm <= {BUILD_MAX * w['height']:.2f} mm")
    check("变压器温升", r["dt_xfmr"] <= 50, f"{r['dt_xfmr']:.0f} K <= 50 K")
    check("气隙可加工", 0.05 <= r["lg"] <= 1.5, f"{r['lg']:.2f} mm 在 0.05-1.5 mm")
    check("漏感估算低于目标", w["lk_est"] <= LK_TARGET * lm,
          f"{w['lk_est'] * 1e6:.2f} uH <= {LK_TARGET * lm * 1e6:.2f} uH（不含引线）")
    check("Vds 正常降额", r["vds"] <= VDS_DERATE * MOS["bv"], f"{r['vds']:.1f} V <= {VDS_DERATE * MOS['bv']:.0f} V")
    check("Vds 限流故障", r["vds_fault"] < MOS["bv"], f"{r['vds_fault']:.1f} V < {MOS['bv']:.0f} V")
    check("Vds 输出短路", r["vds_short"] < MOS["bv"], f"{r['vds_short']:.1f} V < {MOS['bv']:.0f} V")
    check("MOS 结温（带散热片）", r["mos"][2] <= TJ_LIMIT, f"{r['mos'][2]:.0f} C <= {TJ_LIMIT:.0f} C")
    vr = r["vr"] * DIODE_RING
    check("副边二极管反压含振铃", vr <= 0.9 * DIODE_VRRM, f"{vr:.1f} V <= {0.9 * DIODE_VRRM:.0f} V")

    lo = operating_point(VIN_MIN, r["po"], n, lm * (1 - LM_TOL))
    ilim_min = net.i_limit(VCS_MIN, lo["d"], lo["di"])
    check("最低限流仍能满载（Lm -10%）", ilim_min >= lo["ipk"], f"{ilim_min:.2f} A >= {lo['ipk']:.2f} A")
    check("Rcs 单只功率", r["p_rcs"] / net.k <= R_CS_DERATE * R_CS_PMAX,
          f"{r['p_rcs'] / net.k:.2f} W <= {R_CS_DERATE * R_CS_PMAX:.2f} W")

    margins, qs = [], []
    for vin in (VIN_MIN, VIN_NOM, VIN_MAX):
        for k in (1 - LM_TOL, 1, 1 + LM_TOL):
            o = operating_point(vin, r["po"], n, lm * k)
            mc = net.mc(o["m1"])
            margins.append((mc - 1) * o["m1"] / (0.5 * (o["m2"] - o["m1"])) if o["m2"] > o["m1"] else math.inf)
            qs.append(quality(mc, o["d"]))
    check("无次谐波振荡（全输入/Lm±10%）", min(margins) > 1 and max(qs) <= 1.5,
          f"最坏 Q = {max(qs):.2f} <= 1.5")
    ton_min = r["ops"][-1]["d"] / FSW
    check("前沿消隐不侵占导通时间", net.tau <= 0.1 * ton_min,
          f"{net.tau * 1e9:.0f} ns <= {0.1 * ton_min * 1e9:.0f} ns")
    check("VDD 在工作范围", VDD_UVLO_OFF_MAX + 1 <= r["vaux"] <= VDD_REC_MAX - 2,
          f"{VDD_UVLO_OFF_MAX + 1:.1f} <= {r['vaux']:.1f} <= {VDD_REC_MAX - 2:.1f} V")
    check("输出纹波", r["dv_esr"] + r["dv_c"] <= VO_RIPPLE_PP,
          f"{(r['dv_esr'] + r['dv_c']) * 1e3:.0f} mV <= {VO_RIPPLE_PP * 1e3:.0f} mV")
    check("输出电容纹波电流", r["icap"] / r["ncap"] <= CAP_IRIP_DERATE * CAP["irip"],
          f"{r['icap'] / r['ncap']:.2f} A/只 <= {CAP_IRIP_DERATE * CAP['irip']:.1f} A")
    check("输出电容耐压", VO <= 0.8 * CAP["v"], f"{VO:.0f} V <= {0.8 * CAP['v']:.1f} V")
    check("效率假设偏保守", r["eta"] >= ETA, f"估算 {r['eta'] * 100:.1f}% >= 假设 {ETA * 100:.0f}%")
    return out


def self_test():
    """用独立数据验证公式本身，与当前设计无关。"""
    # TDK E25/13/7 N87 手册的气隙-AL 对照表
    for gap, al in ((0.10, 489), (0.16, 347), (0.25, 250), (0.50, 151), (1.00, 91)):
        calc = al_from_gap(CORES["EE25"], gap, 1620)
        assert abs(calc / al - 1) < 0.12, f"气隙公式偏差过大: {gap} mm -> {calc:.0f} nH, 手册 {al} nH"
    n, lm = 1.6, 16e-6
    p = operating_point(VIN_MIN, 60, n, lm)["p_crit"]
    a, b = operating_point(VIN_MIN, p * 1.0001, n, lm), operating_point(VIN_MIN, p * 0.9999, n, lm)
    assert a["mode"] == "CCM" and b["mode"] == "DCM", "CCM/DCM 判据错误"
    for key in ("d", "ipk", "iprms"):
        assert abs(a[key] / b[key] - 1) < 0.01, f"CCM/DCM 边界处 {key} 不连续"
    dc, harm = trapezoid_harmonics(0.5, 4.0, 10.0, count=60)
    rms2 = 0.5 * (7.0 ** 2 + 6.0 ** 2 / 12)
    assert abs((dc ** 2 + sum(harm)) / rms2 - 1) < 0.02, "谐波分解不满足帕塞瓦尔定理"
    # CS 限流解代回时域波形
    net, d, di = CsNet(0.06, 5100.0, 24000.0), 0.53, 5.5
    ipk = net.i_limit(1.0, d, di)
    avg = net.rcs * d * (ipk - di / 2)
    vcs = (net.vofs + net.gdc * avg + net.ga * (net.rcs * ipk - avg)
           + net.gb * VOSC_PP * (d / DMAX_IC - 0.5))
    assert abs(vcs - 1.0) < 1e-9, "CS 叠加方程不自洽"


# ============================== 输出 ==============================
def head(k, title):
    print(f"\n[{k}] {title}\n" + "-" * 72)


def row(name, value, note=""):
    pad = 30 - sum(2 if ord(c) > 0x2E80 else 1 for c in name)
    print(f"  {name}{' ' * max(1, pad)}{value}" + (f"   {note}" if note else ""))


def report(r):
    op, net, w, core = r["op"], r["net"], r["w"], r["core"]
    n, lm, np_, ns = r["n"], r["lm"], r["np"], r["ns"]
    pri, sec = w["pri"], w["sec"]
    print("=" * 72)
    print(f"60W 低压反激  {VIN_MIN:.0f}-{VIN_MAX:.0f}V -> {VO:.0f}V/{IO:.0f}A  "
          f"磁芯 {r['name']}  fsw {FSW / 1e3:.0f} kHz  eta假设 {ETA}")
    print("=" * 72)

    head(1, "占空比、反射电压、匝比")
    row("理想匝比 / 实取", f"{r['n_ideal']:.3f} / {n:.3f}", f"= {np_}:{ns}")
    row("反射电压 V_OR", f"{op['vor']:.2f} V")
    for o in r["ops"]:
        row(f"Vin={o['vin']:.0f}V 满载", f"D={o['d']:.3f}  {o['mode']}  dI={o['di']:.2f}A  "
            f"Ipk={o['ipk']:.2f}A  Iprms={o['iprms']:.2f}A  Ispk={o['ispk']:.2f}A  Isrms={o['isrms']:.2f}A")

    head(2, "励磁电感与 CCM/DCM")
    row("Lm", f"{lm * 1e6:.1f} uH +/-{LM_TOL * 100:.0f}%")
    for o in r["ops"]:
        row(f"Vin={o['vin']:.0f}V 临界负载", f"{o['p_crit']:.1f} W = {o['p_crit'] / VO:.2f} A = "
            f"{o['p_crit'] / r['po'] * 100:.0f}% 负载", "以上 CCM，以下 DCM")
    for frac in (0.10, 0.02):
        o = operating_point(VIN_MAX, r["po"] * frac, n, lm)
        row(f"Vin={VIN_MAX:.0f}V {frac * 100:.0f}% 负载", f"{o['mode']}  D={o['d']:.3f}  Ton={o['d'] / FSW * 1e6:.2f} us  "
            f"Ipk={o['ipk']:.2f} A")
    p_min = 0.5 * (r["ops"][-1]["m1"] * r["t_delay"]) ** 2 * lm * FSW
    row("最小脉宽强制输入功率", f"{p_min * 1e3:.0f} mW（{r['t_delay'] * 1e9:.0f} ns）", "低于此负载会跳周期，或加等值假负载")

    head(3, "匝数、磁密、气隙")
    row("Np / Ns / Naux", f"{np_} / {ns} / {r['naux']}", f"VDD = {r['vaux']:.1f} V")
    row("Bpk 满载 / 限流最坏", f"{r['b_pk'] * 1e3:.0f} / {r['b_fault'] * 1e3:.0f} mT",
        f"故障 Ipk={r['i_fault']:.1f} A，Lm+10%，按 Amin")
    row("Bpk 输出短路", f"{r['b_short'] * 1e3:.0f} mT", f"Ipk={r['i_short']:.1f} A，R30={R_SS_BOT / 1e3:.0f}k")
    row("交流磁摆幅 dB", f"{r['db'] * 1e3:.0f} mT", f"磁芯损耗 {r['p_core']:.2f} W")
    row("气隙 lg", f"{r['lg']:.2f} mm（中柱总气隙）", f"不计边缘磁通 {r['lg0']:.2f} mm，F={r['fringe']:.2f}")
    row("目标 AL", f"{r['al'] * 1e9:.0f} nH/N^2", "以 LCR 实测 Lm 为准调气隙")

    head(4, "趋肤深度与线径")
    row("趋肤深度 @100C", f"{skin_depth(FSW) * 1e3:.3f} mm", f"单股裸径上限 2δ = {w['d_max']:.2f} mm")
    row("原边", f"{pri['strands']} x Ø{pri['dia']:.2f} mm  {pri['area']:.3f} mm2  J={pri['j']:.1f} A/mm2",
        f"分 {w['np1']}T+{w['np2']}T，每半 {pri['layers']} 层")
    row("副边", f"{sec['strands']} x Ø{sec['dia']:.2f} mm  {sec['area']:.3f} mm2  J={sec['j']:.1f} A/mm2",
        f"{ns}T，共 {sec['layers']} 层")
    row("辅助", f"1 x Ø{AUX_WIRE:.2f} mm  {r['naux']}T")
    row("DCR @20C 原/副", f"{w['r_p20'] * 1e3:.1f} / {w['r_s20'] * 1e3:.1f} mΩ", "含引线")
    row("铜损 原(dc+ac)/副(dc+ac)", f"{w['pp'][0]:.2f}+{w['pp'][1]:.2f} / {w['ps'][0]:.2f}+{w['ps'][1]:.2f} W")

    head(5, "窗口")
    row("Ku", f"{w['ku']:.3f}", f"铜 {w['cu']:.1f} / 骨架 {core['aw']:.1f} mm2")
    row("绕组总厚 / 骨架高度", f"{w['build']:.2f} / {w['height']:.2f} mm", f"占 {w['build'] / w['height'] * 100:.0f}%")
    row("漏感理论估算", f"{w['lk_est'] * 1e6:.2f} uH = {w['lk_est'] / lm * 100:.1f}%", "不含引线")
    row("变压器损耗 / 温升", f"{r['p_xfmr']:.2f} W / {r['dt_xfmr']:.0f} K", f"Rth~{r['rth_xfmr']:.0f} K/W（经验式）")

    head(6, "电流采样、斜坡补偿、前沿消隐")
    row("D>0.5 判据", f"D={op['d']:.3f} -> {'必须补偿' if op['d'] > 0.5 else '建议补偿'}",
        f"m1={op['m1'] / 1e6:.2f}  m2={op['m2'] / 1e6:.2f} A/us")
    row("所需 mc / 实得 mc", f"{net.mc_need:.2f} / {net.mc(op['m1']):.2f}", f"Q={quality(net.mc(op['m1']), op['d']):.2f}")
    row("外加斜坡 Se", f"{net.gb * net.s_osc / 1e3:.1f} mV/us", f"振荡器斜率 {net.s_osc / 1e3:.0f} mV/us")
    row("Rcs", f"{net.k} x {net.r_each * 1e3:.0f} mΩ 并联 = {net.rcs * 1e3:.1f} mΩ",
        f"计算上限 {net.rcs_ideal * 1e3:.1f} mΩ，损耗 {r['p_rcs']:.2f} W")
    row("RCSF / CCSF", f"{R_CSF:.0f} Ω / {net.c_csf * 1e12:.0f} pF", f"tau={net.tau * 1e9:.0f} ns")
    row("RRAMP / CRAMP", f"{net.r_ramp / 1e3:.1f} kΩ / {net.c_ramp * 1e9:.1f} nF", "RT/CT 经 NPN 射随（射极下拉 1 kΩ）后注入")
    row("RP (VREF->CS)", f"{net.rp / 1e3:.0f} kΩ" if net.rp else "不装", f"直流偏置 {net.vofs * 1e3:.0f} mV")
    rt = std(K_RTCT / (FSW * CT_OSC), E96)
    row("RT / CT", f"{rt / 1e3:.1f} kΩ / {CT_OSC * 1e9:.1f} nF", f"f={K_RTCT / (rt * CT_OSC) / 1e3:.1f} kHz")
    lims = [net.i_limit(v, op["d"], op["di"]) for v in (VCS_MIN, VCS_TYP, VCS_MAX)]
    row("限流 min/typ/max @18V", " / ".join(f"{x:.1f}" for x in lims) + " A", f"满载需要 {op['ipk']:.2f} A")

    head(7, "RCD 钳位")
    row("设计漏感", f"{LK_MAX * lm * 1e6:.2f} uH（{LK_MAX * 100:.0f}% 拒收线）")
    row("Rcl / Ccl", f"{r['r_cl']:.0f} Ω / {r['c_cl'] * 1e9:.0f} nF 100V X7R", f"计算 Rcl={r['r_cl_ideal']:.0f} Ω")
    row("钳位电压 满载/故障", f"{r['v_cl']:.1f} / {r['v_cl_fault']:.1f} V")
    row("电阻损耗 @2.0%/1.5%漏感", f"{r['p_cl']:.2f} / {r['p_cl_target']:.2f} W", f"总额定取 >= {2 * r['p_cl']:.0f} W")

    head(8, "MOSFET 与副边二极管")
    p, total, tj = r["mos"]
    row("Vds 满载 / 故障", f"{r['vds']:.1f} / {r['vds_fault']:.1f} V", f"{MOS['name']}，BV {MOS['bv']:.0f} V")
    row("开关时间 on/off", f"{r['t_on'] * 1e9:.0f} / {r['t_off'] * 1e9:.0f} ns")
    row("损耗 导通/开/关/Coss", f"{p['cond']:.2f} / {p['on']:.2f} / {p['off']:.2f} / {p['oss']:.2f} W", f"合计 {total:.2f} W")
    row("θJA（带散热片）", f"{r['rth_ja']:.1f} K/W -> Tj={tj:.0f} C", f"Ta={T_AMB:.0f} C")
    row("θJA（无散热片）", f"{RTH_JA_BARE:.0f} K/W -> Tj={r['tj_bare']:.0f} C", f"允许 θJA <= {r['rth_ja_max']:.0f} K/W")
    row("二极管 VR 静态 / 含振铃", f"{r['vr']:.1f} / {r['vr'] * DIODE_RING:.1f} V", f"选 {DIODE_VRRM:.0f} V，损耗 {r['p_diode']:.2f} W")

    head(9, "输出电容")
    row("纹波电流有效值", f"{r['icap']:.2f} A")
    row("需要 ESR / C", f"<= {r['esr_req'] * 1e3:.1f} mΩ / >= {r['c_req'] * 1e6:.0f} uF")
    row("选用", f"{r['ncap']} x {CAP['c'] * 1e6:.0f}uF/{CAP['v']:.0f}V（ESR {CAP['esr'] * 1e3:.0f} mΩ，{CAP['irip']:.0f} A）",
        f"纹波 {r['dv_esr'] * 1e3:.0f}+{r['dv_c'] * 1e3:.0f} mV")
    row("ESR 零点 / 右半平面零点", f"{r['f_esr'] / 1e3:.1f} / {r['f_rhpz'] / 1e3:.1f} kHz",
        f"穿越频率取 <= {r['f_rhpz'] / 5e3:.1f} kHz")

    head(10, "损耗与效率 @18V 满载")
    for k, v in r["losses"].items():
        row(k, f"{v:.2f} W")
    row("估算效率", f"{r['eta'] * 100:.1f}%", f"总损耗 {sum(r['losses'].values()):.1f} W；按 2% 漏感的偏保守值")


def compare():
    print("\n磁芯对比（同一套规格自动重算）")
    print(f"  {'core':8}{'Np:Ns:Na':>10}{'Lm uH':>7}{'lg mm':>7}{'Bmax mT':>9}{'Ku':>7}{'build%':>8}{'Pxf W':>7}{'dT K':>6}  未通过项")
    for name in CORES:
        try:
            c = design(name)
        except ValueError as e:
            print(f"  {name:8}{e}")
            continue
        w = c["w"]
        bad = [x[1] for x in c["checks"] if not x[0]]
        turns = f"{c['np']}:{c['ns']}:{c['naux']}"
        print(f"  {name:8}{turns:>10}{c['lm'] * 1e6:>7.1f}{c['lg']:>7.2f}{c['b_fault'] * 1e3:>9.0f}{w['ku']:>7.3f}"
              f"{w['build'] / w['height'] * 100:>8.0f}{c['p_xfmr']:>7.2f}{c['dt_xfmr']:>6.0f}  {'、'.join(bad) or '无'}")


def main():
    ap = argparse.ArgumentParser(description="60W 低压反激参数化计算")
    ap.add_argument("--core", choices=sorted(CORES), default=CORE_NAME)
    ap.add_argument("--all", action="store_true", help="只输出磁芯对比")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    self_test()
    if args.all:
        compare()
        return 0
    r = design(args.core)
    report(r)
    head("自检", "设计断言")
    for ok, name, detail in r["checks"]:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}")
    compare()
    failed = [c for c in r["checks"] if not c[0]]
    print(f"\n结果: {len(r['checks']) - len(failed)}/{len(r['checks'])} 项通过" + ("" if not failed else "，设计不成立，请改参数"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
