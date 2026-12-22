---
type: project_topic
status: active
summary: FR2 链的数字随采样网格收不收敛——DTC / DPA 时钟固定在 4×（1966.08 MHz），网格更细只多出保持的下垂与镜像（读法 P）；os 4 的 ACLR 与可见带模板偏保守（ACLR2 约 2.1 dB）、scalar EVM 偏乐观至多 0.5 dB、per-tone EVM 已收敛；os 16 除全幅模板外全部收敛
tags: [engine, oversampling, clock, aclr, mask, spurs, dpd, validity]
contains: [decision, lesson, pitfall]
created: 2026-11-13
updated: 2026-12-21
related: [fr2-floor-lo.md, architecture-invariants.md]
authoring_mode: ai_generated
---
# dtc_openloop 的数字随网格收敛吗

## 问题怎么来的

ROADMAP B2 原来写"event 引擎在 FR2 不可用，所以 FR2 只能用线性化引擎，杂散 / 互调结论不能背书"。两半都不成立：
polar_tx B1 的根因是 TDC 量程，不是相位推进（polar_tx `cairn/adpll-event-engine.md`：127 ps 对 513 ps，LTE-20 event EVM −14.7 → −44.5 dB）；
本库 FR2 链里没有 ADPLL（nr_dtc(bw > 100 MHz) → wifi_dtc → `DTCPhaseModulator`）。event / response 都要 fs_bb ≤ fref 且整数比，
ACLR1 要 os ≥ 3、ACLR2 要 os ≥ 4，即 fref ≥ 1.47 / 1.97 GHz。

dtc_openloop 逐个更新施加量化（含一阶误差反馈）、增益误差、INL、DPA 的 AM-AM / AM-PM；它不是线性化的。

## 两种读法

- **读法 T**（2026-11-13 的第一次 ex22）：DTC / DPA 的更新时钟随网格走。os 16 是一颗时钟快 4 倍的芯片，不是同一颗芯片读得更细；
  量化噪声摊到的带宽随 os 变，所以这种比较永远"收敛"不到同一个东西（polar_tx：默认 DPA 下 os 32 − os 16 为 −1.1…−3.7 dB）。
- **读法 P**（polar_tx 0e7b7ac 起，本库 2026-11-16 跟进）：时钟是硬件的，4 × FFT 速率（FR2 1966.08 MHz，`Standard.update_oversampling`）；
  网格比时钟细时每次更新保持 os / 4 个网格点。只有网格在变，os → ∞ 是同一颗芯片的连续时间输出。

本库在 P 下的分工（`arraytx.clock`）：数字的在时钟上——波形（polar_tx `burst_on_grid`：在时钟上生成、插值到网格、更新时刻的样本逐位还原）、
CFR、DPD（GMP 在更新时刻的样本上算，观测经理想抗混叠接收机降到时钟，`to_clock`），以及 polar_tx 链内的极坐标拆分、量化、DPA 编码；
模拟的在网格上——保持后的输出与镜像、导向与真延时、单元的模拟误差、互耦、远场、指标。负载牵引的 Γ 在网格上算，DPA 取更新时刻的值。
os 4 时这一切都是恒等，指纹逐位不变。outphasing / rfdac 的时钟仍随网格（os > 4 = 更快的芯片）。
> 更正 2026-12-13：原来写的理由"polar_tx 里没有给它们分开时钟"从 polar_tx 80a5594（其 #30，ROADMAP B8）起不成立——它们的预设也默认 4× 时钟了。
> 本库仍让它们随网格，理由换成：这两个预设按 WiFi 计划定时钟（bw × 4，FR2 1.6 GHz），本库喂的是 NR FFT 网格上的突发（os 4 时 1966.08 MS/s），
> 每次更新 1.2288 个网格点不是整数，链直接拒绝（连 os 4 也跑不起来）。所以 `element.py` 显式传 `update_oversampling=None`，与 80a5594 之前逐位相同。
> polar_tx 的 `nr_dtc` 按 FFT 网格设时钟，极坐标链不受影响；outphasing / RF-DAC 在 NR 计划上的 4× 时钟报回上游（ROADMAP E2）。

## 做法（ex22，读法 P）

`sim.oversampling` 4 / 8 / 16 / 32（每次更新 1 / 2 / 4 / 8 个网格点）。事先写进示例的容差：ACLR 与模板 0.3 dB、EVM 0.1 dB；
os 4 对 os 16 判"os 4 收敛"，os 32 对 os 16 判"os 16 收敛"。比第一次多读三项（与 polar_tx ex22 相同）：per-tone EVM（保持的下垂是线性的带内响应，
per-tone 均衡能去掉、scalar 不能）；模板带外裕量分两种——可见带（时钟奈奎斯特以内，= os 4 看到的范围）与全幅（整个网格，时钟镜像在里面）。
ACLR 与模板的 FFT 长度随保持倍数放大（`metrics.NFFT × hold`），分辨率带宽在每个网格上相同。

## 数字（4 × 1，30°，8 符号，噪声关；survey 与 analytic 六个工况，570.6 s）

| 读数 | os 4 − os 16 | os 32 − os 16 | 判定 |
|---|---|---|---|
| ACLR1 | +0.32…+0.49（偏保守） | −0.04…−0.02 | os 4 ✗，os 16 ✓ |
| ACLR2 | +2.11…+2.16（偏保守） | −0.15…−0.08 | os 4 ✗，os 16 ✓ |
| EVM（scalar） | −0.48…−0.09（偏乐观，DPD 工况大） | +0.01…+0.05 | os 4 2/6，os 16 ✓ |
| EVM（per-tone） | −0.04…−0.01 | +0.00…+0.01 | os 4 ✓ |
| 模板（可见带） | −0.59…−0.44（偏保守） | −0.11…+0.08 | os 4 ✗，os 16 ✓ |
| 模板（全幅） | os 4 看不到镜像（+20…+28） | +0.56 | os 16 ✗ |
| 旁瓣 ACLR1 | +0.32…+0.60 | −0.04…+0.00 | os 4 ✗，os 16 ✓ |
| 最差亮方向 ACLR1 | +0.32…+0.47 | −0.03…−0.02 | os 4 ✗，os 16 ✓ |

原值（survey，os 4 / 8 / 16 / 32）：无 DPD ACLR1 −37.98 / −38.23 / −38.29 / −38.31，ACLR2 −60.31 / −62.06 / −62.47 / −62.57；
每单元 DPD ACLR1 −47.04 / −47.43 / −47.53 / −47.55，ACLR2 −52.03 / −53.75 / −54.15 / −54.23，scalar EVM −37.11 / −36.81 / −36.65 / −36.61，
per-tone EVM −37.89 / −37.87 / −37.85 / −37.85；全幅模板带外裕量（无 DPD）−5.71（os 4 只看到可见带）/ −28.20 / −25.79 / −25.23 dB。

- **os 4 的 ACLR 与模板偏保守**：os 4 读出来的失真比收敛值多，所以 os 4 上"达标"的结论在收敛网格上仍达标；反过来不成立。
- **scalar EVM 偏乐观**：os 4 看不到保持的下垂（1966 MHz 时钟、±200 MHz 信道，带边约 −0.13 dB），DPD 后底更低，下垂占比更大，差到 0.48 dB。
- **全幅模板**：首个时钟镜像在 1966 ± 190 MHz（未滤波；保持的 sinc 在 f_clock 处为零，镜像带边约 −19.5 / −21 dB，±f_clock 两个镜像合计约 −22 dB），
  stylized 模板在全幅上差 25 dB 以上；os 16 → 32 动 0.56 dB
  （离散保持逼近连续保持，polar_tx 量的是 0.55 dB）。本库没有输出滤波器模型，这个读数不是一台 TX 的读数。
- **杂散（ex07 的三张最响的表）**：ΔEVM os 4 − os 16 ≤ 0.01 dB，ΔACLR1 ≤ 0.02 dB。
  > 更正（2026-12-16，原 ROADMAP B12）：这是在旧导出剖面（pll_simulator 00e48a2）的 −37…−43 dBc 小数杂散上量的（ΔEVM +0.24…+0.74 dB，三个网格上一致）。
  > 随包剖面按 d13e8d3 重导出后最响的表是 −84 dBc，三张表、两种方案、os 4 / 8 / 16 的 ΔEVM 全是 0.00 dB（ΔACLR1 |·| ≤ 0.01）——没有东西可收敛，
  > ex22 Part B 现在打印 NOT A TEST。上面的 ≤ 0.02 dB 是对注入路径在那组电平上的测量，仍然有效，但已不能从随包剖面复现。
- **杂散（合成探针，ex22 Part B2，2026-12-21）**：Dartizio'23 曲线 + 一条 −40 dBc@28 GHz 的杂散（激励，不是 PLL 的数），23.04 kHz / 10 MHz / 400 MHz，os 4 / 8 / 16。
  按预登记的量（ΔEVM、ΔACLR1 的 dB 值，容差 0.1 / 0.3 dB 对 os 16）：6 个工况 5 个收敛，**"10 MHz、阵列 DPD"不收敛**（ΔEVM +2.21 / +2.13 / +2.09，os 4 − os 16 = 0.12 dB；
  23 kHz 阵列 DPD +1.79 / +1.72 / +1.69，差 0.10，贴着容差）。我预期的"每个网格上相同"对 dB 增量不成立。
  原因不在杂散：dB 增量 = 杂散自身的功率项 ⊕ 杂散关时的读数，而后者在 os 4 上本来就没收敛（scalar EVM 偏乐观：阵列 DPD 的 EVM_off −35.17 / −34.97 / −34.87）。
  把杂散自身那一项单独减出来（on ⊖ off）：10 MHz 无 DPD −37.153 / −37.149 / −37.150，阵列 DPD −36.955 / −36.955 / −36.959——三个网格差 ≤ 0.004 dB。
  全部 6 个取得出的项（变化 ≥ 0.05 dB 的上升：23 kHz 与 10 MHz 的 EVM 项各两种方案、400 MHz 的 ACLR1 项两种方案）os 4 − os 16 最多差 0.004 dB。
  所以：**杂散的功率代价与网格无关；用 dB 增量说话时，os 4 上会因为底偏乐观而多报至多约 0.1 dB**。ACLR1 同理、方向相反：400 MHz 的 ΔACLR1 +1.82 / +1.89 / +1.91
  （os 4 的 ACLR1_off 偏保守，增量少报 0.09 dB）。"杂散自身那一项"的对照表是看到第一次结果之后加的，不在预登记里。
- **噪声底收敛了**：EVM −26.40 / −26.37 / −26.36 / −26.35，ACLR2 −50.52 / −51.41 / −51.62 / −51.66（无 DPD）。抖动按更新抽（它定时的是一个边沿），
  LO 在网格上（时钟奈奎斯特以下逐频点沿用，以上新抽）。读法 T 下这一行是 −26.40 / −26.04 / −25.75，是噪声模型随网格变，不是物理。
- 与 polar_tx 读法 P 的单链结论同向同量级：ACLR1 偏保守 0.3–1.0、NR ACLR2 1.8–2.4、可见带模板 0.5–2.9、scalar EVM 偏乐观至多 2.6、per-tone 收敛。

## 历史：读法 T 的第一次 ex22（2026-11-13）

survey，无 DPD ACLR1 −37.98 / −37.93 / −38.04，ACLR2 −60.31 / −63.47 / −65.04；每单元 DPD ACLR1 −47.04 / −46.78 / −47.50（os 32 −47.48）；
当时判"os 4 不收敛、os 16 收敛（与 os 32 差 ≤ 0.04 dB）"。os 4 的数两种读法逐位相同（os 4 时钟 = 网格）；os 8 以上 T 换的是芯片，
os 16 收敛只说明这颗更快的芯片自身稳定，不说明 os 4 的芯片读准了。引擎行原来的"os ≥ 16 不挂免责"按 T 立的，按 P 重写见下面"决定"。

## 决定

- 本库跟进读法 P（用户 2026-11-16 选"全面跟进时钟 4×"）：`sim.oversampling` 必须是 4 的倍数；示例默认网格仍是 os 4。
- 引擎行按 P 收紧（`report.disclaimer_for(mode, topology, hold)`，2026-11-16）：polar 链、每次更新 ≥ 4 个网格点（`CONVERGED_HOLD`，与 polar_tx
  `grid.CONVERGED_HOLD` 相同、有测试）时 ACLR、scalar / per-tone EVM、可见带模板不挂免责，引擎行写"网格已收敛"；全幅模板在任何网格上都挂
  （镜像未滤波，os 16 → 32 还动 0.56 dB）。hold < 4 的免责写明方向：ACLR / 模板偏保守可作上界、scalar EVM 偏乐观、per-tone EVM 已收敛。
  outphasing（时钟随网格）任何网格都挂"时钟随网格"；response、rfdac 照旧。用户选项原写"scalar EVM 照旧挂"：实测 os 16 时 scalar EVM
  与 os 32 差 ≤ 0.05 dB（polar_tx 的 grid 也在 hold ≥ 4 时放行两种 EVM），按实测只在 os < 16 挂。
- 守护：`tests/test_metrics.py::test_disclaimer_follows_the_engine_and_the_grid`（去掉 response 的免责、或把阈值降到 2，都变红，已实测）。
- 守护：`tests/test_clock.py`——每个网格上链读到的样本逐位相同；无 DPD、噪声关时 os 8 的远场经 `to_clock` 等于 os 4 的远场乘保持的带内响应
  （单元输出 1e-12；过互耦后 1e-6，见"坑"）；DPD 在时钟上；负载取更新时刻；outphasing 时钟随网格；网格必须容下整数次更新。

## 坑

- polar_tx 的 `wifi_outphasing` / `wifi_rfdac` 按 WiFi 计划定时钟（bw × update_oversampling），本库的 NR 突发在 FFT 网格上（fft × scs × os）：
  两者之比 491.52 / 400 = 1.2288（sub-6 是 122.88 / 100，同样 1.2288），不是整数，80a5594 起的链会拒绝。用它们时要么 `update_oversampling=None`，
  要么按 FFT 网格自己设 `f_clock`（`nr_dtc` 对极坐标链就是这么做的）。

- "fs ≥ 4.9 BW 才能测 ACLR2" 是能测的下限，不是测准的条件。
- 网格变细时 Welch 段长要跟着放大（`metrics.NFFT × hold`），否则分辨率带宽变宽、信道边缘抹进邻道（polar_tx：WiFi 80 MHz 仅此一项差 4 dB）。
- "亮方向"要按时钟奈奎斯特以内的功率判（`power_vs_direction_db(e, wf)`）：镜像在 f0 + k·f_clock，波束指向不同，会把信号不亮的方向点亮
  （第一次全量 ex22：最差亮方向 ACLR1 os 32 − os 16 因此 +1.32 dB，改后 −0.03）。
- 模板读带外裕量（`oob_margin_db`）：`worst_margin_db` 含带内参考，带外过了以后被钉在 0，看不出收敛。
- 时钟的奈奎斯特频点在 os 4 上是一个点，在细网格上是 ±fs4/2 两个点；分数延时、随频率变的互耦在两点上各乘各的，比较时去掉这一点。
- survey / analytic 互耦在 f0 ± fs/2 上取 257 个点再线性插值：网格越宽取点越稀，带内插值误差约 1e-7（与时钟无关）。
- 带噪声比较不同网格时，先确认噪声模型本身不随网格变（读法 P 下已不变）；判断杂散 / 互调是否收敛仍用噪声关的确定性运行。
