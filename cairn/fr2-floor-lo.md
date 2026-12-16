---
type: project_topic
status: active
summary: FR2 链的底在哪——EVM 由 LO 相噪与抖动定，ACLR 由 DPD 残余与噪声底合成；时钟剖面读成调到 f_c/N 的 PLL 接整数 ×N 倍频器（曲线上仍是 (f_c/f0)²，另加倍频器的假设噪声底），EVM 只认带内相噪，ACLR 认 300 MHz 处的 L(f)；分数杂散的量级
tags: [lo, phase-noise, spurs, evm, aclr, dpd]
contains: [decision, lesson]
created: 2026-11-03
updated: 2026-12-16
related: [architecture-invariants.md]
authoring_mode: ai_generated
---
# FR2 链的底：LO、DPD 残余、噪声底

## 分解（LOG 2026-10-13，4 单元 survey、单元误差关、30°、8 符号，EVM dB / ACLR1 dBc）

- 理想 PA、噪声关：−40.34 / −64.53（只剩 DTC 量化、DPA 量化、CFR）。
- 理想 PA、噪声开（50 fs 抖动 + LO −100 dBc/Hz@1 MHz）：−28.35 / −50.66。
- Rapp PA 无 DPD：−30.07 / −37.65（噪声关）；Rapp + 阵列 DPD：−36.91 / −46.15（噪声关），−28.05 / −44.85（噪声开）。
- 结论：EVM −28 全部来自 LO 相噪与抖动，PA 与 DPD 几乎不影响它；ACLR1 平台 −44.9 = DPD 残余 −46.2 与噪声底 −50.7 的功率和。
  DPD 后 ACLR1 ≈ −45 已逼近 DTC 量化 / 抖动 / LO 的底，再加 GMP 阶数或抽头无益（见下）。

## GMP 默认（order 7 / memory_depth 1 / 无交叉项）

> 更正 2026-11-13（`dtc-openloop-grid.md`）：本节与上节的 ACLR2、DPD 后 ACLR1 都是 os 4 网格上的数，os 4 的 ACLR2 偏高 1.3–4.7 dB、
> DPD 后 ACLR1 偏高约 0.5 dB（os 16 收敛）。"记忆抽头只伤 ACLR2"的比较是同一网格上的相对比较，量级要在 os 16 上重核。
> 再更正 2026-11-16：上一条是读法 T（时钟随网格）的数。时钟固定在 4× 时（读法 P，`dtc-openloop-grid.md`），os 4 的 ACLR2 偏保守
> 2.11–2.16 dB、ACLR1 0.32–0.49 dB（DPD 前后都是）；os 4 的数是上界，本节的比较方向不变。

记忆抽头只伤 ACLR2（9 阶 1 抽头 −48.3，3 抽头 −45.0，5 抽头 −44.8）：单元链是 DPA + DTC，没挂记忆模型，多余抽头拟合噪声再生。
阶数 3/5/7/9 的 ACLR1 −44.77 / −45.14 / −45.36 / −45.39，7 阶到平台。

## 时钟剖面（ex05）

- 18 个 pll_simulator 预设随包（`bundled:<preset>`），按 (f_c/f0)² 换算到 28 GHz（相位 × f_c/f0）；换算的物理读法见下节"到载频的链"。
- **EVM 只认带内相噪**：rms 相位按 100 Hz..BW/2 积分、环路带宽以下压平，9 个 LO 的 EVM 拟合残差 0.25 dB；按 fs/2 积分时 ILCM 排最差却不是最差 EVM。
- **ACLR 认 300 MHz 处的 L(f)**：ILCM −118、ADPLL-BB −112 dBc/Hz 对应 ACLR1 −31 / −29 dBc，DPD 无能为力；其余剖面远端 −134…−141，ACLR 回到 DPD 残余的 −45。
- 斜率：EVM vs 20 log10(σ_φ)，无 DPD 0.31（PA 主导），DPD 后 0.64——最干净端仍有 DPD 残余 + 数据通路底。
- 九个 LO 全部满足 64-QAM 8 %（−21.9 dB）且余量 ≥ 4.5 dB；最干净的 Dartizio'23 ADPLL-BB DPD 后 −35.1 dB（−35.09）。

## 到载频的链：整数倍频（原 ROADMAP B10，2026-12-16）

- **读法**：载频 ≥ 1.5 × 剖面 f0 时，LO = 调到 f_in = f_c / N 的 PLL + 整数 ×N 倍频器，N 取最接近 f_c / f0 的整数（倍频器选的是一次谐波，没有 ×2.8）。
  18 个剖面在 28 GHz 上 N = 2…19，调谐量 20 log10(f_in / f0) = −1.16…+1.34 dB。不到 1.5 × 时没有倍频器，整条按 (f_c/f0)² 缩放，与以前逐位相同。
- **调谐按频率平方缩放（assumed）**：本库只有 PLL 的曲线、没有 PLL 的模型；参考固定时带内噪声与振荡器噪声都随输出频率的平方走。
  所以调谐 × 倍频在曲线上的总量仍是 (f_c/f0)²——**对曲线，整数链与原来的连续缩放是同一件事**。真正新增的只有三样：
  1. 倍频器的白噪声底 `element.lo.multiplier_floor_dbchz`（−160 dBc/Hz，assumed：pll_simulator 自己的占位值，没有任何倍频器的测量）。
  2. PLL 曲线的终点从 f0/2 变成 min(f0, f_in)/2，其上只剩噪声底、不外推。18 个里只有 1.5 GHz 的 MDLL（737 MHz）落在 os 4 网格（±983 MHz）之内。
  3. N±1 次谐波泄漏：f_in 处一对相位调制边带，`element.lo.multiplier_harmonic_rejection_db`（40 dB，assumed）。f_in ≥ 1.47 GHz，os 4 的网格放不下，
     **不注入**；网格够宽（fs > 2 f_in）才注入，随 `element.lo.spurs` 开关，起始相位走自己的 `lo_harmonic` 流（PLL 杂散的相位不动）。
- **实测（numbers-move，很小）**：指纹 358 项动 25 项——18 个剖面的 `psd_28g` 与一次带剖面运行的 7 个值（ACLR1 −34.6078 → −34.6073、ACLR2 −43.5806 → −43.5767、
  EVM −28.25488 → −28.25476）。ex05：L@300M 动 ≤ 0.06 dB、DPD 后 ACLR1 ≤ 0.03 dB；ex07：≤ 0.02 dB。杂散表（电平、顺序、起始相位）一个不动。
- 曲线与杂散电平和 pll_simulator 的 `multiply_curve` / `multiply_spurs`（已 vendor）在 PLL 曲线范围内相差 < 1e-9 dB（`tests/test_lo_profiles.py`）。

### 杂散的频点，以及随包剖面已经落后于上游（ROADMAP B12）

小数分频 PLL 调到 f_in 后小数字变了，杂散的位置与电平会变；本库沿用剖面原来的频点。用 pll_simulator 实际重调 `sspll_frac_19p2m_4p806g` 到 28/6 GHz
（小数字 0.2503 → 0.0556），×6 后 1.067 MHz 处的杂散：

| pll_simulator | 原频点最大杂散 | 重调 ×6 后 1.067 MHz |
|---|---|---|
| bc64cb2（本库嵌套 pllsim 的 pin） | −51.9 dBc @ 23 kHz | −26.1 dBc |
| d13e8d3（其 #90 之后） | −121.2 dBc @ 23 kHz | −93.2 dBc |

差的 70 dB 是上游改正的：线性模型原来给 DTC 无条件留 1 % 的增益误差余量，而仿真的环路开着 LMS、没有这个误差（pll_simulator #90）。
改正后的模型下，重调引出的杂散可以忽略，所以**不需要**向上游要 28 GHz 的频率规划（原打算报回上游，没有开 issue）。
整数分频的 CPPLL / MDLL 调不到 28/N GHz（fout/fref 不是整数），这一点不变。

**更要紧的是本库自己的数据**：随包 18 个剖面是 pll_simulator 00e48a2 导出的，早于 #90。拿 d13e8d3 重新导出比对，7 个不一样（其余 11 个逐值相同）：

| 剖面 | L(f) 最大差 | 最大杂散 旧 → 新 |
|---|---|---|
| sspll_frac_19p2m_4p806g | 6.36 dB | −51.9 → −121.2 dBc |
| adpll_bb_100m_10g | 6.10 dB | −94.9 → −114.6 dBc |
| cppll_frac_38p4m_6g | 3.28 dB | −103.7 → −103.8 dBc |
| bench_dartizio23_adpllbb_500m_9p2515g | 2.25 dB | −92.6 → −93.2 dBc |
| bench_markulic16_sspll_frac_40m_10p25g | 1.90 dB | −52.0 → −124.1 dBc |
| spll_frac_52m_6p253g | 0.43 dB | −51.6 → −121.8 dBc（4 条 → 2 条） |
| bench_wu19_spll_frac_52m_6p253g | 0.27 dB | −65.6 → −118.2 dBc |

所以下面"杂散（ex07）"一节里"frac-N 的分数杂散换算到 28 GHz 后 −37…−43 dBc，EVM 多 0.25–0.54 dB"是按那 1 % 余量算出来的；按上游改正后的模型，
这些杂散低约 70 dB，结论很可能不再成立。ex05 用到的 `adpll_bb_100m_10g`、`cppll_frac_38p4m_6g`、Dartizio'23 的曲线也会动。**尚未重导出、尚未重跑**，
在那之前 ex07 的分数杂散结论与这三个剖面在 ex05 里的数要按"旧模型"读（ROADMAP B12）。

## 坑（LO 链）

- "换成整数倍频会动 LO 相关的数字"这个预期（原 B10）对曲线不成立：调谐 × 倍频 = 原来的缩放。
- 拿上游工具做证据前先看它的版本：我先用嵌套 pin（bc64cb2）量到重调后 −26.1 dBc，差点据此去上游开 issue；同一实验在上游 main 上是 −93.2 dBc，原因是上游已改正的 1 % 余量。
- 随包的数据文件有自己的 pin（剖面 00e48a2），不随 vendor 的代码 pin 走；上游改了模型，文件不会自己变。
- 倍频器噪声底与谐波抑制没有出处；−160 dBc/Hz 在这里几乎不可见（底要高过 PLL 远端 × N² 才显形，约 −134 dBc/Hz 量级），调到 −120 dBc/Hz 时 ACLR1 差 1 dB 以上。
- 谐波泄漏的一对边带是信号谱在 ±f_in 处的 −40 dBc 副本，不是单根谱线；按单个频点去量会量不到（测试里按带内功率量，−37.4 dB = 两个副本合计）。

## 杂散（ex07，B6）

> 注意（2026-12-16）：本节的分数杂散电平来自 pll_simulator 00e48a2 导出的剖面，含上游已撤回的 1 % DTC 增益误差余量；见上节与 ROADMAP B12。

- 剖面的 `spurs:` 走不了 PSD（polar_tx 按 PSD 抽随机幅度），改为链输出乘 exp(jφ_spur(t))；DPA 相位协变使它等价于 LO 相位加法（与加在驱动上差 < −40 dB，是 DTC 重量化）。
  峰值相位 a = 2·10^(dbc/20)·f_c/f0；起始相位来自 `lo_spurs` 流。
- frac-N 预设的分数杂散（23–62 kHz）换算到 28 GHz 后 −37…−43 dBc，EVM 多 0.25–0.54 dB（DPD 后 0.35–0.75，DPD 消不掉）；参考杂散 ≤ −83 dBc 看不见；
  ACLR1 一律不动（频偏 ≤ 13 MHz ≪ 400 MHz）。小角度估计 20 log10(rms) 功率相加，9 个剖面 rms 误差 0.11 dB；23 kHz 杂散在 67 µs 突发里只有 1.5 周期，突发内 rms 依赖起始相位。
- 64-QAM 8 % 目标下杂散无关紧要；追 −35 dB 这一档时 frac-N 的分数杂散是 0.5 dB 量级的项，DPD 和 per-tone 均衡都消不掉。

> 复核（2026-11-04，ex05 / ex07 全尺寸重跑）：拟合残差 0.25 dB、最小余量 4.8 dB（≥ 4.5）、杂散 −37…−43 dBc、EVM +0.25–0.54 dB（DPD 后 0.35–0.74）、估计误差 0.11 dB 均复现；Dartizio'23 原写 −35.2，现 −35.09。
