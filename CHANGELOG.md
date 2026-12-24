# 变更日志

按里程碑记录做了什么、为什么。没做的在 `ROADMAP.md`。

## 未发布 / Unreleased

### outphasing 的引擎行放行：os ≥ 16 时不再挂网格免责（用户 2026-12-24 的口径；指纹不动）（2026-12-24）

- 为什么：用户看过 ex22 Part D 的结果后定——出容差的 4 项读数（outphasing ρ 0、噪声关、每单元 DPD：ACLR2 0.35 / 0.36、可见带模板 0.40 / 0.41 dB）不算进判据，
  outphasing 按 polar 链的规则放行。此前"168 项全过才放行"的判据和它没过的记录保留。
- 生效的判据两条，量之前写下（c3052b9）：
  - (a) 噪声开的 outphasing 读数全在容差内：84 / 84，os 32 − os 16 最大 0.20 dB。
  - (b) 出界的工况在同一个预失真器下收敛：os 16 的每单元预失真器搬到 os 32，survey −0.032 / −0.109 / +0.078 / +0.093 dB、
    analytic −0.032 / −0.109 / +0.084 / +0.093 dB（ACLR1 / ACLR2 / EVM / 可见带模板），8 / 8 在容差内。analytic 是这次补量的。
- 改了什么：
  - `report.disclaimer_for`：outphasing 的 dtc_openloop 在每次更新 ≥ 4 个网格点时返回 None；引擎行打 `CONVERGED_NOTES["outphasing"]`，写明依据和不计的那 4 项。
  - os < 16 时 outphasing 挂它自己的未收敛免责（数字取自 Part D）；没被 ex22 扫过的拓扑的 dtc_openloop 永不放行；RF-DAC、全幅模板照旧免责。
  - ex22：Part D2 对两种互耦都做，并打印 (a)、(b) 和结论。
  - AGENTS.md 硬规矩的括号、README、`cairn/dtc-openloop-grid.md`（"outphasing 放行"一节，含这次放行不靠什么）、ROADMAP（"E2 余项"做完，整节删）。
- 贴边的一项：(b) 的 EVM +0.078 / +0.084 dB 对 0.1 dB 的容差；与无 DPD 的 EVM 步长相同，不是 DPD 带来的。
- 没做的：别的扫描角（只有 30°）。
- 检查：pytest 239 passed（带 `ARRAYTX_CHROMIUM`，无 skip）；ruff 通过；`vendor_check --strict` 无漂移；指纹 628 项逐位相同；
  ex22 全量重跑（949 s）里 Part A / B / B2 / C / D 与上一次逐字符相同。
- break-check（工作树的临时副本，各自单独做）：没被扫过的拓扑当成 polar 放行 → `test_disclaimer_follows_the_engine_and_the_grid` 变红；
  outphasing 放行后借用 polar 的收敛说明 → 同一个测试变红。

### E2 余项 2：ex12 全部与 ex13 的 outphasing 行搬到 os 16（numbers-move：指纹 628 项动 0 项，示例输出动）（2026-12-24）

- 为什么：这些行原来留在 os 4 是因为 outphasing 的时钟随网格；时钟钉在 4× 之后理由没了，用户 2026-12-24 定搬到示例统一的 os 16。
- 改了什么：`examples/_common.study_config` 不再按拓扑区分（去掉 `topology` 参数），ex12 改经它加载配置，ex13 少传一个参数。`src/`、配置、测试没有改动。
- 预期先写（e90de38），全部成立。ex12（os 4 → os 16，全尺寸）：
  - 单单元 ACLR1 每格好 0.40–0.52 dB（ρ 0.1：−32.35 / −41.42 → −32.75 / −41.89 dBc，无 DPD / DPD），DPD 追回量 9.07 → 9.14 dB；EVM 差 0.03–0.06 dB。
  - 4 × 1：阵列 − 每单元 +0.090 / +0.078 / −0.032 → +0.089 / +0.111 / −0.028 dB；0° → 60° 损失 +0.002 / −0.019 → −0.003 / −0.021 dB。
  - 负载牵引对波束 / 旁瓣功率的改变九格相同到两位小数。
  - `|Γ| max` 变大：0.37 / 0.27 / 0.49 → 0.41 / 0.41 / 0.75（逐样本的最大值，事先标了没把握）。
- ex13 Part 1 的 outphasing 三行：截断比例 0.00 / 0.00 / 0.00 → 0.00 / 0.00 / 0.03 %；polar 三行逐字符相同。
- 四条预测（`outphasing-load-proposal.md`）的结论都不变；README 结果表那一行的两个数仍成立。ex12 打印的 polar 对照数换成同一网格上的 +2.52 / +2.41 dB。
- 没做的：ex13 Part 2（8 × 8 polar，几个小时）没有重跑——这次改动不碰 polar 的网格。
- 检查：pytest 239 passed（238 + 新加的 `test_the_examples_grid_is_one_value_for_every_topology`；带 `ARRAYTX_CHROMIUM`，无 skip）；ruff 通过；
  `vendor_check --strict` 无漂移；指纹 628 项逐位相同。
- break-check（工作树的临时副本）：让 ex12 重新直接 `load_config` → 新测试变红。

### E2 余项 1：ex22 Part D 补到 36 个工况；判据没过，outphasing 的免责没有放行（指纹不动）（2026-12-24）

- 为什么：用户 2026-12-24 定——在 Part D 补 analytic 互耦、每单元 DPD、ρ = 0.1 带阵列负载的 outphasing，**全部**在容差内才让 outphasing 按 polar 链的规则放行；
  RF-DAC 保持免责（模型只有失配，与网格无关）。判据与预期写在跑之前（bfe2203）。
- 结果：outphasing 24 个工况 × 7 个读数，os 32 − os 16 在容差内的 **164 / 168**。出界 4 项同属一类（ρ = 0、噪声关、每单元 DPD，两种互耦）：
  ACLR2 −0.35 / −0.36 dB、可见带模板 +0.40 / +0.41 dB，容差 0.3。**所以没有放行**，`disclaimer_for` 的行为不变。
- 预期错了一处："ρ = 0 的工况全过"；事先没把握的 ρ = 0.1 + 负载 12 个工况反而全过；RF-DAC 12 个工况全过。
- 那 4 项是什么（Part D2，结果出来后加的）：同一个预失真器搬到 os 16 / 32 / 64，读数逐级只变 ≤ 0.11、≤ 0.03 dB——链收敛；每个网格各自重训则来回晃
  0.2–0.4 dB——晃的是 DPD 在 −61 dBc 量化残差上的拟合落点。噪声开时同工况在容差内。
- 改了什么：`examples/ex22` Part D 扩到 36 个工况（带断点）、新增 Part D2；`report.DISCLAIMERS` 两条只换理由（outphasing：4 / 168 出容差、未放行；
  rfdac：模型的限制、与网格无关）；`AGENTS.md` 硬规矩括号、README、`cairn/dtc-openloop-grid.md` 同步。`src/` 里除这两段文字外没有改动。
- 留给用户的口径：这 4 项（噪声关 + 每单元 DPD 的拟合落点）算不算进放行的判据。ROADMAP"E2 余项"。
- 检查：pytest 238 passed（带 `ARRAYTX_CHROMIUM`，无 skip）；ruff 通过；`vendor_check --strict` 无漂移；指纹 628 项与 PR #21 的记录逐位相同；
  带 Part D2 的 ex22 重跑（Part D 取断点）里 Part A / B / B2 / C / D 与前一次逐字符相同。
- break-check（工作树的临时副本）：让 outphasing 的免责在 hold ≥ 4 时放行（即判据过了才会做的那一行改动）→ `test_disclaimer_follows_the_engine_and_the_grid` 变红。

### E2：outphasing / RF-DAC 换到 polar_tx 的 `nr_outphasing` / `nr_rfdac`，时钟钉在 4×（numbers-move：原指纹 358 项动 0 项；os > 4 的数动）（2026-12-24）

- 为什么：这两条链原来只能让时钟随网格（polar_tx 的 WiFi 计划预设时钟 bw × 4，不是 NR FFT 网格的整数分之一），细网格等于更快的芯片，
  没有"收敛"可言，引擎行因此一律挂"不能背书"。上游在其 #41 给了建在 `nr_dtc` 上的 NR 预设（pin 4b9c079 已带进来），三个拓扑现在一份计划、一份 FR2 LO、一个 4× 时钟。
- 改了什么：`element.py` 调 `nr_outphasing` / `nr_rfdac`，关键字来自 `Standard.preset_kwargs`（`nr_dtc` 一直在用的那一套）；删 `fr2_lo_like_polartx`
  （`nr_dtc` 自己建的 FR2 LO 逐参数相同）；`Standard.clock_hold` / `make_waveform` 去掉 `tied=`。outphasing 的合路器在保持之后，阵列负载在**网格上**给它
  （polar DPA 仍取更新时刻）——这是新测试抓出来的：hold = 2 时负载长度只有支路的一半。
- 预期先写（a871d2b），三条都成立：
  1. os 4 逐位不变：原指纹 358 项逐位相同；ex12 全部、ex13 的 outphasing 行逐字符相同（只有引擎行措辞不同）。
  2. os 16（噪声开、无 DPD、30°、8 符号）ACLR1：outphasing −52.96（随网格）→ −48.02 dBc，RF-DAC −56.64 → −53.19 dBc（预期差 3–6 / 2–5 dB）。
  3. 钉住后 os 32 对 os 16（ex22 新增 Part D，两个拓扑各 4 个工况，容差沿用 Part A）：ACLR1 ≤ 0.03、ACLR2 ≤ 0.11、scalar EVM ≤ 0.08、per-tone EVM ≤ 0.01、
     可见带模板 ≤ 0.16 dB，全部在容差内；全幅模板 +0.56 dB 不收敛（与 polar 链同）。os 4 对 os 16：ACLR1 保守 0.42–0.70、ACLR2 保守 1.75–2.46 dB。
- 预期之外量到的：os 4 的偏差比 polar 链大（scalar EVM 乐观到 0.82 dB 对 0.48，outphasing 可见带模板保守到 2.56 dB 对 0.59）——这两条链的底更低；
  per-tone EVM 在 4 符号突发上 os 4 − os 16 = −0.26 dB（8 符号 −0.05），"os 4 已收敛"对这两个拓扑只在 ≥ 8 符号成立。
- 指纹：原来没有非 polar 的场景，加了 7 个（5 个 os 4、2 个 os 8），358 → 628 项。同一份工具跑旧、新代码：os 4 的 5 个场景逐位相同，os 8 的 2 个动 52 项、多 6 项。
- **没有定的（口径，等用户）**：引擎行对这两个拓扑仍标"不能背书"，只把理由从"时钟随网格"换成现在的事实；ex12 / ex13 的 outphasing 行仍在 os 4。
- 检查：pytest 238 passed（原 229 + 时钟测试参数化到三个拓扑的 9 个；带 `ARRAYTX_CHROMIUM`，无 skip）；ruff 通过；`vendor_check --strict` 92 个文件无漂移；
  指纹 628 项连录两次逐位相同，其中原有 358 项与 PR #20 的记录逐位相同。
- break-check（在工作树的临时副本里做）：给这两个拓扑重新传 `update_oversampling=None`（时钟绑回网格）→ `test_clock.py` 4 个测试变红，
  os 8 的指纹场景在 `build_elements` 就抛"the element clock holds 1 grid samples per update, the waveform was built for 2"；
  让 outphasing 的免责在 hold ≥ 4 时放行 → `test_disclaimer_follows_the_engine_and_the_grid` 变红；
  `set_load` 给合路器按更新时刻取样（修之前的状态）→ `test_the_outphasing_combiner_takes_the_load_on_the_grid` 报"load has 35072 samples, the branches 70144"。

### 换 pin：polar_tx bc18640 → 4b9c079（the pin alone, nothing moves；指纹 358 项逐位相同）（2026-12-24）

- 为什么：上游在 polar_tx#22 回了 ROADMAP E2——加了 `nr_outphasing` / `nr_rfdac`（其 #41），时钟在 NR 的 FFT 网格上。用户定分两步：先只跟 pin（本条），
  再把 outphasing / RF-DAC 换到新预设（numbers-move，另一个 PR）。
- 预期写在换树之前（a30d8e3）：指纹 358 项与 main（9dd00dc）逐位相同——本库这一步仍调 `wifi_outphasing` / `wifi_rfdac` 并传 `update_oversampling=None`，
  上游只是把这两个预设的正文挪进一个共用的函数。实测：逐位相同。
- 上游 `src/polartx` 动 4 个文件的正文：`presets.py`（两个新预设）、`chain.py`（`clock_hold` 的报错写明网格、时钟和该用哪个预设）、`selector.py`、`__init__.py`。
  vendor 树按规则重建：42 个文件有改动（41 个换头注释，其中 3 个正文有变；`__init__.py` 没有头注释，只有正文）。内嵌 pllsim（59c3adf）与 PA_DPD 的 pin 不变，清单不动。
- CI 的 polar_tx ref、四处测试里写死的 pin 字符串跟上。
- 检查：`pytest` 229 项全过（浏览器测试用预装的 Chromium）；`ruff` 通过；`vendor_check.py --strict` 92 文件无漂移。
- break-check：往 vendor 的 `presets.py` 正文加一行 → `vendor_check` 报 DRIFT；把 `chain.py` 的头注释留在 bc18640 → `vendor_check` 报 DRIFT，
  `test_guiutil.py` / `test_webhost.py` 各一条红（界面报的 pin 读自这个头）；各自还原 → 绿。
- ROADMAP：E2 补上对方的结论与下一步，没有删（第 2 步做完再删）。

### B16：随包 18 个时钟剖面按 pll_simulator 59c3adf 重导出；两个 stock ADPLL 的"远端相噪"是采样镜像（numbers-move，指纹 65 / 358）（2026-12-24）

- 为什么：随包剖面是 d13e8d3 的导出，上游之后改了三处线性模型——滤波电阻噪声（其 #95）、振荡器对控制电压积分（其 #99）、ADPLL 的 `analyze()` 改给连续时间输出
  而不是参考时刻上的采样记录（其 #104）。最后一条对本库影响最大：旧导出里两个 stock ADPLL 在 fref / 2 以外带着带内噪声的镜像，ex05 把它读成了定 ACLR 的远端相噪。
- 做法：用上游自己的导出器在 59c3adf 上重导出全部 18 个文件（方法先自证：d13e8d3 上的重导出与旧文件逐字节相同），导出后不改；14 个变、4 个逐值相同。
  数据 pin 三处一起换（文件的 `source:` 行、数据目录 README、`test_all_bundled_profiles_are_pllsim_exports_at_the_pin`）。上游把两个 ADPLL 预设改名为
  `adpll_100m_10p05g` / `adpll_bb_100m_10p05g`（旧名留作别名）；本库的文件名与 `bundled:` 取值不改，测试按别名表核对 `source:` 行。
- 指纹：事先写下动 65 项（18 个 `source`、14 × {`l_dbc_hz`、`psd_28g`}、6 × {`spurs`、`spurs_at_carrier`}、`fr2_lo_profile.30.none` 的 7 项），实测动 65 项，逐项相同。
  `fr2_lo_profile.30.none`（`adpll_100m_10g`）：EVM −28.25 → −28.82、ACLR1 −34.61 → −37.34、ACLR2 −43.58 → −50.90 dB。
- ex05（全尺寸 os 16，同一台机器改前 / 改后）：预设与 ILCM 两行逐字符不动，七行动。`adpll_100m_10g`：L@300M −122.45 → −140.75、EVM −28.42 → −29.00
  （DPD 后 −31.55 → −32.77）、ACLR1 −35.15 → −38.10（DPD 后 −37.63 → −45.95）；`adpll_bb_100m_10g`：L@300M −112.88 → −140.75、EVM −27.12 → −28.93
  （DPD 后 −29.25 → −32.63）、ACLR1 −30.40 → −38.10（DPD 后 −31.09 → −45.98）；Dartizio'23：ACLR1 −37.32 → −37.98（DPD 后 −42.51 → −45.31，旧曲线在 500 MHz 有一个参考镜像）；
  `sspll_19p2m_4p8g`：EVM −28.12 → −27.68（DPD 后 −30.91 → −30.11）；其余三行 |Δ| ≤ 0.05 dB。拟合斜率 0.29 → 0.31 / 0.60 → 0.62。
- **结论变了一条**："ACLR 由邻道里的 LO 噪声定"的例子原来有三个（ILCM、ADPLL-BB、ADPLL），现在只剩 ILCM；两个 ADPLL 与 Dartizio'23 回到 PA / DPD 残余那一档
  （DPD 后 ACLR1 −44.9…−46.0）。机理没变。"九个 LO 全部达标、余量 ≥ 4.4 dB"不变。
- ex07（全尺寸）：九个带杂散的剖面开 − 关仍全是 0.00 dB，最响的仍是 −83.6 dBc，两处 NOT A TEST 照打。合成探针（曲线是 Dartizio'23）：EVM 一侧不变
  （底 −29.76 / −34.88，值 0.1 dB 的电平 −48.98 / −54.10 dBc，`long_run` / `in_burst` 计分不变）；邻道的底低了（ACLR1 −37.32 / −42.52 → −37.98 / −45.32），
  400 MHz −30 dBc 的 ΔACLR1 +8.10 / +12.78 → +8.65 / +15.46。**`adjacent` 阵列 DPD 的计分 20 / 20 → 19 / 20**：10 MHz −30 dBc 实测 −0.39 dB（原 −0.20），容差 0.3 dB 没有动；
  折成功率两次都是 −56.0 dBc（带着杂散重训的 DPD 的效果，不是副本），只是底低了。
- ex22（全尺寸）：Part A / C 逐字符不动；Part B 仍是 0 对 0；Part B2 的 ΔEVM 不变，400 MHz 的 ΔACLR1 +1.91 → +2.14（无 DPD）、+4.46 → +6.45（阵列 DPD），
  os 4 − os 16 的最大差 0.11 → 0.27 dB（容差 0.3），仍是 6 个工况 5 个收敛；"杂散自身那一项"现在列 7 项、至多差 0.088 dB（多出的是 −64 dBc 的一项，见 `dtc-openloop-grid.md`）。
- 事先写的预期里幅度错了的（方向都对；用户定：照实改写，容差与判据不动）：两个 ADPLL 的 L@300M 写"低 30 dB 以上"，实测 18.3 / 27.9 dB（300 MHz 是旧镜像的凹点）；
  `adpll_bb` DPD 后 EVM 写 ≤ 2 dB，实测 3.38；`sspll_19p2m` DPD 后 EVM 写 ≤ 0.5，实测 0.80；Dartizio'23 的 ACLR1 与 ex22 的 ΔACLR1 写"不动"，实测见上。都追加在主题笔记的更正里。
- 检查：`pytest` 229 项，221 过、8 跳过（容器重启后 Playwright 找不到自带的浏览器；`ARRAYTX_CHROMIUM` 指到预装的 Chromium 后 `test_webui.py` 9 项全过）；
  `ruff` 通过；`vendor_check.py --strict` 无漂移；改完示例的文档字符串后指纹与换文件后的一次逐位相同。
- break-check：把 `adpll_100m_10g.yaml` 换回 d13e8d3 的导出 → `test_all_bundled_profiles_are_pllsim_exports_at_the_pin` 红，指纹 10 项不同
  （该剖面的 3 项 + `fr2_lo_profile.30.none` 的 7 项）；还原 → 绿，指纹逐位相同。
- ROADMAP：B16 删除。

### 换 pin：polar_tx 80a5594 → bc18640，内嵌 pllsim bc64cb2 → 59c3adf（the pin alone, nothing moves；指纹 358 项逐位相同）（2026-12-24）

- 为什么：上游开了 array_tx#17，polar_tx 的 #31–#39（实测 PA 的静态提取与 `PolarDPD.fit` 换成复增益样条、skew 估计的修正与 `cal.estimate_skew_joint`、
  RX 带噪声改连续时间口径、内嵌 pllsim 换到 59c3adf——ADPLL 的 `analyze()` 给连续时间输出，参考时刻上的记录另给 `pn_sampled`）。
- 预期写在换树之前（`aedaa49`）：数字不动。本库的链是开环 DTC，不建 ADPLL；`src/arraytx/*.py` 不 import 被改的任何模块。
- 实测：同一台机器、同一环境先后各录一次，指纹 358 项与 main（5921240）逐位相同（换树后、改完 pin 字符串后各录一次，都相同）。与上游在副本上量到的一致。
- 做法：vendor 树按规则从上游提交重建。规则先在旧 pin 上自证——从 80a5594 重建出的树与仓库里现有的逐字节相同（除本库嫁接的 `export/`）——再用到 bc18640。
  vendor 树里 69 个文件有改动（68 改 1 增）：polar_tx 自己的 40 个换头注释（其中 5 个正文有变）、`cal/__init__.py` 与 `vendor/__init__.py` 两个包文件、
  新增 `gainspline.py`；内嵌 pllsim 23 个；本库自己的 3 个（`vendor/__init__.py` 与嫁接的 `export/` 两个文件）。`vendor_check` 的文件数 91 → 92。
  本库嫁接的 `vendor/pllsim/export/clock_profile.py`：上游这个文件在 bc64cb2 → 59c3adf 之间没有改动，只换头注释。
- 跟着改的非数字处：`vendor/__init__.py` 的 pin 说明、`tools/vendor_manifest.json`（pllsim 两项的 sha；`arch/adpll.py` 的 body_sha256，与 polar_tx 自己清单里的值相同）、
  CI 的两个 ref、四处测试里写死的 pin 字符串。
- outphasing / RF-DAC：上游写明 E2 这次没有碰；`update_oversampling=None` 照旧，拓扑测试不动。ROADMAP E2 记下对方的说法（结论会回在 polar_tx#22）。
- **顺带量到、这一轮没有做的**：随包 18 个时钟剖面（数据 pin d13e8d3）在 59c3adf 上重导出有 14 个会变，两个 stock ADPLL 在 100–400 MHz 低 30–35 dB。
  逐提交归因在 `cairn/fr2-floor-lo.md` 文末；重导出是 numbers-move，留作 ROADMAP B16，等用户定。
- 检查：`pytest` 229 项全过；`ruff` 通过；`vendor_check.py --strict` 92 文件无漂移（兄弟库检出在各自的 pin 上）。
- break-check：往 vendor 的 `gainspline.py` 正文加一行 → `vendor_check` 报 DRIFT；把嫁接的 `clock_profile.py` 头注释留在 bc64cb2 → `test_vendor.py` 那条红
  （`vendor_check` 这时不报：上游这个文件两个提交之间没变，守这一条的是测试）；各自还原 → 绿。

### B2：示例换到 os 16 的网格，全部重跑，README / cairn 的数字改写（只动示例与文档；`src/` 不动，指纹 358 项逐位相同）（2026-12-22）

- 为什么：ex22 已经量出 os 4 的网格（= 4× 时钟，读的是更新时刻）让 ACLR1 偏保守 0.32–0.49 dB、ACLR2 2.1 dB、scalar EVM 偏乐观 0.09–0.48 dB；
  引擎行只背书 os ≥ 16。README 与 cairn 的结论却全是 os 4 的数。
- 做法（用户选"只改示例"）：`configs/` 仍是制式的 os 4，示例在 `examples/_common.py` 一处设 `STUDY_OS = 16`（铁律 1 的例外，写在
  `architecture-invariants.md`）；库、测试、GUI、指纹不动。README 写明"表里是 os 16 的数，直接加载配置得到 os 4，偏保守"。
- 预登记（`cairn/dtc-openloop-grid.md`，第一次运行之前提交）：os 16 − os 4 每个量的带；出带、达标翻转、回退安排 / 表数 / 次序变化都先停下报告。
- 对照方法：os 4 基线从 `main`（68dd8f7）的工作树跑，os 16 从本分支跑，全尺寸，21 个示例（ex01–ex11、ex13–ex21、ex23）逐数相减；ex00（sub-6 锚点）、ex12（outphasing）、ex22（自己扫网格）不在内。
- 结果（逐行对照表在 `dtc-openloop-grid.md`"B2 的结果"）：带回退或压得不深的点，波束 ACLR1 −0.54…−0.02 dB（两行相噪主导的过 0：+0.04 / +0.01）、
  旁瓣 ACLR1 −0.44…−0.27 dB、scalar EVM +0.03…+0.57 dB、per-tone EVM ≤ 0.01 dB、效率 ≤ 0.08 点；波束宽 / 斜视角 / 平均 |1+Γ| 不动。
  os 4 的网格看不见的三件事（都写进主题笔记）：
  1. 60° 不回退的点（PA 压到满刻度截断）：ACLR1 至多 +0.18 dB、效率 −0.12…−0.23 点。带回退的点全部带内。
  2. 逐样本的 `max |Gamma|` 与截断比例：每次时钟更新的 4 个网格样本里第 3 个是瞬态（自己的输出已跳、耦合来的波只跳了一部分）；单跑验证。平均 |1+Γ| 不动。
  3. 零阶保持的 sinc 下垂（±200 MHz 处 −0.149 dB）与斜视的滚降按幅度相加：相移阵的斜视代价比"功率相加"的预测高 0.2–0.3 dB（推断，没有做关掉保持的对照）。
- 用户的决定（LOG 里逐条）：
  1. 设计判据的目标不动（ACLR1 + 余量 ≤ −45 dBc，EVM ≤ −25 dB）；设计表按 os 16 重写，余量 < 0.05 dB 的格标"边缘"。
  2. ILA 固定 2 轮不变；第 2 轮值不值按方案写（`fr2-floor-lo.md`）。GMP 默认值不变（7 阶、无记忆）。
  3. 8 × 8 的 DPD 表：推荐 10 张，注明 9 张。
  4. 设计表的 ACLR 余量跟 os 16 实测：0.30 / 0.35 → 0.31 / 0.37 dB（`examples/_common.TABLE_MARGIN_DB`）。
  5. ex18 最后一个 8 × 8 工况（`c1y_rel` −3 dB、相邻 −13 dB）在 os 16 的带宽上不无源（泄漏增益 0.99883 → 1.00033），改到 −13.1 dB：0 / 0 / 3 dB，46.04 / 34.16 %。
  6. ex09 的预期 2b 写成"方向证实，量级低于预期"（阵列 − 每单元 60°：os 4 +0.19 → +0.33，os 16 +0.02 → +0.09 dB）。
  7. ex06 的斜视代价：数字换成 os 16，写明功率相加的预测低估及原因（推断），示例的预测公式不改。
- 设计表（ex16–ex21）：8 × 8 的回退安排全部不变；4 × 1 翻了几个边缘格（30° 基准改 CFR 7.5；−13 dB 的 45° 少退 1 dB；κ 0.5 的 0–30° 改 CFR 7.5）。
  次序没变：互耦幅度动 60° 的回退最多，κ 其次，目标几乎不动。
- DPD 表（ex11 / ex14 / ex15）：联合拟合 +7.2 → +7.1 dB；4 × 1 仍是 9 张（7.5°，+0.30 → +0.31 dB）；8 × 8 的 7.5° 网格 +0.87 @ 56.25° → +0.79 dB @ 41.25°（ex14），
  ex15 的最少表数 10 → 9（决定 3）。
- 斜视（ex06 / ex08；决定 7：数字换成 os 16，示例的预测公式不改）：相移 − 真延时 60° n = 32 / 64 / 128 +0.02 / +0.53 / +4.89 → +0.09 / +0.76 / +5.19 dB，
  示例里功率相加的预测（+0.03 / +0.52 / +4.89）低估 0.06–0.30 dB；os 4 上差 ≤ 0.03 dB。原因即上面第 3 件事，`squint-and-evm.md` 里标为推断。
- ex14 在 os 16 上跑四个半小时（16154 s），加了可选断点（`ARRAYTX_RESUME`，逐角重训与每个表项的打分）：冒烟输出不开断点、开断点、杀掉再续跑三种逐行相同。
- break-check：`git diff main..HEAD -- src tests configs tools` 为空；指纹 358 项逐位相同；`vendor_check.py --strict` 绿；全套 pytest 通过。
- ROADMAP：B2 删除；两处没查清的（保持下垂 × 斜视没有对照运行；带抽头的 9 阶 GMP 出带）留作 B15。

### B13：合成杂散探针——杂散到底值多少、估计式在哪里对（示例与测试；指纹逐位不变）（2026-12-21）

- 为什么：B12 之后随包剖面的杂散最响 −84 dBc，ex07 Part 2（小角度估计）与 ex22 Part B（杂散随网格收敛）是 0 对 0，两个结论没有非零工况可核。
- 激励：`examples/_common.spur_probe`——最干净的随包曲线（Dartizio'23，逐值相同）+ 一条杂散，电平与频偏是扫描轴，文件的 `source:` 写明是激励、不是任何 PLL 的数。
  杂散关时与随包剖面逐位相同（示例里断言）。`src/` 没有改动，指纹 358 项逐位相同。
- 预登记在第一次运行之前提交（4786bb3；ex22 Part B2 的在 a12967e）：容差沿用 ex22 的 EVM 0.1 dB / ACLR1 0.3 dB，三种估计式各自预期在哪里成立。
- ex07 Part 3（5 个频偏 × 4 个电平，无 DPD / 阵列 DPD，可检验点计分）：`long_run`（20 log10 rms，原 Part 2 用的）9 / 15、7 / 15，在 23 kHz、100 MHz、400 MHz 不成立
  （400 MHz −30 dBc 差 −4.66 / −8.78 dB）；`in_burst`（突发内 rms × 带内份额 1 − f/B）14 / 15、13 / 15，只在 23 kHz 不成立；`adjacent`（副本落进邻道测量带的份额）15 / 15、20 / 20。
- 结论一：副本落在占用子载波上的是 EVM，落进邻道的是 ACLR。400 MHz、−30 dBc：EVM 动 0.00 / +0.02 dB，ACLR1 +7.88 / +12.61 dB（预测 +7.84 / +12.59）。
- 结论二（Part 5）：值 0.1 dB EVM 的杂散电平 = EVM_off − 19.2 dB。无 DPD −49.06 dBc 实测 +0.10 dB；阵列 DPD −54.39 dBc 实测 +0.12 dB。
- **两条预登记的预期错了**，照实记：
  1. "`in_burst` 无 DPD 时处处成立"——23 kHz −30 dBc 差 −0.13 dB。差额随峰值相位 a 线性（−1.29…−0.94 ppm/mrad，30 dB 电平范围；/ a² 变 23 倍），
     是慢杂散与本突发 LO 近端相噪的交叉项：慢相位按幅度相加，不是功率相加。4 个种子的 ΔEVM +0.60…+0.73 dB（Part 4）。
  2. "杂散的 dB 增量在每个网格上相同"（ex22 Part B2）——6 个工况 5 个在容差内，"10 MHz、阵列 DPD"差 0.12 dB。杂散自身的功率项 os 4 − os 16 最多差 0.004 dB（取得出的 6 项；这一工况是
     −36.955 / −36.955 / −36.959）；动的是杂散关时的 EVM 底（os 4 上 scalar EVM 偏乐观，−35.17 / −34.97 / −34.87）。
  两处的判别表（剩余 / a；杂散自身那一项）都是看到第一次结果之后加的，代码与笔记里写明不在预登记内。估计式没有事后调整。
- 新测试 `test_a_spur_costs_evm_by_its_in_band_share_and_aclr_by_the_copy_it_shifts_out`（100 MHz：带内份额与伸进邻道的 70 MHz；400 MHz：EVM 不动、ACLR1 = off ⊕ 电平）。
- ROADMAP：B13 删除；倍频器两个占位数与"频率规划不在剖面里"留作 B14。

### B12：随包 18 个时钟剖面按 pll_simulator d13e8d3 重导出；分数杂散的结论作废（numbers-move，指纹 46 / 358）（2026-12-16）

- 为什么：随包剖面是 pll_simulator 00e48a2 导出的，早于其 #90。#90 撤回了线性模型给 DTC 无条件留的 1 % 增益误差余量（仿真的环路开着 LMS，没有这个误差），
  小数杂散因此低约 70 dB。本库 ex07 的"frac-N 分数杂散 −37…−43 dBc@28 GHz、EVM 多 0.25–0.54 dB"是那 1 % 余量的产物。
- 做法：用上游自己的导出器（`pllsim export <preset> --clock-profile`，d13e8d3）重导出全部 18 个文件，导出后不改。嵌套 pllsim 的**代码** pin 不动（bc64cb2）；
  数据 pin 写在文件的 `source:` 行、数据目录 README 与 `test_all_bundled_profiles_are_pllsim_exports_at_the_pin` 三处，一起换。
- 事先写下的预期与实测一致：指纹 358 项动 46 项 = 18 个 `source` + 7 个剖面 × {`l_dbc_hz`、`psd_28g`、`spurs`、`spurs_at_carrier`}；其余 11 个剖面逐值相同，
  `fr2_lo_profile.30.none`（`adpll_100m_10g`）逐位不动。
- ex05（全尺寸，改前 / 改后）：九行动三行，都朝噪声更低——Dartizio'23 DPD 后 EVM −35.10 → −35.17、ACLR1 −41.93 → −42.34；`cppll_frac_38p4m_6g` EVM −27.29 → −27.50
  （DPD 后 −29.44 → −29.80）；`adpll_bb_100m_10g` EVM −26.72 → −27.19（DPD 后 −28.63 → −29.37）、ACLR1 −29.23 → −30.36（DPD 后 −29.79 → −31.10）。
  拟合斜率 0.31 → 0.30 / 0.63 → 0.62，残差 0.25 / 0.29 dB 不变；"九个 LO 全部达标、余量 ≥ 4.5 dB"不变。
- ex07（全尺寸）：最响的杂散从 −36.6 dBc（`sspll_frac` 23 kHz）变成 −83.6 dBc（Dartizio'23 的参考杂散），frac-N 小数杂散 −105…−115 dBc；九个剖面、两种方案，
  EVM 与 ACLR1 开 − 关全部 0.00 dB（原 +0.25…+0.54，DPD 后 +0.35…+0.74）。`spll_frac_52m_6p253g` 的杂散从 4 条变 2 条。
- ex22（全尺寸）：Part A / C 逐字符不变（用的是预设 LO）；Part B 三张最响的表在 os 4 / 8 / 16 上 ΔEVM 全是 0.00 dB（原 +0.24…+0.74，三个网格一致）。
- 两个示例不再安静地"通过"：ex07 Part 2（小角度估计）与 ex22 Part B（杂散随网格收敛）在最大变化 < 0.05 dB 时打印 NOT A TEST。旧导出上量到的估计误差
  0.11 dB 与 os 4 − os 16 ≤ 0.02 dB 是对注入路径的测量，作为历史留在 `cairn/fr2-floor-lo.md` / `cairn/dtc-openloop-grid.md`（追加更正，不覆盖）。
- ROADMAP：B12 删除；剩下的（杂散路径没有非零工况可核、倍频器两个占位数）写成 B13。

### B10：时钟剖面到载频改读成整数倍频链（numbers-move，指纹 25 / 358，指标 ≤ 0.004 dB）（2026-12-16）

- `lo.ClockProfileLO`：载频 ≥ 1.5 × 剖面 f0 时，LO = 调到 f_c / N 的 PLL + 整数 ×N 倍频器（N 取最近整数，18 个剖面 N = 2…19）。
  调谐按频率平方缩放（assumed），所以曲线上的总量仍是 (f_c/f0)²；新增倍频器白噪声底、PLL 曲线在 min(f0, f_in)/2 处终止、N±1 谐波对。
- 新配置项 `element.lo.multiplier_floor_dbchz`（−160）与 `element.lo.multiplier_harmonic_rejection_db`（40），都标 assumed（pll_simulator 的占位值）。
  没有这两个数时构造带倍频器的 LO 会报错，不给默认；示例与指纹经 `ClockProfileLO.from_config` 取配置里的值。
- 谐波对在 f_in（≥ 1.47 GHz）处，os 4 的网格放不下，不注入；网格够宽才注入，随 `element.lo.spurs`，起始相位走新流 `lo_harmonic`（追加在末尾）。
- 事先写下的预期与实测一致：指纹动 25 项（18 个 `psd_28g` + 一次带剖面运行的 7 个值），杂散表一个不动；ex05 / ex07 的表动 ≤ 0.06 dB。
- 摸底的发现记在 `cairn/fr2-floor-lo.md`：对曲线，整数链与原来的连续缩放是同一件事。
- 没有报回上游：原打算请 pll_simulator 做 28 GHz 的频率规划，依据是重调后 −26.1 dBc 的杂散；那是嵌套 pin（bc64cb2）上的数，上游 main（其 #90）上同一实验是 −93.2 dBc。
- 顺带查出：随包 18 个剖面（pll_simulator 00e48a2 导出）里 7 个落后于上游现在的导出（L(f) 最多差 6.36 dB，小数杂散约 70 dB），ex07 的分数杂散结论要重核——
  新 ROADMAP B12，本 PR 不动数据文件。
- ROADMAP B10 删除。

### 换 pin 到 polar_tx@80a5594（嵌套 pllsim 在 pll_simulator bc64cb2）；outphasing / RF-DAC 时钟照旧随网格，数字不动（2026-12-13）

- 上游 48b7f41..80a5594 两件事：嵌套 pllsim 跟到 bc64cb2（其 #29，`analyze()` 读 TDC 增益误差等，ADPLL 路径，本库不走）；outphasing 与 RF-DAC 也按
  4× 时钟保持到网格（其 #30，ROADMAP B8），这两个预设的 `update_oversampling` 默认从 None 改成 4。
- 只换 pin 时 outphasing / RF-DAC 在 FR2 与 sub-6 上连 os 4 都报 `fs/f_clock must be a whole number >= 1, got 1.2288`：预设按 WiFi 计划定时钟
  （bw × 4），本库喂的是 NR FFT 网格上的突发。15 项测试红（12 项是这个错，3 项是 pin 字符串）。
- 用户选"先换 pin，时钟照旧随网格"：`element.py` 给两个预设传 `update_oversampling=None`。12 组运行（FR2 / sub-6 × 两个拓扑 × os 4 / 8 × 噪声开关）
  的辐射输出与 main 逐位相同；指纹 358 项逐位相同。代码、引擎行、测试里"polar_tx 只给 polar 链分开了时钟"的理由改成真实原因；新坑写进 `dtc-openloop-grid.md`。
- `test_topologies_without_the_split_keep_their_clock_on_the_grid` 扩到两个拓扑 × os 4 / 8，并断言链的 `f_clock` 是 None。
- 报回上游：ROADMAP E2（polar_tx#22 上的回复）。

### B11 结案：联合 ILA 默认保持固定 2 轮；ex23 把各轮与选轮判据摆开（2026-12-05）

- 决定（用户）：`dpd.n_iterations = 2` 的固定轮数循环不改，不引入 keep-best。数字不动（指纹 358 项逐位相同）。完整记录在 `cairn/ila-pass-choice.md`。
- ex23（344.6 s）：1–4 轮 × 每单元 / 阵列 × 负载牵引 × 波束 / 旁瓣 × 三个工况，比固定 2 轮、NMSE keep-best、按频谱三种判据。容差与工况 C 的理由在第一次运行前
  单独提交（475d0b9）；事后追加的两部分（只看一个读数的频谱判据；4 个种子 × 突发长度的稳健性扫描）在示例里标明非预登记。
- 稳的结论：第 3 轮起两个邻道都更差（ACLR1 0.8–2.2 dB、ACLR2 1.5–5.1 dB）。第 2 轮对第 1 轮：ACLR1 平均好 0.1–0.4 dB，ACLR2 差约 2.1 dB（噪声关）/ 1 dB（噪声开）。
  NMSE keep-best 上界 2 时等于固定 2 轮；有噪声底时 NMSE 被钉在 −28 dB，看不见 ACLR2 上 4 dB 的发散。
- `dpd.train(..., observer=)`：每轮回调观测与拟合出的模型，默认 None，不改数字；两项新测试（observer 不改结果且第 r 轮的模型 = `n_iterations = r` 的训练结果；
  第 3 轮在噪声开 / 关下都比第 2 轮差）。
- ROADMAP B11 删除。PA_DPD 的 NMSE keep-best 在噪声底下的盲区已在 PA_DPD 单库复现并报回上游（PA_DPD#5），由它决定。

### 换 pin 到 polar_tx@48b7f41，嵌套 pllsim 整棵在 pll_simulator 3d8611f；数字不动（2026-12-05）

- 上游 83a02b5..48b7f41 只有一件事：polar_tx 把嵌套的 pllsim 从 5564c64 跟到 3d8611f（其 #27，减性 TDC 抖动，默认关）。`src/polartx` 下动 24 个文件，
  全在 pllsim 里；有内容变化的是 `arch/adpll.py`、`blocks/tdc.py`、`core/boundaries.py`、`core/engine.py`。PA_DPD 仍是 a9220d6。
- 事先写下的预期：这四个文件都是 ADPLL / TDC / 事件引擎，本库不建 ADPLL 链（走 `core/colored`、`blocks/oscillator`、`clock_profile`），数字不动，
  只有来源字符串动。实测一致：指纹 358 项与 main（286609e）逐位相同。
- 本库嫁接的 `export/clock_profile.py` 同步到 3d8611f（上游 5564c64..3d8611f 没改它，只换头），仍与嵌套 pllsim 同一提交。
- manifest：`arch/adpll.py`（extended）的 sha 与 body 哈希更新，哈希与 polar_tx 自己的 manifest 相同；`arch/frac.py` 只换 sha。CI 的 polar_tx / pll_simulator ref、
  `vendor/__init__` 的 Pins 段、四处写死 pin 的测试同步。

### 换 pin 到 polar_tx@83a02b5，内嵌 padpd 整棵在 PA_DPD a9220d6；数字不动（2026-11-17，array_tx#8）

- polar_tx 83a02b5（其 #25）把自己 vendor 的 padpd 统一 pin 到 PA_DPD a9220d6（原来 44cbcb3，`pa/thermal.py` 与 `gain_modulation.py` 在 08b9725）。
  本库经嵌套继承同一份。vendor 69 个文件（多为两行头的 SHA），manifest 只改 `pa/presets.py` 的 pin。
- PA_DPD 里会改数的只有 `ILAPredistorter.fit` 默认 keep-best（d5750c2 / 70d6cc3）；本库的 `_joint_ila` 是自己的固定轮数循环、不调 `fit`，
  所以不动。GMP 的 `tap_spacing` 默认 1，即旧行为。`_joint_ila` 与 `train` 的 docstring 改为等价于 `fit(keep_best=False)`。
- 指纹 358 项与 main 逐位相同；vendor_check --strict 91 文件 0 skipped；CI 的 polar_tx 与 PA_DPD ref 改到 83a02b5… / a9220d6…；四处写死 pin 的测试 / 注释更新。
- 联合 ILA 要不要做 keep-best：实测第 2 轮拿约 2 dB 的 ACLR2 / 旁瓣 ACLR1 换 0.14 dB EVM、第 3 轮发散，记为 ROADMAP B11，另一轮。

### E1 收尾：引擎行按读法 P 收紧；polar_tx#22 验收（2026-11-16）

- `report.disclaimer_for(mode, topology, hold)`：按每次更新的网格点数给免责。`CONVERGED_HOLD = 4`，与 polar_tx `grid.CONVERGED_HOLD` 相同，有测试守着。
  - polar 链、hold ≥ 4（os ≥ 16）：ACLR、scalar / per-tone EVM、可见带模板不挂免责，引擎行写"网格已收敛"。全幅模板在任何网格上都挂
    （`DISCLAIMERS["full_span"]`：镜像未滤波，os 16 → 32 还动 0.56 dB）。
  - hold < 4：写明各读数偏向哪边——ACLR / 模板偏保守、可作上界；scalar EVM 偏乐观；per-tone EVM 已收敛。
  - outphasing：时钟随网格，在任何网格上都挂免责（`dtc_openloop_tied`）。response、rfdac 照旧。
- 用户选项原写"scalar EVM 照旧挂"。ex22 实测 os 16 时 scalar EVM 与 os 32 差 ≤ 0.05 dB，polar_tx 的 grid 也在 hold ≥ 4 时放行两种 EVM，
  所以按实测，只在 os < 16 时挂。
- 引擎行带上每次更新的网格点数（`os 16, 4 grid samples per update`）。AGENTS 规矩、README、主题笔记同步。
- 守护测试（反向检查过）：去掉 response 的免责会变红；把放行阈值降到 2 也会变红。
- ROADMAP E1 删除：polar_tx#22 已由 polar_tx PR #23（0e7b7ac）解决，本库重新 pin（#5）、跟进 4× 时钟（#6）、收紧引擎行（本条），
  并在 issue 上回了验收结论。E 节暂无条目。

### 跟进 polar_tx 的 4× 时钟：数字前端在时钟上，网格只多出保持；ex22 按读法 P 重跑（2026-11-16）

- 新模块 `arraytx.clock`：`to_grid`（polar_tx 的带限插值，更新时刻的样本逐位还原）、`to_clock`（理想抗混叠接收机，降到时钟）、
  `clock_hold(wf)`（波形的 `meta["clock_hold"]`）。os 4 时都是恒等。
- 在时钟上：波形（`Standard.make_waveform` 走 polar_tx `burst_on_grid`）、CFR、DPD（GMP 在更新时刻的样本上算，观测经 `to_clock`，
  `DPDBank.hold`）、满刻度的参考（`reference_full_scale` 读更新时刻）。负载牵引：Γ 在网格上算，DPA 取更新时刻的值，`ElementChain.load` 仍是网格上的。
- 在网格上：导向、真延时、保持后的输出、单元模拟误差、互耦、远场、指标。ACLR / 模板 / 方向扫描的 FFT 长度 × hold；模板分可见带
  （`sem`，时钟奈奎斯特以内，= os 4 的范围）与全幅（`extra["sem_full"]`、行里的 `sem_full_margin_db`）；亮方向按可见带功率判。
- `Standard.update_oversampling`（4，survey：polar_tx nr_dtc 默认）；`sim.oversampling` 必须是 4 的倍数。outphasing / rfdac 时钟仍随网格
  （polar_tx 没给它们分开）。
- ex22 读法 P（570.6 s，六个工况）：os 4 的 ACLR1 偏保守 0.32–0.49、ACLR2 2.11–2.16、可见带模板 0.44–0.59 dB，scalar EVM 偏乐观至多 0.48 dB，
  per-tone EVM 收敛；os 16 与 os 32 除全幅模板（0.56 dB）外差 ≤ 0.15 dB；杂散差 ≤ 0.02 dB；噪声底不再随网格动。
- 指纹（358 项）：os 4 的 304 项逐位不变；`fr2_os8` 的 54 项里 39 项按预期动（含新增的 4 项 `sem_full_margin_db`）。新测试 `tests/test_clock.py` 14 项。

### 换 pin 到 polar_tx@0e7b7ac（polar_tx main，含 E1 的 PR #23）；数字不动（2026-11-16）

- polar_tx 对 [#22](https://github.com/alexyudragonsword-collab/polar_tx/issues/22) 的回复：oversampling 同时是 DTC / DPA 的更新时钟。
  0e7b7ac 把两者分开（`update_oversampling`，默认 4 = `ChainConfig.f_clock`），新增 `grid.py`、`presets.burst_on_grid`，
  `nr_dtc().make_waveform` 现在传 oversampling。
- 本库的 FR2 预设显式传 `update_oversampling=None`（时钟随网格，0e7b7ac 之前的行为），所以 `sim.oversampling` > 4 的数字也不动；
  跟进时钟 4× 是下一个 PR。sub-6 锚点用 polar_tx 自己的默认（只能 os 4，网格 = 时钟）。
- 指纹加一项 `fr2_os8`（os 8，无 DPD 与每单元 DPD），共 354 项：在旧 pin 上录、新 pin 上比，0 处变化。不传 `None`、直接用
  polar_tx 的默认时 os 8 的 29 项会动（os 4 不动），这就是下一个 PR 要动的数。
- vendor：40 个文件（39 个改、`grid.py` 新），GUI 面不变（guiutil / appbridge / guispec / webhost / webui 不带），manifest 不变。

### 引擎行按原因与网格给免责：dtc_openloop 不再叫"线性化"，polar、os ≥ 16 不挂免责（2026-11-13）

- `report.disclaimer_for(mode, topology, oversampling)`：response 写"线性化引擎"，rfdac 写"只有失配、网格未验证"，
  dtc_openloop 在 os < 16 写"采样网格未收敛"（附 ex22 的偏差），非 polar 拓扑在 os ≥ 16 写"未验证"；polar、os ≥ 16 改写"网格已收敛"。
  引擎行带上网格（`os 4`）。所有免责共用"不能背书"，测试与页面认它。
- 守护测试：response / rfdac 在任何网格都挂免责，去掉 response 的免责测试变红（已实测）。数字不动（指纹逐位相同）。
- 示例默认网格仍是 4，现有示例照样挂免责；提到 16 的重跑（估约 30 h）留在 ROADMAP B2。

### B2 重新定性：dtc_openloop 不是线性化引擎，但 os 4 的网格没收敛；规矩不动（2026-11-13）

- 新配置键 `sim.oversampling`（0 = 标准的 4，指纹不变）；`Standard.with_oversampling` 标 assumed，对 polar_tx 原生锚点拒绝。
- ex22：os 4 / 8 / 16 / 32 上重跑 ex04 与 ex07 下结论的工况。无 DPD 的 ACLR1 / 旁瓣 / 最差亮方向收敛（≤ 0.07 dB）；
  ACLR2 在 os 4 偏高 4.74 dB；DPD 后 ACLR1 偏高 0.46–0.54 dB、旁瓣至多 1.54 dB；os 16 与 os 32 差 ≤ 0.04 dB。
  按事先容差（ACLR 0.3 dB、EVM 0.1 dB）不收敛，免责声明与 AGENTS 规矩不动。
- ROADMAP B2 按真实原因（fs/2 以上的折叠）与数字重写；新增 E 节"报回上游"（E1：polar_tx FR2 默认 os 4）；
  新主题 `cairn/dtc-openloop-grid.md`；`fr2-floor-lo.md` 追加更正（os 4 上的 ACLR2 与 DPD 后 ACLR1）。

### 换 pin 到 polar_tx@b007e60（polar_tx main），嵌套 pllsim 整棵在 5564c64；数字不动（2026-11-13）

- polar_tx 008cc90 → b007e60（18 个提交；008cc90 已是 main 的祖先，四处本库带回的修正经 polar_tx PR #9 进了 main）。
  排除清单改成 polar_tx 当前的 GUI 面：`guiutil.py`、`appbridge.py`、`guispec.py`、`webhost.py`、`webui/`（`guiqt/` 上游已删）；
  `py.typed` 不带。新非 GUI 文件逐字搬：`cal/dp_cal_fixed.py`、`export/dp_cal_vectors.py`、`export/rtl_vectors.py`、`pllsim/core/tdcspurs.py`。
- 嵌套 pllsim 整棵在 5564c64（polar_tx 的 C5）：`arch/adpll.py` extended、`arch/frac.py` extracted，两条 `pin_frozen` 去掉；
  本库嫁接的 `export/clock_profile.py` 从 00e48a2 跟到 5564c64（+158/−7：整数 ×N 倍频器 #72、文件头措辞 #73）。
- 指纹先加上 18 个内置剖面与一次带剖面的 FR2 运行（168 → 304 项），换 pin 前后逐位相同；`vendor_check --strict` 90 个文件
  （87 verbatim、1 extended、2 extracted、0 skipped）绿；ex00 仍与 polar_tx 逐位相等。
- 分支规矩：在 `feat/*` 上开 PR 合 `main`（AGENTS、CONTRIBUTING）。ROADMAP 新 B10：FR2 的 LO 剖面换成整数 N 倍频链（numbers-move，另一轮）。
- fmcw_radar 所 vendor 的 `geometry.py` / `beam.py` / `coupling.py` / `touchstone.py` 本轮没有改动。

### 每单元回退（ex20）、κ × 相位（ex21）、工作台回退规则（2026-11-06）

- 新配置键 `element.pa.backoff_per_element_db`：每单元满刻度与辐射幅度（多退的单元交出功率）；空 = 旧路径，指纹逐位不变。
- ex20：每单元按 |1+Γ_k| 回退处处达标，但不比整阵列一个回退省（平均效率持平，波束功率 ±0.5 dB）。
- ex21：κ 0.5 × 相位；只在 κ 1 训练的 |1+Γ| 规则在 κ 0.5 下 14/15 达标——规则替代了互耦相位，没有替代 κ。
- `arraytx.design`（规则与判据），工作台"▶ 规则"与 POST /api/rule（Android 桥同一分发），报告带 |1+Γ| 统计。测试 194 → 201。

### 相位未知时的设计表（ex19）、c1 改标 assumed、面阵 touchstone 往返（2026-11-06）

- ex19：回退按实测 |1+Γ| 存而不按扫描角存；只在 180° 训练，在 0 / 90 / 270° 上 4 × 1 15/15、8 × 8 6/6 达标（按角度存 6/15、2/6）。
- c1 相邻互耦 source 改为 assumed（全文核对后没有够格的实测值；值 −16 dB 不变）。
- 面阵 touchstone 往返逐位测试（4 × 4 .s16p 经仿真、8 × 8 .s64p），端口 row-major。测试 191 → 194。

### 互耦相位与 E / H 面（ex18）、A1 全文核对（2026-11-06）

- ex18：8 × 8 无源上限对 E / H 面之比、对角、全局相位的依赖；|1+Γ| 随扫描角的走向对相邻互耦相位的依赖；4 × 1 / 8 × 8 设计表随相位与 E / H 面。
  相邻相位 0° 时安排倒过来（8 × 8 广播向退 3 dB、效率 36.50 %）。ex17 的图加 8 × 8 面板。
- A1：放行 arxiv.org / jees.kr 读到全文，没有够格的实测数字；`SURVEY_REF_C1` 与 YAML 的出处说明改正（值不变，指纹逐位不变）。
- 评审：ex17 8 × 8 只把无源性错误当作"不无源"；"变了的角度"不再把两边都没达标算作变化（`_common.same_setting`）。

### 设计表敏感度（ex17）与第四轮评审（2026-11-05）

- ex17：相邻互耦 −13 / −20 dB、κ 0.5、设计目标各动一个，重做设计表；互耦幅度影响最大（60° 回退 ±1 dB、效率 −6.3 / +2.1 点）。
- ex17 Part 3：8 × 8 同样的情形；−14.5 dB 时 60° 退 3 dB、效率 37.97 %；−13 dB 在 8 × 8 上不无源（泄漏增益 1.16），示例报出而不崩。
- 评审修复：`blend_banks` 拒绝 NaN 与空权重；ex16 的 8 × 8 余量改用 0.35 dB 并检查固定设置的基线；表打分工具收进 `examples/_common.py`，ex15 缓存重复评估。

### B8 关闭：8 × 8 的 DPD 表 10 张（2026-11-05）

- ex15 加"30° 以上 5°"两种网格；10 张（30° 以下 10°）与 11 张（7.5°）最坏都是 +0.35 dB。ROADMAP B8 删除。

### CI 提速与 README 结果速览（2026-11-05）

- pytest 标记 `examples`；CI 的 test 任务跳过示例冒烟，examples 任务在三个 Python 上并行跑它们（带引擎行与出图检查）。
- ex13 / ex14 的冒烟分支缩小（4 × 4、5 个角度），全尺寸不变。README 新增"结果速览"；CONTRIBUTING 写明两条测试命令。

### 扫描设计表（ex16）与 8 × 8 的 DPD 表步长（ex15）（2026-11-05）

- ex16：每个扫描角在 CFR × 回退上的 ACLR1-效率帕累托与设计选择（目标为 assumed 设计取值），对比全程用 60° 设置的效率代价。
- ex15：8 × 8 上的网格 × 插值规则（角度 / 阵列平均 |1+Γ| / 每单元 |1+Γ_k|），已证实 13 张表达标；ROADMAP B8 收窄为"能否 11 张"。
- `dpd.blend_banks` 接受每单元权重。新主题 `cairn/scan-design.md`。

### 代码评审一轮：Γ = ±1 的除零护栏、倒灌计数、截断比例口径、blend_banks 校验（2026-11-05）

- `loadpull.G_FLOOR`：|1+κΓ| 与 |1−Γ| 的下限，Γ = −1 / +1 不再产生 NaN；正常样本逐位不变。
- `n_backflow` 统计 |Γ| ≥ 1 的样本；`clip_fraction` 取各轮最大、分母为门限以上样本。
- `blend_banks` 校验单元数与 GMP 配置，`info` 记录两张表与权重。ex14 去掉重复的 60° 训练并减少内存。测试 185 → 187。

### 扫描角 DPD 表步长（ex14，ROADMAP B8）与全量数字复核（2026-11-04）

- ex14：网格 × 插值规则（取近邻 / 角度 / sinθ / |1+Γ|）的最坏扫描角损失；4 × 1 结论 ≤ 0.5 dB 需 9 张表，8 × 8 未定（B8）。
- `dpd.blend_banks(a, b, w)`：两张同结构 DPD 表的 GMP 系数线性插值，ex11 / ex14 共用。
- ex00–ex12 全尺寸复核，主题笔记 10 个数字按实测更新（结论不变），README 示例表按编号排序。

### |Γ| 护栏敏感度（ex13）：`gamma_max` 默认 0.5 → 1.0（2026-11-04）

- `info["load_pull"]["clip_fraction"]`：每单元 |Γ| 碰到 `gamma_max` 的样本比例。
- 默认 `element.pa.load_pull.gamma_max` 改为 1.0：0.5 在 8 × 8 广播向截掉 40 % 的样本，把阵列效率高估 1.1 个点、内部单元 2.2 个点；ACLR 与 DPD 结论变化 ≤ 0.3 dB。
- ex13 与 ex10 重跑；4 × 1 与指纹逐位不变。

### 代码评审一轮：页面效率轴回退、报告键改名、联合 bank 缓存键、训练合并为一条路径（2026-11-04）

- 报告 `info.eta_avg_pct` / `eta_matched_pct` 改名为 `eta_array_pct` / `eta_array_matched_pct`（含义上一版已变，旧名会让存下的基线错比）。
- `info["load_pull"]` 与单元 `load`：`abs_1pg_*` 为 |1+Γ|（不再乘 κ），新增 `load_gain_*`（实际作用在单元上的因子）。
- `SourceImpedanceCombiner` 不再有自己的默认值，`from_combiner` 从 preset 的合路器复制参数。效率只在 `ArraySim.run` 末尾算一次。
- `dpd.train` 单角度与多角度共用 `_train_joint`；联合 bank 的缓存键含 DPD 配置。指纹与负载牵引六组合逐位不变。测试 179 → 182。

### 效率进负载模型 + outphasing 分支源阻抗（两份提案落地，ex10 重跑、ex12）（2026-11-04）

- `loadpull.loaded_power_terms` / `LoadPulledDPA.forward_amplitude`：端口净功率 |a|²(1−|Γ|²) 与按码的 SCPA 开关损耗。
  `info["efficiency"]` 新增 `eta_loaded_*`、`eta_loaded_per_element`、`eta_array_loaded`、`eta_array_matched`、`n_backflow`；报告 `eta_avg_pct` 改为阵列 loaded，`eta_matched_pct` 为对照。
- `loadpull.SourceImpedanceCombiner` 与 `element.outphasing.source_impedance_rel`（默认 0 逐位不变）：分支源阻抗 × Chireix 电纳的闭式合路，阵列 Γ 经戴维南因子进入。
  outphasing 拓扑下负载牵引开关在 ρ > 0 时生效。页面控件仅在 outphasing 拓扑下显示。
- ex10 加 loaded 效率列与 8 × 8 每单元效率热图；ex12 检验提案的四条预期。测试 156 → 179；指纹 168 项逐位相同。

### 多扫描角 DPD（ex11）+ 页面按效率画研究 + 两份模型提案（2026-11-03）

- `dpd.train_angles_deg`：两种 DPD 都可在若干扫描角上联合拟合（GMP 基矩阵拼接成一个最小二乘），每角度保留自己的负载工作点；联合 bank 每个 ArraySim 训一次复用。
  默认空列表 = 原行为，指纹 168 项逐位相同；单角度与原路径逐位相等。
- ex11：重训 / 0° 训练 / 联合 / 30° 网格查表（取大角、系数插值）在 0–60° 的比较。结论：联合训练最差，30° 网格不够（数字见 LOG）。
- 页面：研究横轴可选"平均漏极效率"，回退与 CFR 的取值提示，CFR 可当分组控件；`?sweepx=eta` 深链接。
- `cairn/loaded-efficiency-proposal.md`、`cairn/outphasing-load-proposal.md`：status proposed，未实现。测试 150 → 156。

### 8 × 8 负载调制 DPD 对比 + 60° 回退研究（ex10）（2026-11-03）

- `element.pa.backoff_db`：钉住的满刻度抬高这么多 dB（输出功率回退），所有拓扑一样；0 逐位不变（指纹 168 项相同），负值报错。
- `info["efficiency"]` / 报告的 `eta_avg_pct`：polar_tx 的平均漏极效率，按单元平均，标明是匹配负载律（Γ 不进效率）；页面多一张 info 卡。
- ex10：8 × 8 上三方案有 / 无牵引、0° 训练用到 60°；60° 的回退 × CFR 深度扫描带效率代价。结论见 `cairn/load-pull-proposal.md` 末节与 LOG。
- 页面服务器不再为客户端中途挂断打印 traceback（只吞 `ConnectionError`）。测试 147 → 150。

### 代码评审一轮：页面轮询在 −∞ 上停摆的修复、负载牵引少跑一遍、管道竞态（2026-11-03）

- `webhost.dumps`：HTTP 与 Android 桥共用的 JSON 编码器，非有限浮点写成 `"-inf" / "inf" / "nan"`（此前 `scale_db = -inf` 的报告让 `GET /api/jobs/<id>`
  掐断连接、页面不再取行）；`do_GET` 的序列化错误也以 JSON 返回。
- `GET /api/jobs/<id>/rows/<from>`：只回还没看过的行；页面轮询改用它。进程后端在 worker 退出后收完管道里剩余的消息（`done` 不再丢）。
- `ArraySim.run`：只有 per_element + pa_output 需要预跑定工作点的 radiate，其余方案不再多跑一遍（六个组合的 `ys` 逐位不变）。
- `metrics.SEM_TX_POWER_DBM` 取代两处 23.0；`_neighbour_shape` 直接收 `_class_gains` 的 dict。测试 146 → 147；指纹 168 项逐位相同。

### 里程碑 2b：负载调制 PA（ROADMAP A2，按 `cairn/load-pull-proposal.md` 实现）（2026-11-03）

- `loadpull.py`：`LoadPulledDPA` 是 polar_tx `DPA` 的子类，无负载时逐位同原表；有负载时 Rapp 读在 `drive·|1+κ_a Γ|·r`、结果除以 |1+κ_a Γ|
  （耦合波由 `apply_coupling` 之后加上），AM-PM 读在 `r·|1+κ_p Γ|`；`active_reflection` 算 Γ_k = (r_k − y_k)/y_k，包络过零处置 0、|Γ| 截到 gamma_max。
- `ArraySim.radiate`：开关开且有互耦时做定点迭代（默认两轮），单元保留最后一轮的负载作为工作点；`dpd.train` 走同一个 `radiate`，
  所以阵列 DPD 与天线口观测看到的是迭代后的 PA，每单元 DPD 在 PA 前向口看到的是带负载的 PA。`run` 在 per_element + pa_output 时先用无 DPD 的导向驱动跑一次定工作点（其余方案在训练里自己 radiate）。
- 配置 `element.pa.load_pull{enabled false, kappa_amam 1, kappa_ampm 1, iterations 2, gamma_max 0.5, floor 0.05}`，κ 带 assumed 出处；
  开关关、S=0、理想 PA、rfdac / outphasing 拓扑下逐位不变（指纹 168 项相同，测试）。页面的 6 个新控件随开关显隐。
- 示例 ex09、测试 138 → 146 项。数字与被推翻 / 证实的预期见 `cairn/LOG.md`。

### Android 壳：appbridge + 线程后端队列 + android/（2026-11-03）

- `webhost.Api`：把 HTTP 处理器里的分发抽出来，`get / post / call(route, req) -> (code, payload)`，HTTP 与 Android 桥共用一份。
  `JobQueue(backend="thread")`：Chaquopy 没有 multiprocessing，任务跑在线程上，取消在行与行之间协作完成；`execute()` 是两种后端共用的执行体。
- `appbridge.call(route, json) -> json`：永不抛错，坏路由 / 坏 JSON / 库内异常都在带内返回；相对路径落在 `ARRAYTX_HOME`（应用私有目录）。
- `app.js`：`window.host` 存在时所有请求走桥（`onHostReply` 回包），否则 fetch；Playwright 注入假桥测这条路。
- `android/`（Gradle 8.1 / Kotlin 1.9 / Chaquopy 15.0.1 / Python 3.10，assets 直接指向 `src/arraytx/webui`），`MainActivity.kt` 约 80 行，
  WebChromeClient 把页面的 prompt 按默认值确认；`.github/workflows/android.yml` 手动构建 APK（未在此运行）。
- 测试 130 → 138 项（appbridge 4、android 3、webui 1）。ROADMAP C1 关闭。

### 页面：研究按第二个控件分组（双线），中英双语（2026-11-03）

- `sweep_report` / `POST /api/sweep` 加 `group_path` / `group_values`：同一组取值对第二个控件的每个值各跑一遍，行带 `group_value`；
  宿主先把每个组合建成合法配置。页面"按"下拉 + 分组取值，研究图一组一条线（ex06 的相移 vs 真延时），布尔 / 枚举取值用一组一行的格子。
- 双语：静态文本 `data-zh / data-en`，动态文本走 `T` 字典，右上角切换并记在 localStorage；指标名用 spec 里的 zh / en；控件说明保持英文元数据。
- 测试 128 → 130 项。

### 里程碑 2a：矩形面阵、扫描切面、二维互耦邻域；互耦远邻相位改按电长度并加无源性检查（2026-11-03）

- `geometry.ArrayGeometry(n_x, n_y, dx, dy, f0, pattern, plane_phi_deg)`：row-major 单元序（第一行就是原线阵），`delays_s(θ)` 在配置的
  切面里算，一行 + φ=0 走原表达式逐位相同；`LinearArray(n, …)` 保留为一行的构造。`with_plane(φ)` 换切面。所有 beam / dpd / sim 函数签名不变。
- 配置：`array.n_rows`、`array.spacing_y_lambda`、`beam.plane_phi_deg`；analytic / survey 块加 `c1y_rel_db`、`c_diag_rel_db`（assumed，带理由）
  和 `phase_from_distance`。新配置 `configs/fr2_8x8_survey.yaml`。
- 互耦：邻域类 x1 / x2 / y1 / y2 / d1；**物理修正**：远邻的 f0 相位 = c1 相位 + 超出一个间距的自由空间电长度（λ/2 间距的 x2 +180°，
  对角 +74.5°），与 `path_delay_from_spacing` 的"纯延时"一致。此前所有邻居都放在 c1 相位：一行上无源（泄漏增益 0.33），
  8 × 8 上泄漏增益 1.13 > 1，广播向的波束几乎抵消（EVM −5.9 dB）——不是物理，是假设错。`build_coupling` 现在算泄漏矩阵的最大奇异值，
  > 1 拒绝加载。指纹：168 项中 81 项变（analytic / survey 的互耦矩阵及其下游；锚点、单元抽取、导通输出不变），
  4 单元 survey 的波束指标移动 ≤ 0.05 dB（30° ACLR1 −37.313 → −37.310，阵列 DPD −43.743 → −43.702）。
- 示例 ex08，测试 122 → 128 项（`tests/test_planar.py` 5 项 + ex08 冒烟）。

### 页面上的扫描研究 + 历史持久化（2026-11-03）

- `guiutil.sweep_report` / `POST /api/sweep`：一个控件 × 取值列表，每点一个 ArraySim（经 `values_to_config`，其余叶子不动），逐行回传；
  宿主先把每个点建成合法配置再排队。页面"扫描研究"栏 + 指标随取值的图（数值取值跨 ≥ 20 倍用 log2 轴，布尔 / 枚举用格子），边跑边画。
- 最近 12 条报告存 localStorage（按端口），刷新恢复并标 ↺。测试 119 → 122 项。

### 工作台 GUI：一份单页（桌面应用窗口 / 浏览器 / 手机宽度），标准库宿主，子进程队列（2026-11-02）

- `guispec.py`：控件 = `form_fields()` 的每个叶子（分组、单位、取值、显隐规则、出处），指标按域（ota / info / diagnostic）声明，
  图按种类声明；`values_to_config` 走 `config_from_dict`，GUI 改过的 survey 数字降为 assumed 并注明；`to_yaml` 写回 `{value, source, ref}`，载回同值同出处。
- `guiutil.py`：`run_report` / `scan_report`（一个 ArraySim 跑 scan_deg × 方案，逐行回传）：OTA 波束 + 旁瓣、per-tone EVM、导通诊断、
  三张图的数据、引擎行、可复现卡（seed、配置 sha256、vendored pin、等价调用）。`direction_scan` 用单元信号的 Welch 分段按方向合成，
  与逐方向合成远场的精确路径 ACLR 差 < 1e-4 dB、方向图差 < 0.01 dB，每份报告的绘图数据 10.9 s → 0.8 s（全尺寸）。
- `webhost.py`：`GET /api/spec|config|jobs`，`POST /api/validate|save|run|scan|jobs/<id>/cancel`；每个任务一个 spawn 子进程，取消即终止；
  POST 要 `X-ArrayTX` 头；绑 127.0.0.1；`arraytx-gui` 开 Chromium 系应用窗口，关窗口即停（照 polar_tx `webhost`）。
- `webui/www/`：无外部库的 HTML / CSS / JS + 内联 SVG 图；≤ 760 px 底部导航。设计取自本会话的两组效果图（Fable web 为主，
  Opus 的扫描表驱动图、可复现卡、全宽引擎横条、模板"非一致性条款"标注）。
- CI 加 `test-gui`（Playwright + Chromium，`ARRAYTX_REQUIRE_BROWSER=1`）。测试 97 → 119 项。ROADMAP C1 改写为剩余宿主。

### B6 了结：时钟剖面的离散杂散注入共用 LO（2026-11-02）

- `lo.py`：`ClockProfileLO.spurs_at_carrier()`（dbc 是单边带杂散电平 → 峰值相位 2·10^(dbc/20)，乘 f_c/f0；频偏不变）、`spur_rms_rad`、
  `spur_phase_rad`。`element.py`：链输出乘 exp(jφ_spur(t))——polar_tx 把 LO 相位加在 DPA 的相位输入上、DPA 的 AM-AM / AM-PM 只看幅度码，
  所以 LO 上加相位与输出旋转是同一信号（测试对比"把相位加在驱动上"：差在 DTC 重量化，< −40 dB）。
- `seeds.py`：`lo_spurs` 流追加在两个元组末尾（spawn 按索引，既有流逐位不动；指纹 168 项相同）；`element.lo.spurs` 开关默认开，关时照抽再置零。
- 示例 ex07（9 个带杂散剖面，关 / 开，无 DPD 与阵列 DPD）与 3 项测试。数字见 `cairn/LOG.md`。测试 93 → 97 项。

### ex06 单元数扩展：斜视何时进波束 EVM；`apply_coupling` 改按非零对累加（2026-11-02）

- `beam.py`：`beam_response`（相移导向下波束方向看到的线性频响 H(f)，Dirichlet 核）、`squint_evm_closed_form_db`（scalar 均衡残差）、
  `beamwidth_3db_deg`、`tone_frequencies_hz`。ex06 扫 n = 4…128 × 0/30/60° × phase/ttd，scalar 与 per-tone 两种均衡口径。
- `coupling.py`：`apply_coupling` 不再构造 (N, n, n) 稠密矩阵（64 单元 8 符号要 9 GB），改为只对非零 S_kj 对累加，实部虚部分开累加
  以复现 numpy 复数 einsum 的位序——指纹 168 项逐位相同，另有测试钉住；64 单元冒烟一次 run 15.2 s → 2.3 s。
- 结论与数字见 `cairn/LOG.md`；`cairn/architecture-invariants.md` 的"斜视不进 EVM"改为随 n 的陈述。测试 88 → 93 项。

### 换 pin 到 polar_tx@008cc90：四处修正回馈上游后，FR2 波形改用 polar_tx 自己的数字表（2026-10-13）

- polar_tx 侧（其开发分支）：NR 400 MHz 数字表、`nr_dtc.fs_bb`、`CartesianTX` 可钉满刻度、抖动"抽了再置零"。
- 本库：vendor 整体到 008cc90；`standards.py` 的 FR2 波形改用 `nr_waveform`；rfdac 拓扑允许 DPD；ROADMAP B1 删、B3 改。
- 指纹换 pin 前后 168 项逐位相同。

### 共用 LO 接真实时钟剖面：pll_simulator 的 18 个预设随包提供，EVM / ACLR 随 LO 扫描（2026-10-13）

- `src/arraytx/data/clock_profiles/`：pll_simulator@00e48a2 用自己的 `export --clock-profile` 导出的全部 18 个预设（文件内 `source:` 行带提交号），未经编辑。
  config 里 `element.lo.clock_profile: "bundled:<preset>"`，或相对 config 文件的路径。
- `lo.py`：`resolve_profile`、`list_bundled`、`rms_phase_rad`（可按 DTC 的锁定近似在环路带宽以下压平）。剖面按 (f_c / f0)² 换算到载频。
- 示例 ex05 与 5 项测试。数字见 `cairn/LOG.md`。
- 为什么：FR2 链的 EVM 完全由 LO 决定（上一条 LOG），而共用 LO 这条路此前只用合成夹具测过。

### 里程碑 1：4 单元 FR2 线阵、三种互耦来源、三种 DPD 方案、OTA 指标（2026-10-13）

**做了什么**

- 新库骨架：Project Cairn（AGENTS.md 六条铁律、ROADMAP 只写没做的、`cairn/LOG.md`）、CI（lint / test 3.10–3.12 / 示例冒烟 / vendor 漂移 `--strict`）。
- `src/arraytx/vendor/polartx`：polar_tx@8a10480 的 `src/polartx` 去掉 GUI 面后原样 vendor（86 个文件，83 verbatim，3 个沿用 polar_tx 的 extended/extracted）；
  pll_simulator@00e48a2 的 `export/clock_profile.py` 单独 vendor（polar_tx 的 pllsim pin 不含它）。`tools/vendor_check.py` 从 polar_tx 改编，只剥两行归属头。
- `config.py`：单一 YAML 真值 + 每个数字的 provenance（survey 块无 ref 不加载）+ 表单字段声明（给以后 GUI）。
- `standards.py`：`fr2_nr400`（28 GHz / 400 MHz / 120 kHz / 264 RB，TS 38.101-2 出处）与 `sub6_nr100`（polar_tx `nr_dtc()` 原样，回归锚）。
- `seeds.py` / `element.py` / `lo.py`：`SeedSequence` 派生每单元每损伤独立流；单元链经 polar_tx 预设工厂建、CFR 外移、包络满刻度固定（DPD 不改工作点）；
  `lo_pn_seed` 共用 LO；时钟剖面经鸭子类型适配器注入。
- `geometry.py` / `beam.py`：频域逐频点远场合成（斜视真算）、相移 / 真延时导向、斜视解析式、最高旁瓣方向。
- `coupling.py` / `touchstone.py`：analytic / survey / touchstone 三来源同一 `CouplingMatrix`、同一 `apply_coupling`；S=0 原样返回；.sNp 读写回读逐位。
- `metrics.py` / `dpd.py` / `sim.py`：OTA 与导通两域指标；none / per_element（导通口 ILA-GMP）/ array（远场 ILA-GMP）；`ArraySim.run_matrix`。
- 示例 ex00–ex04、`tools/fingerprint.py`（record / compare）、74 项测试。

**为什么这样做**

- 单元链不重写：polar_tx 的链是基带等效、增益归一的，直接当 PA 输出进互耦和远场；1 单元 S=0 与 polar_tx 逐位相同是全库的锚。
- CFR 外移与 fs_scale 固定：polar_tx 每次 run 按峰值重新归一化包络，DPD 扩展峰值后工作点会漂移，所以先跑一次参考再钉死。
- 互耦只做线性泄漏：PA_DPD 的 PA 无负载依赖，其 ROADMAP 也没有 load-pull 条目，不在这里编负载调制。

**里程碑数字**（survey 互耦 −16 dB，波束方向 OTA ACLR1，dBc；8 符号全尺寸）

| 扫描角 | 无 DPD | 每单元 ILA-GMP | 全阵列 ILA-GMP（OTA） | 旁瓣方向 无 / 每单元 / 全阵列 |
|---|---|---|---|---|
| 0° | −37.8 | −45.5 | −45.5 | −35.7 / −38.7 / −38.4（+47.1°） |
| 30° | −37.8 | −45.5 | −45.4 | −38.0 / −42.4 / −41.8（−13.4°） |
| 60° | −37.7 | −45.4 | −45.3 | −38.1 / −42.3 / −41.4（+7.7°） |

全阵列 DPD 追回 7.6–7.7 dB；analytic 与 survey 之差 ≤ 0.01 dB；互耦→0 时两种 DPD 差 0.09 dB；带边斜视与解析式误差 0.00 %。
默认 GMP 是无记忆 7 阶（7 系数）：扫描表明这条链几乎无记忆，记忆抽头只伤 ACLR2（`cairn/LOG.md`）。
被推翻的判断与原因见 `cairn/LOG.md`、`cairn/architecture-invariants.md`。
