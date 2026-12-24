# array_tx

多单元阵列发射机的行为级仿真框架。每个阵列单元是一条 vendored [polar_tx](https://github.com/alexyudragonsword-collab/polar_tx) 链路；
本库加的是阵列这一层：互耦矩阵进链路、按真实带宽算的波束斜视、阵列级 DPD，以及只在远场（OTA）方向上读的 EVM / ACLR / 谱模板。
polar_tx 的姊妹库（polar_tx ROADMAP D：GUI 里不再加架构、不做接收机）。

状态：里程碑 1 完成——4 单元 λ/2 线阵、FR2 28 GHz / 400 MHz / 120 kHz、三种互耦来源、三种 DPD 方案、OTA 指标；
里程碑 2a——矩形面阵（`array.n_rows`，row-major 单元序）、任意方位切面扫描（`beam.plane_phi_deg`）、二维互耦邻域（x1 / x2 / y1 / y2 / d1）与无源性检查。
里程碑 2b——负载调制 PA（`element.pa.load_pull`，默认关）：每单元 DPA 在自己的总端口摆幅 |1+Γ_k| 上压缩，Γ_k 由互耦泄漏算出，定点迭代两轮；
含 Γ 的漏极效率、outphasing 分支源阻抗、输出回退、多扫描角 DPD 表，以及按扫描角的设计表。
当前结论见下面"结果速览"与 `cairn/` 主题笔记，过程与原始数字见 `cairn/LOG.md`，没做的见 `ROADMAP.md`。

## 快速开始

```bash
pip install -e ".[test,dev]"
python examples/ex00_single_element_equals_polartx.py   # sub-6、S=0、1 单元：与 polar_tx 逐位相同
python examples/ex03_scan_angle_x_dpd.py                # 扫描角 × DPD 方案的 OTA EVM / ACLR 表
pytest -q                                               # 229 项（页面测试无 Chromium 时跳过）
ARRAYTX_SMOKE=1 python examples/ex04_aclr_vs_direction.py   # 短突发（CI 用的尺寸）
```

每个示例先打印它用的相位调制引擎和采样网格，并写明哪些数为什么不能背书：response 是线性化引擎；rfdac 模型只有失配；outphasing 与 rfdac 的时钟也固定在 4 × FFT 速率（polar_tx 的 `nr_outphasing` / `nr_rfdac`），
rfdac 的免责是模型的限制、与网格无关，任何网格上都挂；
polar 与 outphasing 链的 dtc_openloop 时钟固定在 4 × FFT 速率，os < 16（每次更新 < 4 个网格点）时网格没收敛——ex22：os 4 的 ACLR 与模板偏保守（ACLR2 约 2.1 dB），
scalar EVM 偏乐观，per-tone EVM 已收敛。outphasing 的放行按用户 2026-12-24 的口径：ex22 Part D 噪声开的 84 项读数全在容差内；噪声关 + 每单元 DPD 的 4 项
（ACLR2 0.36、可见带模板 0.41 dB，容差 0.3）是 DPD 的拟合落点——同一预失真器搬过网格只差 ≤ 0.11 dB——不计，引擎行里照写。`sim.oversampling` ≥ 16 时 ACLR / EVM / 可见带模板不挂免责；全幅模板（时钟镜像未滤波）在任何网格上都挂。

**网格口径**：示例里三个拓扑的链一律在 os 16 的网格上跑（`examples/_common.py` 的 `STUDY_OS = 16`，只此一处；ex22 自己扫网格，ex00 是 polar_tx 的 sub-6 锚点，
不走它），本页与 `cairn/` 主题笔记里的数字都是 os 16 的。配置文件留在制式的 os 4（`sim.oversampling: 0`），GUI、测试和指纹也在 os 4：
直接加载配置跑出来的是 os 4 的数，比本页的 ACLR / 可见带模板保守、scalar EVM 乐观（差多少见下表"引擎与网格"一行），引擎行会写明这一点。

## 结果速览

FR2 28 GHz / 400 MHz、survey 形状的互耦（相邻 −16 dB，source: assumed——全文里没有够格的实测值，已读到的上界见 config 的 ref）、单元误差开、全尺寸、os 16 的网格。数字是主题笔记里的当前值，
每条可由括号里的示例复现。DTC 开环引擎是线性化的，杂散 / 互调只作趋势。

| 主题 | 结论 | 来源 |
|---|---|---|
| 互耦（线性泄漏） | 两种 DPD 分不开：互耦 0 → −10 dB，波束方向 ACLR 只动 0.03–0.06 dB | ex02，`coupling-model.md` |
| FR2 的底 | DPD 后 ACLR1 约 −46 dBc（−45.7…−45.9）= DPD 残余与噪声底的功率和；EVM 约 −28 dB 全部来自 LO 相噪与抖动 | ex03 / ex05，`fr2-floor-lo.md` |
| LO 杂散 | 随包剖面的杂散（最响 −84 dBc@28 GHz）不可见。合成探针（激励，不是任何 PLL 的数）：值 0.1 dB EVM 的电平 = EVM_off − 19.2 dB（无 DPD −49.0 dBc，DPD 后 −54.1 dBc）；频偏到一个信道间隔的杂散不动 EVM，ACLR1 = ACLR1_off ⊕ 电平；慢于突发的杂散与 LO 近端相噪按幅度相加，不是功率相加 | ex07，`fr2-floor-lo.md` |
| 斜视 | 相移器导向的 EVM 代价在 60° 从 n = 64 起可测：n = 64 / 128 为 +0.76 / +5.19 dB，功率相加的闭式预测低估 0.2–0.3 dB（os 16 上保持下垂与斜视按幅度相加，推断；os 4 上差 0.03 dB）；per-tone 均衡抹平 | ex06 / ex08，`squint-and-evm.md` |
| 负载调制 | 扫描角改变 \|1+Γ_k\|（4 × 1 边缘 0.84 → 1.26，0° → 60°）；0° 训练的 DPD 用到 60° 损失 2.4–2.5 dB；两种 DPD 在训练角度上仍只差 ≤ 0.09 dB | ex09 / ex10，`load-pull-proposal.md` |
| 效率（含 Γ） | 8 × 8 广播向 ACLR 变好，却多付 5.3 个效率点；内部单元比边缘低 2.6–6.2 点 | ex10 / ex13，`loaded-efficiency-proposal.md` |
| outphasing | 阵列负载只是每单元复增益（戴维南），动 ACLR ≤ 0.07 dB；分支源阻抗 ρ = 0.1 时 DPD 追回 9 dB | ex12，`outphasing-load-proposal.md` |
| DPD 表 | 一个 DPD 联合拟合多角度不行（+7.1 dB）；≤ 0.5 dB：4 × 1 在测过的网格里最少 9 张（7.5°），8 × 8 推荐 10 张（30° 以下 10°、以上 5°；os 16 上有一种 9 张网格也过，但它在 os 4 上 +1.10 dB，不推荐），系数按角度插值 | ex11 / ex14 / ex15，`scan-design.md` |
| 设计表 | 0–30° 不回退、45° 回退 1 dB、60° 回退 2 dB（CFR 6.5 dB；4 × 1 的 30° 是边缘格，EVM 差 0.02 dB，改用 CFR 7.5 dB）；按角度切换比全程用 60° 的设置在 0–15° 多约 9 个效率点（4 × 1 的 30° / 45° 多 4.8 / 4.1 点） | ex16，`scan-design.md` |
| 设计表的敏感度 | 互耦幅度影响最大（4 × 1 相邻 −13 dB 时 60° 要退 3 dB、效率 43.91 → 37.55 %；8 × 8 −14.5 dB 同样退 3 dB、43.21 → 37.86 %，−13 dB 在面阵上不无源），κ 其次（κ 0.5 卡的都是 EVM，且都在 0.1 dB 以内），设计目标几乎不改回退安排 | ex17，`scan-design.md` |
| 互耦相位 | 相邻互耦相位决定哪个扫描角难：180° 时 60° 要回退，0° 时反过来广播向要退（8 × 8 退 3 dB、效率 36.48 %）；8 × 8 的相邻互耦上限由 E / H 面之比定（0 dB −14.3 dB，−3 dB −13.0 dB） | ex18，`scan-design.md` |
| 相位未知的设计表 | 回退按实测 \|1+Γ\| 存、不按扫描角存：只在 180° 训练，没训练过的相位上 4 × 1 15/15、8 × 8 6/6 达标；按角度存只有 9/15、2/6 | ex19，`scan-design.md` |
| 每单元回退 | 每单元按自己的 \|1+Γ_k\| 退处处达标，但平均效率不高于整阵列一个回退（4 × 1 49.81 对 50.03 %，8 × 8 45.27 对 45.31 %） | ex20，`scan-design.md` |
| κ × 相位 | κ 0.5 时设计表再变一层；只在 κ 1 训练的 \|1+Γ\| 规则在 κ 0.5 下 15 点漏 1 点（边缘：EVM 差 0.02 dB）、多退 4 点：规则替代了互耦相位，没有替代 κ | ex21，`scan-design.md` |
| 引擎与网格 | FR2 链是开环 DTC（无 ADPLL），时钟固定在 4 × FFT 速率；os 4 的 ACLR 与可见带模板偏保守（ACLR2 2.1 dB、ACLR1 0.3–0.5 dB），scalar EVM 偏乐观至多 0.5 dB，per-tone EVM 收敛；os 16 除全幅模板外收敛。示例与本表都在 os 16 上，配置默认仍是 os 4 | ex22，`dtc-openloop-grid.md` |

## 工作台（GUI）

```bash
pip install -e ".[gui-test]"            # 页面测试要 playwright；只用 GUI 不需要
arraytx-gui --config configs/fr2_4el_survey.yaml   # 本地服务 + 浏览器应用窗口（关窗口即停）；--tab 开普通标签页；--no-browser 只服务
```

一份页面（`src/arraytx/webui/www`，HTML / CSS / JS，无外部库）由标准库 HTTP 宿主（`webhost.py`）提供，桌面开成应用窗口，
手机宽度（≤ 760 px）切成底部导航，和 polar_tx 2026-10 起的做法一样。页面只画：控件表由 `form_fields()` 生成（`guispec.py`，
一个控件 = 一个 YAML 键，出处标签可点开），计算全在 `guiutil.py` → `ArraySim`，每次运行是宿主起的一个子进程（队列、进度、取消）。
主视图是扫描角 × DPD 的 OTA 结果表，点一行驱动四张图（ACLR 随方向 + 方向图、波束频谱 + stylized 模板、扫描矩阵、星座）；
指标卡带 OTA 标签与对基线的差；导通口指标折叠在"诊断"条里，名字带 `conducted_`（铁律 2）；引擎行与免责声明常驻顶部；
"可复现"卡给 seed、配置 sha256、vendored pin 和等价的两行 Python。保存 YAML 时带引文的数字写成 `{value, source, ref}`，
GUI 里改过的 survey 数字自动降为 `assumed` 并注明。
"扫描研究"栏是 ex05 / ex06 / ex07 的通用形式：任选一个控件和一个取值列表（如 `array.n_elements` × `4, 8, 16, 32, 64, 128`、
`element.lo.clock_profile` × 几个 `bundled:` 剖面、`element.lo.spurs` × `false, true`），其余不变，指标随取值的曲线边跑边画；
"按"第二个控件分组（如 `beam.steering` × `phase, ttd`）就是 ex06 的两条线。
"回退规则"按钮是 ex19 第一部分：表单里的 `beam.scan_deg` 每个角 × 输入的回退（每单元 DPD），每个角达标的最少回退对平均 |1+Γ|
（负载牵引打开时），规则表在研究图下方；目标是输入的设计取值，标 assumed，数字全在 `guiutil.rule_report` 里算。最近 12 条结果存在浏览器 localStorage 里，刷新不丢（标 ↺）。
右上角 EN / 中 切换界面语言（控件说明来自配置字段的英文元数据，不翻译）。

**Android**：同一份页面的第三个宿主。`android/` 是 Chaquopy + WebView 的壳（照 polar_tx），`MainActivity.kt` 只做一件事：把页面的请求转给
`arraytx.appbridge.call(route, json)`，它和本地服务共用 `webhost.Api` 的分发，任务跑在线程后端（取消只能在行与行之间）。APK 用
`.github/workflows/android.yml` 手动触发构建（Python 3.10 / Chaquopy 15 / AGP 8.1，版本集与 polar_tx 一致）；本仓库的测试在没有 Android 的
机器上覆盖桥的全部路由（`tests/test_appbridge.py`）、壳的文本约束（`tests/test_android.py`）和页面走桥的路径（Playwright 注入 `window.host`）。
APK 在 CI 上构建过一次（2026-11-03：175 s，84.7 MB，arm64-v8a + x86_64），真机数字还没有。

## 一次仿真的数据流

```
standard（制式）→ 波形 x → CFR（公共）→ [DPD] → 导向（相移 | 真延时）
  → 单元 k 的 polar_tx 链路 → y_k（导通口，只做诊断）
  → apply_coupling：r_k = y_k + Σ_j S_kj(f)·y_j   （三种来源，同一条路径）
  → far_field(θ)：频域逐频点相位 → OTA EVM / ACLR / SEM（波束方向 + 旁瓣方向）
```

```python
from arraytx import ArraySim, load_config
sim = ArraySim(load_config("configs/fr2_4el_survey.yaml"))
r = sim.run(theta0_deg=30.0, scheme="array")      # none | per_element | array
print(r.info["engine_line"]); print(r.beam.row()); print(r.sidelobe.row())
```

## 配置（铁律 1：唯一真值）

`configs/fr2_4el_survey.yaml` 是默认配置，其它三个只改一个块：

| 文件 | 差别 |
|---|---|
| `fr2_4el_survey.yaml` | 默认：survey 互耦（相邻 −16 dB，相位随频率线性走） |
| `fr2_4el_analytic.yaml` | `coupling.source: analytic`（频率平坦） |
| `fr2_4el_touchstone.yaml` | `coupling.source: touchstone`，读由 analytic 写出的 `.s4p`（逐位相同） |
| `sub6_1el_anchor.yaml` | sub-6、1 单元、S = 0、单元误差关：与 polar_tx 逐位相同的回归锚 |

外部数字写成 `{value, source, ref}`；纯标量就是 `source: assumed`。`coupling.survey` 块里没有 ref 的数字加载时直接报错。
每个字段的单位 / 说明 / 取值在 `arraytx.config.form_fields()` 里声明（给以后的 GUI 用）。

## 示例

| 示例 | 看什么 |
|---|---|
| `ex00_single_element_equals_polartx` | 1 单元 = polar_tx `nr_dtc().run()` 逐位相同；OTA 与导通指标重合 |
| `ex01_coupling_sources` | analytic / survey / touchstone 同台；touchstone == analytic 逐位 |
| `ex02_coupling_strength_sweep` | 互耦从 0 扫到 −10 dB，三方案 OTA ACLR / EVM；S=0 时收敛 |
| `ex03_scan_angle_x_dpd` | 0 / 30 / 60° × 三方案，波束与旁瓣方向；带边斜视 vs 解析；导通诊断 |
| `ex04_aclr_vs_direction` | ACLR 随方向：非线性互调往哪辐射（方向图零点已标出） |
| `ex05_lo_profiles` | 共用 LO 换成 pll_simulator 导出的 18 个时钟剖面之一（随包提供，`bundled:<preset>`），EVM / ACLR 随 LO |
| `ex06_element_count_squint` | 单元数 4…128 × 0/30/60° × 相移 / 真延时：斜视从指向效应变成波束 EVM 的 n（闭式预测 vs 实测，per-tone 均衡抹平） |
| `ex07_lo_spurs` | 时钟剖面的离散杂散（参考 / 小数杂散）按载频换算后注入共用 LO：9 个带杂散剖面的 EVM / ACLR 关 / 开（随包剖面上全是 0）；合成杂散探针（电平 × 频偏）核三种估计式，给出值 0.1 dB 的电平 |
| `ex08_planar_array` | 8 × 8 面阵 vs 同单元数的 64 × 1 行阵：两个主平面与对角切面的波束宽、斜视代价、旁瓣，阵列 DPD 后失真往哪辐射，二维互耦矩阵 |
| `ex09_load_pull` | 负载调制：|1+Γ_k| 随扫描角与位置，三方案在训练角度上的差，0° 训练的 DPD 用到 60° 的损失，单元偏差带来的残余 |
| `ex10_grid_load_pull_backoff` | 8 × 8 上负载调制下的三方案与扫描角失配；60° 用输出回退 / CFR 深度追回 ACLR，按含 Γ 的阵列漏极效率标代价；8 × 8 每单元效率热图 |
| `ex11_multi_angle_dpd` | 负载调制下一个 DPD 怎么服务多个扫描角：重训 / 0° 训练 / 多角度联合拟合 / 30° 网格查表（取近邻、系数插值），在没训练过的 15°、45° 上比 |
| `ex12_outphasing_source_impedance` | outphasing 分支源阻抗 ρ × Chireix 电纳：单链 AM-AM 与 DPD 追回量；阵列负载只是复增益（戴维南），两种 DPD 与扫描角失配都不受影响 |
| `ex13_gamma_guard_sensitivity` | 负载牵引的 |Γ| 护栏会不会决定结论：截断比例，8 × 8 关键点在 gamma_max 0.5 / 0.8 / 1.0 下的 ACLR、效率与扫描角失配 |
| `ex14_dpd_table_step` | 扫描阵列要几张 DPD 表（原 ROADMAP B8，已结）：均匀 / 大角度加密网格 × 取近邻 / 按角度 / 按 sinθ / 按 |1+Γ| 插值，0–60° 每 2.5° 的最坏 ACLR 损失 |
| `ex15_grid_dpd_table` | 8 × 8 的 DPD 表步长：均匀 / 分段加密网格 × 按角度 / 阵列平均 |1+Γ| / 每单元 |1+Γ_k| 插值，0–60° 每 2.5° 的最坏 ACLR 损失 |
| `ex16_scan_design` | 扫描设计表：每个扫描角在 CFR × 输出回退上的 ACLR1-效率帕累托与设计选择，按角度切换对比全程用 60° 设置 |
| `ex17_design_sensitivity` | 设计表对假设的敏感度：相邻互耦 −13 / −16 / −20 dB、κ 0.5 / 1、设计目标各动一个，看每个扫描角的回退与效率怎么变（4 × 1 与 8 × 8） |
| `ex18_coupling_shape` | 互耦矩阵的哪一部分决定设计表：无源上限对 E / H 面 / 对角 / 相位，\|1+Γ\| 与回退安排对相邻互耦相位 |
| `ex19_phase_robust_design` | 相位未知时的设计表：回退按角度存 / 按 \|1+Γ\| 存 / 各相位最坏 / 先知，在没训练过的互耦相位上谁达标、效率多少 |
| `ex20_per_element_backoff` | 每单元回退：同一条 \|1+Γ\| 规则用到每个单元，与整阵列一个回退比达标、效率与波束功率 |
| `ex21_kappa_x_phase` | κ 1 / 0.5 × 互耦相位 180 / 90 / 0°（4 × 1）的设计表，与只在 κ 1 训练的规则是否还安全 |
| `ex22_oversampling_convergence` | 时钟固定在 4× 时，ex04 / ex07 下结论的工况在 os 4 / 8 / 16 / 32 上重跑：ACLR、EVM（scalar / per-tone）、模板（可见带 / 全幅）、杂散（随包剖面与合成探针）、噪声底是否收敛（ROADMAP B2） |
| `ex23_ila_round_criterion` | 联合 ILA 的 1–4 轮 × 每单元 / 阵列 × 负载牵引 × 波束 / 旁瓣 × 三个工况：固定 2 轮、NMSE keep-best、按频谱三种选轮判据各留哪一轮、各丢什么；种子 × 突发长度的稳健性（`cairn/ila-pass-choice.md`） |

## 模块

| 模块 | 职责 | 铁律 |
|---|---|---|
| `config.py` | YAML → 数据类树，provenance，表单字段声明 | 1 |
| `standards.py` | `fr2_nr400`（TS 38.101-2 出处，波形走 polar_tx `nr_waveform`）、`sub6_nr100`（polar_tx 原样） | — |
| `seeds.py` | `SeedSequence` 派生：每单元、每损伤独立流 | 5 |
| `element.py` / `lo.py` / `loadpull.py` | polar_tx 预设建链、固定 fs_scale、单元误差抽了再置零、共用 LO；负载牵引的 DPA 包装（不改 vendor）；`bundled:<preset>` 时钟剖面按 (f_c/f0)² 换算到载频，其 `spurs:` 表按 f_c/f0 换算成相位旋转注入（`element.lo.spurs`） | 5 |
| `geometry.py` / `beam.py` | 矩形面阵几何（一行 = 线阵，逐位相同）、扫描切面、相移 / 真延时导向、频域远场合成、斜视解析式 | 4 |
| `coupling.py` / `touchstone.py` | 三来源 → `CouplingMatrix` → 唯一的 `apply_coupling`；二维邻域类、远邻相位按电长度、无源性检查；.sNp 读写 | 3 |
| `metrics.py` | `ota_metrics`（验收）与 `conducted_metrics`（诊断） | 2 |
| `dpd.py` | none / per_element（导通口 ILA-GMP）/ array（远场 ILA-GMP） | — |
| `sim.py` / `report.py` | `ArraySim` 串联；引擎行与免责声明 | — |
| `guispec.py` / `guiutil.py` | GUI 契约（控件 = YAML 键、指标域、图）/ 报告（run / scan、绘图数据、可复现卡、YAML 往返） | 1, 2 |
| `webhost.py` / `appbridge.py` / `webui/www/` | `Api`（一份分发）+ 本地宿主（子进程队列、应用窗口）/ Android 桥（线程队列）/ 一份页面 | — |
| `tools/fingerprint.py` | 重构前后逐位比对 | 6 |
| `tools/vendor_check.py` | vendor 树对上游 pin 的漂移检查（`--strict`） | — |

## 规则

读 `AGENTS.md`（六条铁律）、`ROADMAP.md`（只写没做的）、`cairn/LOG.md`（数字原值与被推翻的判断）、`CONTRIBUTING.md`。
