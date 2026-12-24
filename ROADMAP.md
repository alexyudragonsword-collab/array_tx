# array_tx 路线图

只写没做的。做完的删掉，进 CHANGELOG。

## A. 被外部阻塞

### A1. 互耦 survey 典型值等全文核对 / 等实测 S 参数
`configs/*.yaml` 里 `coupling.survey` 的相邻耦合 −16 dB 现标 source: assumed（见 config 里 `ref`），全文核对见下（arXiv / JEES 已放行，PMC / MDPI 仍读不到）。
拿到实测 `.sNp` 就切 `coupling.source: touchstone`，不改任何别的抽取（铁律 5）。
2026-11-05 放行 arxiv.org / www.jees.kr 后读了全文：arXiv:2407.09944 与 JKIEES 2017 都没有互耦数字；全文里只有仿真、无去耦的上界
（JEES 2026 < −20 dB @ 0.47 λ，arXiv:2010.16049 −24 dB），www.mdpi.com 站点拒绝（403）。−16 dB 自 2026-11-06 起标 assumed（值不变，偏悲观）。
要的不只是幅度：ex18 表明相邻互耦**相位**决定哪一头难（180° 时 60° 要回退，0° 时 8 × 8 的广播向要退 3 dB），E / H 面之比决定 8 × 8 的无源上限
（0 dB −14.3 dB，−3 dB −13.0 dB）。所以要的是面阵的复数 S 参数（.sNp），至少相邻行内 / 行间各一个复数。

### A2. 负载调制：只有一阶电压模，没有实测 load-pull 表
`element.pa.load_pull` 已实现（`cairn/load-pull-proposal.md`），κ = 1 是 assumed。真实 PA 的压缩等高线在 Smith 圆图上不是圆（Γ 相位相关），
要更真得换 source: measured 的 load-pull 表替换 `loadpull.amam_loaded` 的映射。
效率已含 Γ（端口净功率，`cairn/loaded-efficiency-proposal.md`），但只有 SCPA 的开关损耗；导通损耗 |i|²R_on 随 |1−Γ|² 变，没有 R_on 的出处，没建。
outphasing 的效率仍是 polar_tx 的 Chireix 律，没接 Γ。
κ 还决定 |1+Γ| 规则能不能用：ex21 中只在 κ = 1 训练的规则在 κ = 0.5 时 15 点漏 1 点（|1+Γ| < 1 的角；边缘，EVM 差 0.02 dB）、多退 4 点，所以 κ 要先测，或按 κ 的范围取最坏来训练。

## B. 已知模型缺口

### B7. 面阵的互耦只有邻域类，没有单元方向图 / 极化
8 × 8 的 x1 / x2 / y1 / y2 / d1 五类邻居加上按电长度的相位，无源性只是"不违反"（泄漏增益 0.82），不是实测；E 面 / H 面耦合差异
（`c1y_rel_db`）、对角（`c_diag_rel_db`）都是 assumed。单元方向图仍是 isotropic / cos θ，没有极化。拿到面阵 .sNp 就切 touchstone（面阵往返已有逐位测试：端口按单元 row-major 序，k = ix + n_x·iy）。

### B9. 回退表按平均 |1+Γ| 存，偏保守
ex19：只在 180° 训练、按平均 |1+Γ| 取回退，没训练过的相位全部达标，但 8 × 8 比先知平均少 1.3 个效率点（外推与台阶边缘各多退 1 dB）；
8 × 8 上 |1+Γ| 0.81 / 0.87 也要退 1 dB 而 180° 的 0.74 不用——平均值盖住了边缘 / 内部单元之差。
ex20 试了每单元回退（`element.pa.backoff_per_element_db`，同一条按平均值训练的规则用到每个 |1+Γ_k|）：处处达标，但平均效率不高于整阵列一个回退
（4 × 1 49.81 对 50.03 %，8 × 8 45.27 对 45.31 %），波束功率 −0.54…+0.51 dB。没做：按每单元训练的规则（要搜每单元回退组合）、小于 1 dB 的回退台阶。

### B14. 倍频器的两个数是占位；杂散的频率规划不在剖面里
倍频器的噪声底与谐波抑制（`element.lo.multiplier_*`，−160 dBc/Hz / 40 dB）是 pll_simulator 的占位值，没有出处（source: assumed）；
整数分频的预设调不到 28/N GHz，本库只按曲线缩放；小数分频 PLL 重调后杂散的位置与电平会变，本库沿用剖面原来的频点。
要一个 28 GHz 倍频器的测量（噪声底、N±1 抑制）才能把这两个数换成 survey / measured。
杂散该多低已有判据可用（`cairn/fr2-floor-lo.md`"合成探针"：值 0.1 dB 的电平 = EVM_off − 19.2 dB；频偏到一个信道间隔时 ACLR1 = ACLR1_off ⊕ 电平）。

### B15. os 16 网格上两处只有推断或没查（B2 留下的）
示例与文档的数已在 os 16 上（`examples/_common.STUDY_OS`）；配置、GUI、测试、指纹按设计留在 os 4（偏保守，`cairn/architecture-invariants.md`）。没查清的：
保持下垂与斜视"按幅度相加"是估算（三个点对上 ≤ 0.07 dB），没有关掉保持或只读更新时刻的 os 16 对照运行；ex06 的预测仍是功率相加，
在 os 16 上低估 0.06–0.30 dB（`cairn/squint-and-evm.md`）。带抽头的 9 阶 GMP 在 os 16 − os 4 上出了预登记的带
（ACLR1 −0.81 / −1.17 dB、ACLR2 −2.56 / −2.53 dB），原因没查（`cairn/fr2-floor-lo.md`）；默认是无记忆，示例不走这个分支。

### B16. 随包 18 个时钟剖面落后于 pll_simulator 现在的导出（数据 pin d13e8d3；numbers-move，等用户定）
2026-12-24 在 59c3adf（= 上游 main 的导出）上重导出：14 个变、4 个不变。三处来源：滤波电阻噪声（其 #95，≤ 0.24 dB）、振荡器对控制电压积分
（其 #99，两个 sspll_19p2m 的 L(f) −1.3…+3.7 dB）、ADPLL 的 `analyze()` 改给连续时间输出（其 #104，两个 stock ADPLL 在 100–400 MHz −30…−35 dB，
1 kHz–200 MHz 的相位方差 −3.0 / −5.3 dB）。逐提交的表在 `cairn/fr2-floor-lo.md` 文末。要做的：重导出 18 个文件、换数据 pin 三处、
先写预期再录指纹（上次 B12 是 46 / 358）、重跑 ex05 / ex07（全尺寸，os 16）并改写 `fr2-floor-lo.md` 与 README 里 LO 的数。

### B3. rfdac 拓扑：能跑 FR2，DPD 能跑但没有东西可校；outphasing 的 ρ 没有出处
rfdac 按 FR2 的载频和 LO 建链并有测试（`tests/test_element.py::test_other_topologies_run_at_fr2`）；polar_tx@008cc90 起 `CartesianTX` 读 `fs_scale_fixed`，
满刻度钉住、DPD 能跑，但 polar_tx 的 RF-DAC 模型只有失配没有压缩，无可校之处。要给它加压缩模型（属 polar_tx）。
outphasing 已有分支源阻抗 ρ × Chireix 电纳的 AM-AM（`cairn/outphasing-load-proposal.md`，ex12），DPD 在 ρ = 0.1 时追回 9 dB；
但 ρ 是 assumed，没有 28 GHz 分支 R_on / Z0 的出处。非线性源阻抗（R_on 随电流）没建，那是负载能够到 outphasing 非线性的唯一一阶路径。

## C. 工程维护

### C1. Android APK 没有真机数字
APK 在 CI 上构建过一次（2026-11-03，84.7 MB，两个 ABI），桥与页面在没有 Android 的机器上测过；真机上的首次导入时间、128 单元的内存、
线程后端下一次 run 的耗时都没有数字。页面的"打开 / 保存"在手机上只按默认路径走（prompt 被 WebChromeClient 按默认值确认），没有文件选择器。

## D. 明确不做

- 接收机、MIMO 预编码、信道模型：TX 损伤库，指标止于远场。
- 天线电磁仿真：互耦矩阵是输入。
- 替代认证测试：OTA 限值只做趋势比较。
- 载波聚合、多波束、FR2 以外的毫米波频段。

## E. 报回上游（以上游 issue 跟踪）

### E2. polar_tx：outphasing / RF-DAC 在 NR 计划上没有 4× 时钟 → [polar_tx#22 的回复](https://github.com/alexyudragonsword-collab/polar_tx/issues/22)
polar_tx 80a5594（其 #30）让 `wifi_outphasing` / `wifi_rfdac` 默认 4× 时钟，但时钟按 WiFi 计划定（bw × 4）；本库在 NR FFT 网格上用它们，
每次更新 1.2288 个网格点，链拒绝运行（只用 polar_tx 也能复现：两者跑 `nr_waveform(100e6, 30e3, …)` 在 48b7f41 上正常、在 80a5594 上报错）。
本库暂让它们的时钟随网格（`update_oversampling=None`，逐位同旧行为），已在 polar_tx#22 上回复问题与复现，NR 上怎么支持由 polar_tx 定。
2026-12-23 对方在 array_tx#17 里写明：#31–#39 没有碰这一条，bc18640 上行为与 80a5594 相同，怎么支持还没定，定了在 polar_tx#22 回复。
之后：按对方的结论决定这两个拓扑要不要跟 4× 时钟（会动 os > 4 的数，需要像 ex22 那样核收敛），做完把 E2 删掉、写进 CHANGELOG。
