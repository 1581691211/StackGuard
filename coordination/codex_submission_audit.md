# StackGuard 竞赛提交独立审计（Codex，2026-12-18）

## 0. 评委结论与审计范围

**结论：当前稿件未达到 100% 数字与证据口径一致。** 项目最有竞争力的证据是方向反例、可证明的准静态下界、原生 MATLAB 求解、Simscape 失效复现和 UR10e 放置决策的组合。最容易失分的是将模型间一致性、仿真拒绝率或真实订单尺寸数据误解为工业级安全验证，以及 GenAI 单种子结果的因果归属。本次新增 BED-BPP 证据可以补足外部数据验证，但其负面及混合结果必须一起呈现。

审计对象为 `SUBMISSION_README.md`（下称 R）和 `docs/VIDEO_SCRIPT_3MIN.md`（下称 V）。以用户指定的五份 JSON 和 `lead_global_audit.md` 为主，补读 Stage 1 JSON、独立保持集归档、协议、清单、诊断记录和对应源代码以核对无法由五份主 JSON 定义的数字。采用只读 Python JSON 解析与重算、源代码核对及官方网页核验。未再运行 MATLAB、未重新抽样、未读取或纳入正在执行的 Track C v2 结果。结果为归档一致性审计，未独立重跑全套实验。基准 HEAD `dc215d961a402e9ea1d1f6beb77ca3abb1fd20b9`，工作区存在其他执行者未提交的改动。

官方 [Challenge 页面](https://www.mathworks.com/academia/students/competitions/student-challenge/global-student-challenge.html) 已核验六项权重，与用户指定的 100 分制一致。平分时依次比较 Depth、Utility、Originality。官方 [Project #254 原题](https://raw.githubusercontent.com/mathworks/MATLAB-Simulink-Challenge-Project-Hub/main/projects/Adaptive%20Palletizing%20with%20Simulation%20Optimization/README.md) 建议 Sim3D 场景、可变箱参数、布局和轨迹规划、Simulink 控制集成以及 URSim/RTDE 部署路径。当前采用 Simscape + Robotics System Toolbox 是有效的研究实现路线，仍需准确披露和原题完整集成的差距。

### 暂定模拟评分（基于现有材料，视频仅评价脚本，非比赛官方实际得分）

| 维度 | 当前估分 | 主要得分证据及当前扣分点 |
|---|---:|---|
| Depth | 17/20 | 原生 LP、SOCP 保持集、解析自检、3D 校准、机器臂决策均有实测归档。E2 口径矛盾、E6 未达标、碰撞检查容错及模型适用域待澄清。 |
| GenAI | 14/20 | 冻结的结构化失效假设确实进入可运行实验，发现 6/8 家族。单种子、25% 近重复、基线搜索空间不均衡，缺少同后端归因。 |
| Utility | 10/15 | 在线预测与证书结合；已取得 BED-BPP 外部订单前缀数据和参数敏感性结果。尚无实物、实际节拍或全订单外部基准；OOD 与 BED-BPP 存在代价。 |
| Originality | 12/15 | 方向采样反例、质量区间削减与动力学校准、带证书的反例发现组合有研究辨识度。单独凸几何下界及接触力 LP 不宜宣称首创，近邻对比须引用原文。 |
| Code & Docs | 11/15 | `.slx`、种子、JSON、复现脚本齐备；英文首页尚缺目录/依赖/外部数据运行方式，数字和术语有待纠正，公开可访问性未确认。 |
| Video | 12/15 | 分屏方向反例和实际拒绝/替代布局有强视觉叙事；脚本尚未实录，数学与安全措辞以及 GenAI 镜头需要精修。 |
| **总计** | **76/100** | 现阶段保守估分。改正表达和补入已完成证据可直接改善多个维度，Track C v2 结果另行评估。 |

## 1. 逐项核数表

判定说明：✅ 原值一致或正常舍入；⚠️ 数字成立但口径、出处或表述需要修订；❌ 实质偏差；➕ 关键遗漏；○ 展示计划/标识，无实验 JSON 对应。下列按原稿出现顺序覆盖数值、百分比、阈值以及反复出现的同一数字。容量单位 `g` 为重力加速度的倍数。

### 1.1 R 标题、概览、四支柱与 Stage 1/2（V 对应 0:00–1:40）

| 稿件位置及数字 | 归档/复核原值 | 判定与建议 |
|---|---|---|
| R 标题 / V Target：2026、#254；R 四支柱、0°/90°/180°/270° | 官方项目标题及编号正确；四支柱为架构划分，轴向定义与代码一致 | ✅/○。不写成 MathWorks 已批准该方案或已完成全部原题环节。 |
| R §1：41.4%（`1/cos 45°`）；V Hook：up to 41% | `sec(45°)-1=41.421356%`，凸可行域方向采样的理论上界；`diag_band` Stage 2 SOCP `0.262499988/0.194454358=1.349931`，实测慢斜坡 `0.262499988/0.211772950=1.239535` | ⚠️ 必须三分：理论最坏 **41.4%**；该样例准静态 SOCP **35.0%**；该样例 3D 慢斜坡 **24.0%**。`1/cos 45°` 是比值而非百分比。理论紧性针对凸集采样界，若称特定物理箱堆达到 41.4%，须另给可复现实例和误差。V 先给现场反例，再用 “The theoretical worst-case directional sampling error is 41.4%.” |
| R 架构 `M·cos(Δ/2)`、16-cone；V 16 directions | `stackguard_gate_lp.m` 内接 16 射线，方向间隔由传入角度决定；16 方向 `Δ=22.5°`，8 方向 `Δ=45°` | ✅ 数学界成立于凸可行域且均匀覆盖整圆等条件。明确区分摩擦锥 16 射线与角度采样 16；机器人候选门控实际使用 8 方向、16 射线。 |
| R 支柱 LP parity `≤7.23e-13 g`、`0.066 s`/16；V 数学段 `7.23e-13` / `≤7.2e-13` / `1e-13 g exactness` / 66 ms | B `lp_parity`: `bridge_1` 7.230882559e-13、0.081669 s；`diag_band` 3.033129303e-13、0.066352 s。脚本对比 `mp.radial_inner16` | ❌ V 写成 direct Clarabel circular SOCP parity 是错误的比较对象。它是 MATLAB `linprog` vs Python **相同内接多面体 LP** 的最大数值差；圆锥 SOCP 是独立夹逼验证。上界建议 `≤7.24e-13 g` 或 `≈7.23e-13 g`，`≤7.2e-13` 严格不成立；不能说物理 `exactness`。显示 diag 66 ms、另一布局 82 ms。 |
| R 支柱 256 held-out direction solves、732 witnesses、`≤8.88e-16` | `experiments/v10_independent/README.md` 两网格各 128（同 10 几何、8 个静止可行 × 8 方向 × 内外锥）；`witness_check.json` 732、8.881784197e-16 | ✅/⚠️ 256 为方向/锥求解组合，16 个角度采样来自同组几何；勿称 256 独立布局。残差用 `≈8.88e-16` 或 `≤8.89e-16`。补充每网格 1280 个角点圆锥 SOCP 夹逼容差 2e-6 g、2 个部分角点静止不可行一致拒绝。 |
| R 支柱 `4-corner`、`Spearman ρ=1.000`、`MaxStep/2 ≤1.02%`、16-dir | Stage 2 `gates` ρ=1，max step diff 1.0225472759556937%；Part B 16 + 8 方向 | ⚠️ 严格 `≤1.02%` 或 V “under 1.02%” 不成立。改 “maximum 1.03%” 或 “about 1.02%, below 5%”。Stateflow 工具在 `build_simscape_stack.m` 通过 EMChart 写 MATLAB Function 波形，避免暗示有独立机器人 Stateflow 控制器。 |
| R §2：MATLAB Online R2026b Update 2 | Stage 1/2、B/C `matlab_version=26.2.0.3468271 (R2026b) Update 2` | ✅。这里的“实测”指真实执行软件仿真。 |
| R §2.1：4-corner，`ode23t,k=5e6, ζ=.4, v_th=1e-4, MaxStep=1.5e-4` | Stage 2 `config` 全部一致，`g=9.81, RelTol=1e-6, AbsTol=1e-8` | ✅ 用作 **Stage 2** 参数，勿暗示 Stage 1 所有自检都采用 5e6。 |
| R SC1：`k={1e5,1e6,1e7}`、`v_th={1e-5,1e-4,1e-3}`、0.62% <2%、133.25 mm、+0.02%–0.72% | Stage 1 `sc1.runs` 实际 5 个单因素组合（3 个 k 固定 v，3 个 v 固定 k，共用中心点）；spread 0.62065887%，slip err 0.01706986%–0.72378571%，theory 133.25 | ✅/⚠️ 不是 3×3 九格全因子。绝对 onset 比理论 0.5g 高 3.91–4.53%（用 5 mm/s 阈值），0.62% 是参数变化的 spread，不能替代绝对误差。 |
| R SC2：0.2543g / +1.72% / 0.2500g；2.0°、0.11271s(k=1e6)、0.11267s(k=1e7)、0.04% spread、0.11706s | Stage 1 `sc2a` 0.254296875g、1.71875%；`sc2b` 0.112707295、0.112667005s；理论 0.11706s，偏差 −3.718%/−3.753% | ✅；同时写明 Housner 绝对偏差和解析门槛 ±6%。 |
| R “passed mandatory analytic gates” / V “After passing analytical ... self-checks” | Stage 1 SC2c 脉冲冲量 0.55918 vs 0.5066m/s（+10.38%，有限脉冲且可能滑移），SC3 `edge_0_m20` 明确 `pass=false`，slip 0.7074mm > 0.2mm；其后提高刚度 | ⚠️ 只称选定 SC1/SC2a/SC2b 自检通过；披露 SC2c 的诊断与 SC3 初始失败。SC3 的弹性位移解释属机理解释，不能把原 `pass=false` 改写成通过。 |
| R Stage 2 4布局×3质量点、慢斜坡与 0.2s pulse | `partA_matrix` 12 个布局×质量点最弱方向条目 + 4 个 `socp_worst` 轴向条目，共 16 行，每行两波形；源代码短脉冲为 0.2s half-sine | ✅ 补明计数，16 行不是 16 个独立几何或方向。 |
| R/V E1：低于 0.90·disk_lower 无假安全，min ratio=1.000，0 violations | `E1_min_ratio_disk_lower=1.0001283913, E1_pass=true`；直接从 16 行重算吻合 | ✅/⚠️ 约 1.000；0/16 次表格阈值低于所定义的 gate（`0.90`），不能宣称任意方向/质量/波形零假安全。 |
| R/V E2：`[0.90,1.15]·SOCP`、100%、16/16、PASS | `gates.E2_bracket_frac=1`，按 `evaluate_gates()` 的逐方向 `ramp_ratio_socp∈[.90,1.15]` 重算 16/16；但 `PROTOCOL.md` 原写 `[disk_lower,1.10·disk_upper]` 且≥80%，对原 16 行**按字面**重算 13/16=81.25%；运行日志又打印 `[.95,1.15]·SOCP` | ❌ **预注册口径冲突**。执行统计 100% 正确，不能冠以原预注册 E2。原口径的 13/16 是对 Part A 行的诊断性重算，原协议若要求不同方向集合须按其锁定版本单独解释，勿宣称全部极坐标方向通过。报告两口径及来源，标明流程偏离。视频只展示 “16/16 matrix cases within 0.90–1.15 × directional SOCP; See protocol deviation.” |
| R/V E3：4-layout rank Spearman=1.000、edge_0_m20 最弱 | `gates.E3_spearman=1,E3_same_min=true,E3_pass=true`；代码仅选 `socp_worst` 且 `is_weakest` 四行 | ✅；门槛 ρ≥0.80 且最弱一致。V 的 “across all 360 degrees with Spearman 1.00” 混淆了四布局排序与极坐标评估，必须拆开。 |
| R/V MaxStep/2 75µs vs 150µs、0.47–1.02%、<5% | 四布局 `pct_diff` 0.46875%、0.46875%、1.022547%、0.46875%，`conv_pass=true` | ✅ 正常舍入，严格上界修成 1.03%。只从单次步长减半判断这四个阈值的敏感性，不能说整个 3D 接触模型已收敛到真实物理。 |
| R Figure 1：diag 16方向、bridge 8方向、360°、0.263g/0.195g、135°/315° | Part B 同名字段：0.262499988g / 0.194454364g；diag ramp 0.212229–0.587341g；bridge 0.659257–0.751562g；135/315°弱方向吻合 | ⚠️ 统一使用 `0.2625 g` 与 `0.1945 g`，避免 0.195 粗舍入。曲线跨 360°由离散点连线；`sim_ramp/socp` diag 1.0383–1.0914、bridge 0.9852–1.0117，存在系统偏差，不能称完全重合。 |
| R Figure 2：0.2s pulse、0.85·disk_lower | Part A/B pulse、Part D 两布局 amplitude / disk_lower=0.85；N∈{1,3,5,8,10} 共 10 行全部 `settled` | ✅ 实际执行；⚠️ 原协议写 0.8·disk_lower、edge 单布局，记录为已执行 0.85 与新增 diag 的方案差异；N 不是 1..10 每个整数。有限脉冲存在惯性储备，不能推广为动态“安全上限”。 |
| R §4.1 E6：1.240 <1.25、3.2mm、约9%偏移、轴/斜比 1.350 vs 1.350 | `E6_diag_ratio=1.23953502354,E6_pass=false`；Part A `0.262499988/0.211772950`；`0.285878893/0.211772950=1.349931`；SOCP `0.262499988/0.194454358=1.349931`。fixtures `diag_band.contact_sphere_radius_m=.0032` | ✅ E6 未过必须保留。⚠️ `~9% uniformly across all angles` 过强：Part B 相对偏移 3.83%–9.14%，轴/斜约 8.91%；球半径是有效接触几何变化的合理解释，尚无半径独立扫描证明全部偏差因果。建议 “E6 missed by 0.0105; the contact proxy is a plausible contributor.” |
| R/V Hook：0/315°、0.23g、0.04°/10.21°、111.7mm、0.263g | Stage 1 `sc4_diag_smoke`：0.04082056°、0.414515mm、未 topple；315° 10.213191°、111.678301mm、`toppled=true`；`run_simscape_stage1.m` 为 `ramp_hold` | ✅；统一轴向分屏标 `same ramp-hold, 0.23g`。术语为模型判定 toppled/大位移；不要暗示实物倾覆或短脉冲。 |

### 1.2 Track B（R §2.2 / V 2:20–2:50）

| 稿件数字或门槛 | B JSON 原值或源码 | 判定与建议 |
|---|---|---|
| 35.4s，bridge LP 7.23e-13g，diag 3.03e-13g/0.066s/16 | `total_elapsed_s=35.391685`；两条 `lp_parity` 如上 | ✅ 正常舍入；35.4s 是实验运算总时长，非生产节拍。 |
| 6 variable-size boxes、`a_req=.25g` | `ur10e_6box` 6 条，1–4 同尺寸不同质量，5/6 尺寸不同；代码 aReq 0.25g | ✅ 6 箱、3 种尺寸。预设有限候选示例，Box 5 有两候选。 |
| `0.00mm IK error, 0 collisions` | 六箱最大 `ik_pos_err_mm=3.49914428e-5 mm`；6 个 `collision_detected=false`。当前可读脚本每3个样点检查一次、`IgnoreSelfCollision=on`，环境仅之前箱与托盘且箱尺寸缩小4mm，`catch` 忽略检查异常 | ⚠️ 0.00mm 是显示精度，不是零误差；写 “max waypoint IK error <0.001 mm; no collision flags in sampled checks”。JSON 未记录成功调用数，当前脚本不能排除检查异常被吞；不能称严格全轨迹无碰撞，更不能宣称机器安全。 |
| 末端加速度 0.034–0.064g | min 0.03363605，max 0.06399214；代码对 `trapveltraj` 样点 FK 作二阶差分 | ✅；是轨迹计算值，无加速度计实测。机器人末端加速度与搬运中托盘外部惯性荷载不是同一输入。 |
| Box 5 候选1 0.1540g <0.25g，候选2 0.5543g；V .154/.554 | `rejected_candidates=1,rejected_cert_g=.1539799221,accepted_cert_lower_g=.5543277195` | ✅；真实触发代码门控，从预设候选 1 选择候选 2。无需将其说成自动生成新布局或对实机重规划。 |
| 末态6箱 `0.25g/270°`，tilt .003°、slip .03mm SURVIVED | `final_6box_simscape` .25,270,.002706067°, .03103718mm, survived=true；源码 `wave_type='ramp_hold'` | ✅；单方向慢斜坡验证；V 中 `.slx` 对应末态接触模型，UR10e 机器人轨迹应使用 Robotics Toolbox 图/录屏，不能让评委误以为该 `.slx` 内有完整机器人动力学控制。 |
| hero before `.2625g/.1907g`、315°@.23g、6.64°/72.4mm TOPPLED | `hero_diag_replan.before_*` .26249999999988g/.19071797873g/6.641419274°/72.44622062mm | ✅；按代码示例 >5° 标记前次倾覆，但大倾角和位移未直接证明全倒，建议用“large tilt and slip / configured failure criterion”。阶段 1 的 10.21°/111.7mm 是另一运行，勿在 hero 前后结果中混用。 |
| hero after `.3923g`、+105.7%、0.00°、0.0mm；V 证书 double / zero tilt | `.39231411216g`; `100×(after/before−1)=105.70379%`; `after_max_tilt=.001861549°`,`after_max_slip=.02798860mm` | ✅ 数字舍入；⚠️ 说 2.06×，仍有约 .002°/.028mm；V “zero tilt”改 “negligible tilt”。**两次输入是 ramp_hold**（源代码），R/V 的“identical pulse”有误。用同一 315°、0.23g ramp-hold。 |

### 1.3 Track C v1（R §2.3/§4.2 / V 1:40–2:20）

| 稿件数字或门槛 | C JSON 原值 / 独立重算 | 判定与建议 |
|---|---|---|
| 96 runs、4 methods、24/method、253.0s、seed=2026121802 | `all_runs` 96 行，每法24；`seed=2026121802`，`total_elapsed_s=252.976231` | ✅ MATLAB 软件真实运行，非实体实验。 |
| `a_frac∈[0.65,.98]`，名义 M4 内；12 冻结假设，12 refinement | 96 行实际范围 `[.6553144851,.98]`，全 valid；`genai_3d_hypotheses.json` 12 条，预算12+12，协议先冻结 | ✅ 搜索域与样本均满足，但这里使用名义 `all_low.axis4_min_socp`，其他质量/摩擦变化可能单独导致失效。不能归因全部为方向采样。 |
| Random_LHS：2/24 (8.3%)，2/8，.901，2/2 (100%)，0 dup/0 invalid | summary 与逐行聚合一致；min=.9011027224 | ✅。 |
| Adaptive_BO：12+12、1/24 (4.2%)，1/8，.843，1/1 (100%)，1/0 | min=.8428329178；逐行计数一致 | ✅；`Adaptive_BO` 是代码标识，实为自适应 elite exploitation mutation；没有看到高斯过程、采集函数等标准贝叶斯优化，展示名改为 Adaptive Search。 |
| Physics_Rules：11/24 (45.8%)，3/8，.850，11/11 (100%)，0/0 | min=.85，逐行一致 | ✅；规则未包含 `ratchet_5`（仅 ramp/half-sine），导致家族覆盖对比存在生成器搜索支持域差异。 |
| GenAI_Hybrid：14/24 (58.3%)，6/8，.820，14/14 (100%)，6/0，6/24=25% <30%；2× families | min=.82，14 failures、6 `(layout,mode)` 键、6 near-dup、0 invalid；覆盖 6/8=75% vs 3/8=37.5%，比 2× | ✅ 精确；“distinct failure families”是粗分类，不是六个独立物理机制或六组统计独立样本。`TRACKC_PROTOCOL.md` 原 kill gate `>30%`，25%通过旧门槛，新用户目标 `<10%` 仍未达。六次重复来自整个方法累计，未经按 source 分解勿称均来自 refinement。 |
| V five-pulse diagonal ratchet / lead 180° topple | C `GenAI_Hybrid` 第9次 `diag_band`,315°,ratchet_5,a_frac=.96,179.94334°；第11次 bridge_1 179.94312°。`.820` 最深样本却是第1次 H01 慢斜坡 **slipped**；Random_LHS 第3次也发现 5-pulse diag topple | ✅/⚠️ 视频可展示真实多脉冲效应及 JSON rationale，但不要把最深越界与 180° 倾覆当同一事件，也不要说仅 GenAI 发现了棘轮。 |
| R/V “100% prevention”, 28 collapses/28 caught；`min(disk_socp_lower_32(socp_worst),.80·μ)` | 2+1+11+14=28，逐行 `failed && sg_caught` 全28；mode 实为18 `toppled` +10 `slipped`。代码 `sgCaught=(aPeak_g>certRobust(layout))`，定义一致 | ❌ 28 是失效运行，非全倾覆、非28个独立事件；“prevention”应为 **28/28 discovered simulated failures would have been rejected**。共有 71/96 被门控，43/68 未失效运行也被拒绝（63.24%）；GenAI 自己 24/24 被拒绝。说明保守性/条件化召回，不代表100%准确率或已闭环防止全部事件。`min` 摩擦标量上限并不自动证明降摩擦后多接触力均衡仍可行；须在降摩擦及质量集合上重新求下界才可宣称完整鲁棒性。 |
| R §4.2：单种子，≥5 seeds，<10% near-dup；lead p≈.5 | 当前一轮；14 vs11 的表面两侧 Fisher exact p=0.56392349（2×2 独立样本近似，适应性/重复破坏独立性） | ✅/⚠️ 建议报告 +12.5百分点的描述性差值与未建立显著性；不能把 Fisher 近似当正式试验推断。`≥5` 和 `<10%` 是后续预注册目标，当前 v1 不通过新去重目标，未将 v2 成绩计入。 |

### 1.4 在线合成基准（R §2.4/§4.3，V 结尾）

| 原稿数字或门槛 | O JSON 或补充归档 | 判定与建议 |
|---|---|---|
| 144 synthetic orders =96 +48，seed90254 / 2026121899，672 boxes | 逐行 `v10_online_results.jsonl` 有96/48条，672/336箱；seed 与评估源码吻合 | ✅；144 总计1008箱。无真实未来订单信息，测试按 current item 输入、抽样假想下一箱。 |
| 16/96 over-volume、52/96 offline-feasible ceiling | `diagnosis08.jsonl`: 16 volume、28 no_supported_path、29 witness；旧策略成功23，故23+29=52；`diagnose08.py` 使用固定输入序、网格、支持≥60%、允许平面旋转、无回搬的几何搜索，完整路径另检查静止平衡 | ✅ 数值；⚠️ 52/96 是**在既定候选规则、固定序列、离线预知条件下**的可行完整路径上界（并有52个成功/见证），非全工业码垛理论上限，也非满足 0.25g 门槛的上限。可说“offline diagnostic ceiling under the same placement rules”。 |
| 36/96，69.2% of52，484/485 | `v10_cert_forecast` 36、484；`v09_forecast` 36、485；36/96=37.5%，36/52=69.23077% | ✅；绝对完成率37.5%必须和分母52一起展示，484/672=72.02% vs485/672=72.17%。不能说69.2%订单完成。 |
| `+0.00631g (95% CI [+0.00156,+0.01280])` | paired prefix `[.00631232217,.0015587942,.01280323906]`，4k bootstrap | ✅ 对照 V0.9 forecast，完整最终栈 paired +.00693475g CI [.00179755,.01361066]。共同前缀指跨四策略共同装载长度的堆栈证书，非每一步最小安全裕度。 |
| `p05 +7.4% (0.1706→0.1833g)`，.096 s/order | `.17060499043→.18332965600`，精确重算 +7.45855%，常规一位小数为 **+7.5%**；时长 .096382706 vs .056882480 | ❌ 7.4% 使用先舍入的端点计算，和归档未舍入值不完全一致。会议/视频统一 `+7.46%` 或 `+7.5%`，给出相对变化；运行代价约1.69×，不说“tail safety”实测安全。 |
| OOD +13.3% (.1632→.1849g) | `.16324556397→.18488615341`，+13.25646%；mean prefix paired +.00560775g CI [0,.01310195] | ✅；➕ OOD 完成从12/48降至11/48，装载224→222，时长 .08245→.16382s（约1.99×）。CI 包含零，区别于96组；p05是描述性尾部分位数，OOD 最小证书只从 .14639g 升至 .14779g，96组最小证书仍为 .09700g。 |
| R §4.3 V0.9 commit `b13b47a`、V1.0 candidate | `AGENTS.md`、lead 决策一致，V1.0 尚待晋升裁决 | ✅；BED-BPP 已有归档，要更新“planned next”状态但维持候选说法，不能自动将归档完成等同通过晋升。 |
| 0.25g 策略下限（隐含于架构/对照） | `v10_cert_forecast` 实作 `req_floor=min(min_floor,base_cert-1e-8)`，没有合格候选时 fallback base | ⚠️ 在线策略是相对基线的软下限，非所有布局硬性 ≥0.25g；B 演示才是硬门控。须区别这两个实现和 C 压力测试的模型特定门槛。 |

### 1.5 BED-BPP 已完成，R/V 均遗漏（必须补入 R §2.5 与 V 结尾）

**归档 BPP** `experiments/v10_bedbpp/bedbpp_summary.json`、`bedbpp_results.jsonl` 及 `bedbpp_order_manifest.json`。逐行检查64条结果且64个测试 ID 与256个先验订单 ID 唯一、互不相交。数据来源、项目协议和未改动的归档校验值见文末。官方站报告 10,003 个订单、原订单平均43±14件。本文只截取满足 Euro-pallet 和前8箱尺寸/正质量筛选的 **4529** 个合格订单中的64个，另取256个作先验。抽样种子2026121801。512个测试箱（64×8），原尺寸向上量化到200mm 网格，托盘4×3×6（800×600×1200mm 的项目网格），实际质量保留至小数4位，预测先验只用尺寸、质量占位1。不得称64个全长实际订单，也不得称 BED-BPP 官方排行榜结果。官方数据页要求引用，未发现独立原始数据再分发许可；按现有协议只发布清单、脚本与汇总，保留来源 DOI。数据页与论文：[Dataset](https://floriankagerer.github.io/dataset/)、[Kagerer et al., IJRR 2023](https://doi.org/10.1177/02783649231193048)。

| 64 个真实订单前缀上的策略 | 完成 /64 | 装载 /512 | Prefix mean / p05 (g) | Final mean / p05 (g) | 平均 s/order |
|---|---:|---:|---:|---:|---:|
| v09_reserve | 26 | 417 | .36339 / .24652 | .35702 / .24652 | .70699 |
| v09_forecast | 26 | 421 | .33896 / .23294 | .33789 / .22918 | .02765 |
| v10_cert_reserve | 26 | 417 | .36339 / .24652 | .35702 / .24652 | 1.30881 |
| **v10_cert_forecast** | **26** | **420** | **.34158 / .24520** | **.34050 / .24520** | **.06124** |

四法完成率均40.625%；V1.0 forecast 对 V0.9 forecast 少1箱（420 vs421），prefix p05 +5.26%，final p05 +6.99%，mean prefix paired +.00262372g (95% CI [0,.00697288])；final +.00261526g (CI [0,.00719637])。总实验104.54456s。相对 V0.9 Reserve，V1.0 forecast 多3箱，但 prefix paired −.02180582g CI [−.03724462,−.00982470]，证书均值和 combined worst 均较差。各方法最大 `M4−M16=3.330669e-16g`，大于1e-3g的次数均0，**此类宽扁、较规则的商超箱投影中全向重评分未体现明显方向漏检价值**。这只是本样本和量化机制的观测，尚无原尺寸宽高比分布统计支撑所有 BED-BPP 或真实商超箱必然属于这一 regime。把它写成适用边界与证书保守性/预测折中，而不是宣称广泛实证 superiority。

固定每种策略在名义参数下已生成的最终堆栈，重评6种参数设定。μ=0.75名义，μ−20%=0.60、μ+20%=0.90；upper-heavy 为底层×0.80、上层×1.20，lower-heavy 反向，combined worst 为 μ=0.60 加 upper-heavy。质量组模式共2种、摩擦三档以及组合中的一个最不利预设，不等于枚举所有独立±20%质量角点，也不是在各扰动下重新在线规划。

| 敏感性设定 | V0.9 forecast mean / p05(g) | V1.0 forecast mean / p05(g) | `<.25g` 订单数 v09→v10（/64） |
|---|---:|---:|---:|
| nominal | .33789 / .22918 | .34050 / .24520 | 7→5（10.94%→7.81%） |
| μ−20% | .33408 / .22918 | .33669 / .24520 | 7→5 |
| μ+20% | .34090 / .22918 | .34351 / .24520 | 7→5 |
| upper-heavy ±20% | .31747 / .21513 | .32005 / .23086 | 14→13（21.88%→20.31%） |
| lower-heavy ±20% | .36208 / .24332 | .36504 / .24520 | 6→5 |
| combined stress | .31374 / .21513 | .31632 / .23086 | 14→13 |

每种策略各敏感性设定的 `n_unstable_at_rest=0`。Combined stress 下 V1.0 相对 V0.9 forecast mean paired +.00258165g，CI [0,.00700821]，尾部 p05 +7.31%（绝对约 .01572g）；但两者共同最小值 .17495g，13/64 个 V1.0 堆栈仍低于0.25g。V0.9/v1.0 Reserve 的结果相同：combined mean .33206g、p05 .23086g、11/64 <.25g；因此在该压力情形 Reserve 对 mean 和阈下率更强。归档证据支持“可迁移的一小部分证书尾部恢复”，尚不支持全面优于 Reserve、工业可靠性或正式晋升。建议 R §4.3 将数据验证状态改为 completed external-data prefix evaluation; hardware validation remains future work。

**可直接采用的英文结果段（R，不需要等待 v2）：** “On 64 frozen eight-item prefixes from BED-BPP, projected onto a 200 mm grid, the candidate completed 26 prefixes and packed 420 of 512 items, versus 26 and 421 for V0.9 forecast. The common-prefix fifth-percentile certificate increased from 0.23294g to 0.24520g (+5.26%). Under combined 20% friction reduction and an upper-heavy mass perturbation, final-stack p05 increased from 0.21513g to 0.23086g; 13 of 64 candidate stacks remained below 0.25g. Paired mean confidence intervals include zero; we observed no material four-axis overestimate on these projected orders. The result therefore characterizes a regime boundary and a packing–stability trade-off.”

### 1.6 视频、复现及送审要求中的其余数字

| 位置/数字 | 审计 |
|---|---|
| V target 3:00 max、180s；六段25+30+45+40+30+10s | ○ 内部时长合计180，时间码匹配。官方建议3–5分钟，超过6分钟不评审，3:00是团队剪辑目标，非赛事上限。 |
| V ≥45s Simulink、≥40s GenAI、≥45s UR10e | ○ 自拟分配。原明确 UR10e 主段只有30s，不能声称45s；Simulink 45s加开场及结尾实际画面、GenAI 40s符合规划。见下方改版时间轴。 |
| V 1080p、30fps；R #254 代码入口、R2026b | ○ 录制设置，无仿真 JSON 对应。录屏命令引用正确模型路径；避免用覆盖归档目录的运行命令赶录屏，后续应保存独立展示输出。 |
| R 三条 Python 和四条 MATLAB 复现命令；V “All .slx & Seeds Reproducible” | ⚠️ 文件和命令存在，但本次未全量重跑。BED-BPP 运行方式、下载校验、依赖及结果索引需要纳入；`requirements.txt` 正在工作区增加。把英文工程入口正式置于公开根 `README.md` 或 `index.md`；当前展示文件单独命名，GitHub 可访问性待确认。 |
| V GitHub 开放 / `#254` badge | ⚠️ HANDOFF 记录为私人仓库。发片前确认评委可读取公开仓库、无敏感内容、媒体和数据授权；不得提前称“open on GitHub”。视频标题带 `#GlobalStudentChallenge2026`，提交入口复核。[赛事官方规则](https://www.mathworks.com/academia/students/competitions/student-challenge/global-student-challenge.html) |

## 2. 评委 Top 8 尖锐质疑及英文答辩口径

问题按答辩中可能影响 Depth/GenAI/Utility/Originality 的顺序排列。英文答案只依据归档已完成阶段。若 Track C v2 完成，须另核数后更新相关口径。

### Q1（Depth / Originality）“Is your certificate a genuine mathematical contribution, or merely standard friction-cone LP and a cosine correction?”

**Answer:** “We use established equilibrium optimization and convex geometry explicitly. Our contribution is the integration of an omnidirectional lower bound, mass-uncertainty screening, and a placement gate validated against independent circular-cone solves and dynamic counterexamples. For a convex feasible acceleration set containing the origin, uniformly sampled radial points contain an inscribed disk of radius at least M cos(Δ/2). Inner friction cones make that a lower bound within the rigid-contact model. We also report that component splitting was the fastest exact method on our held-out layouts; the more elaborate unit-load screening did not dominate. We claim a verified integration and algorithmic reduction under stated assumptions.”

追问准备：保持集256 个方向/锥组合、732见证、每网格1280 SOCP 角点；单位增量充分条件依赖线性载荷、无力上限、接触几何固定等。不得把单位削减、方向凸几何或已有接触力优化单独笼统称为全新定理。引用 `experiments/v10_independent/README.md` 与 `coordination/lead_claude_gate_review.md`。

### Q2（Depth / Utility）“Two simulators share rigid boxes and friction assumptions. Where is your evidence that real cartons will behave this way?”

**Answer:** “Our results establish model-level evidence. The independent dynamic model uses compliant four-corner sphere contacts, and analytical sliding and rocking cases check its behavior before multibox tests. The four-layout rank correlation was one, with approximately 1.02% maximum step-halving sensitivity in the tested ramp thresholds. We explicitly missed E6: 1.240 versus 1.25. The proxy contact radius plausibly contributes to the ramp offset. Real carton crushing, wrapping, friction variation, shocks, and measured loads remain outside the validated scope. A physical campaign would require calibrated friction, contact stiffness and geometry, followed by instrumented direction-and-duration loading tests.”

追问准备：SC3 edge 原失败、SC2c +10.38%、E2 13/16 原字面重算和16/16执行尺度均实录。如被问物理模型是否真实，说明四角接触会改变有效支撑、刚体和接触有限元差异及动态波形依赖。严禁把未独立验证的球半径解释当确定因果。

### Q3（GenAI / Originality）“Why not simply use a well-tuned physical heuristic, Bayesian optimization, or random search?”

**Answer:** “The frozen GenAI workflow provides parameterized failure hypotheses with causal rationales, which are evaluated by the same Simscape backend. At 24 evaluations each, it covered six of eight layout–failure-mode categories, versus three for physics rules, two for LHS, and one for adaptive search. It found a failure at 0.820 of the nominal four-axis margin. Its 14 versus 11 failures are descriptive results from one seed, with six near-duplicates. We have therefore not established a statistically superior failure rate. The correct next comparison is a shared search domain, a matched local refiner, de-duplicated proposals, repeated seeds, and a non-GenAI hypothesis-generation ablation.”

追问准备：25%重复，Fisher两侧p≈0.564仅供敏感性，Adaptive_BO 实为 mutation，规则基线缺少棘轮。冻结的 JSON rationale 是 AI 工程作用证据，补充模型名称、prompt、生成版本、有效性审查、生成成本和相同仿真预算；多种子若 p≥.05 按 lead 决策保留覆盖和可解释假设主张。避免挑选“最好种子”。

### Q4（GenAI / Utility）“If you caught all 28 failures, why do you need GenAI, and what is the cost of rejecting normal cases?”

**Answer:** “GenAI explores the failure space and helps generate stress scenarios; the deterministic certificate makes placement decisions. In the recorded tests, all 28 failure runs, including 18 classified as toppling and 10 as sliding, exceeded our rejection threshold. Forty-three of the 68 non-failure runs also exceeded it. This is a conservative screening result on a selected stress-test population. It is evidence for finding and rejecting observed counterexamples, not a measured industrial failure-prevention rate. The threshold must be calibrated for the intended operating conditions, and throughput and false-rejection costs must be assessed separately.”

追问准备：71/96拒绝，只有25/68非失效样本获放行。名义四轴分数对不同质量/摩擦条件比较，直接归因“全部由忽略斜向造成”错误。对降摩擦的鲁棒多接触需重新求解每质量角点或严格证明下界。

### Q5（Utility）“36/96 orders completed? Isn't a 37.5% completion rate commercially unacceptable? Where does 52 come from?”

**Answer:** “Thirty-six of 96 is the absolute online completion result, and we disclose it. Sixteen of those synthetic orders exceed the pallet volume. An offline diagnostic using the same fixed-order supported-drop geometry rules found no supported path for another 28, leaving 52 reachable complete orders. Thirty-six is 69.2% of that restricted offline ceiling. Relative to V0.9 forecast, the candidate retained 36 completions, packed one fewer item, and improved the common-prefix certificate by 0.00631g on average. On the heavy-top shift, completions fell from 12 to 11 and packed items from 224 to 222. Our goal in this study is to quantify the stability–packing trade-off.”

追问准备：52由23旧成功+29静止平衡见证，不使用离线未来箱序指导在线。对照的0.25g为软基线门槛，0.096s/order只是算法时间，不是整线节拍。不能把69.2%作为全订单完成率，也不能用52归一化掩盖绝对表现。

### Q6（Utility / Depth）“Does BED-BPP generalize your claims to actual grocery cases? Why does M4 show no overestimate on the new benchmark?”

**Answer:** “BED-BPP supplies external order geometry, mass, and arrival sequence. We froze 64 eligible eight-item order prefixes, quantized dimensions to a 200 mm grid, and kept a separate 256-order prior. Both forecast variants completed 26 prefixes; the candidate packed 420 versus 421 items and improved prefix p05 by 5.26%. Under our combined friction and upper-heavy perturbation, final p05 improved from 0.21513g to 0.23086g, while 13 candidate stacks remained below 0.25g. We observed no material four-axis versus sixteen-direction gap in this projected subset. The result suggests our directional advantage is most relevant to anisotropic support and near-edge regimes. It does not establish industrial throughput or superiority across the full dataset.”

追问准备：BED 的 Reserve 在组合压力下均值/阈下率更好；CI包含0；粗网格可能抹去窄支撑，宽扁箱更常落入近轴向稳定 regime 属待验证解释。数据原论文和官方页说明现实数据来源，不提供现场摩擦、包装参数或运输加速日志。未测原始几何、全订单、另一企业分布或完整±20%质量超立方角点鲁棒性。

### Q7（Depth / Utility）“Did you really build a closed-loop robot system that meets Project #254, including collision safety and industrial deployment?”

**Answer:** “The demonstrated loop is implemented in MATLAB with a UR10e kinematic model. During the six-box example the certificate rejected the first candidate for box five at 0.1540g and selected the alternative at 0.5543g against a 0.25g gate. The sampled trajectory checks reported no collision flags and the waypoint IK errors were below 0.001 millimeters. A separate Simscape stack replay tested the same load before and after replanning. The submitted prototype covers the adaptive placement, trajectory generation and contact verification components. Continuous collision verification, gripper and robot dynamics, sensor-driven control, and URSim or physical RTDE deployment are further integration work.”

追问准备：说明预设候选、碰撞检查每三轨迹点、忽略自碰撞以及异常未记录，要求后续记录成功/失败每一次调用。UR10e可视化用真实 Robotics Toolbox 输出，避免把末态 `.slx` 示作机器人控制器。强调 hero ramp 而非 pulse，前后 6.64°/0.00186°。

### Q8（Code & Docs / Originality）“Can I reproduce these results, and how do I know you did not change the gates or generate evidence after observing failures?”

**Answer:** “The archived JSON files, model builders, solver settings, seed lists, and protocols are included with the project. The original E6 threshold remains 1.25 and the observed 1.240 is a recorded miss. Our Stage 2 implementation's E2 bracket differs from the earlier protocol; we disclose both the executed 16 of 16 result and the literal matrix re-evaluation of 13 of 16 under the older disk bounds. Track C v1 used frozen hypothesis files and a common simulation count. We preserve the single-seed result and assess subsequent de-duplicated multiple-seed experiments separately. BED-BPP source data are obtained from the original provider with citation, and the frozen manifest describes the split and projection.”

追问准备：展示根目录中主结果索引、冻结 JSON、seed、日志、版本、`.slx`，每幅图引用来源和复现命令。发布前从全新目录验证运行步骤，以免脚本在错误路径下覆盖归档。项目组尚未把此审计结果当新的数学证明，论文新颖性仍需用原始近邻论文精确定位。

## 3. 180 秒英文视频精修与画面建议

**总原则：** 先用失效结果建立观众理解，再展示证书和 AI 的实际输入输出，最后展示可复验的改决策效果及外部数据边界。所有画面用同一色义（红=拒绝/失效，绿=模型通过，蓝=证书），避免难以读清的密集终端。当前 Track C v1 镜头可以成片；v2 完成后仅替换已重新核验的对照图、旁白及数字卡。下表是一版完整可录的英文台词，适合约3分钟（正常语速并预留图示停顿）。

| 时间 / 时长 | 画面与评分目标 | 建议英文台词 | 简洁屏幕数据 |
|---|---|---|---|
| **0:00–0:20 / 20s** | **最强开场**。Mechanics Explorer 真实记录 `sg_diag_0deg` 与 `sg_diag_315deg`，同步相同 ramp-hold 时钟和方向箭头；末尾 polar 小图。Depth / Video。 | “The same stack, the same 0.23g braking ramp, two very different outcomes. At zero degrees, it survives. At 315 degrees, the simulated stack tilts more than ten degrees and slips 112 millimeters. Yet the four-axis score gives both directions a green light. StackGuard exposes this hidden directional weakness.” | `0.23g ramp-hold` / `0°: 0.04°` / `315°: 10.21°, 111.7 mm` / `4-axis M4 = 0.2625g` |
| **0:20–0:45 / 25s** | 放大四方向采样圆、凸包、内外锥与认证盘。运行真实 `linprog` 门控；显示两参考值，单独一行说明理论与实证。Depth / Originality。 | “Four-direction sampling can overestimate a convex acceleration envelope by up to 41.4 percent in theory. We compute directional limits using equilibrium and inner friction cones, then inscribe a conservative disk. MATLAB's native linear program evaluates sixteen directions in 66 milliseconds on this layout, agreeing with the Python polyhedral reference to numerical precision.” | `Theoretical bound: +41.4%` / `diag_band SOCP gap: +35.0%` / `M cos(Δ/2)` / `MATLAB vs Python LP: ≈7.23×10⁻¹³g max` |
| **0:45–1:20 / 35s** | **真正展示 Simulink**：`.slx` 方框图→放大四角 Spherical Solid、Spatial Contact Force、输入 apparent gravity→Mechanics Explorer→两 polar 图/小诊断卡。Depth / Code。 | “In Simscape Multibody, we model compliant corner contacts and apply direction-dependent loads. Analytical sliding and rocking checks precede four-layout calibration. Across these layouts, the order of the weakest ramp thresholds matches the quasi-static prediction. The largest step-halving change is about 1.02 percent. One preregistered directional ratio missed its target, and we retain that result.” | `4 layouts • 16 matrix entries` / `ρ = 1.000 (4 layouts)` / `MaxStep/2 ≈ 1.02%` / `E6: 1.240 < 1.25 (miss)` / `16/16 within executed 0.90–1.15 × SOCP*`（脚注 Protocol deviation, see README） |
| **1:20–2:00 / 40s** | **GenAI 20分核心镜头**。展示真实 AI 交互/冻结前 prompt 与实际 JSON H09 rationale→参数字段 layout/mass/μ/direction/wave→Simscape 5-pulse 实测 H09 trace→四法图。圈 H01 0.820 与 H09 179.94° 两不同样本。GenAI / Originality。 | “Generative AI proposes structured, physically motivated stress tests, combining contact topology, friction, mass and load history. The simulator evaluates them with a fixed budget. This five-pulse hypothesis produced near-complete rotation. Across 24 runs per method, the hybrid found six of eight layout–failure-mode categories, versus three for physics rules, and the deepest observed breach was 0.820 of the nominal margin. All 28 observed failure runs exceeded the certificate threshold. This is a single-seed comparison.” | `B = 24 each / 96 total` / `2, 1, 11, 14 failures` / `Families 6/8 vs 3/8` / `0.820×M4` / `28/28 failures would be rejected` / `43/68 non-failures also rejected` / `v1: 25% near-dup` |
| **2:00–2:45 / 45s** | **最高工程价值镜头**。实际 Robotics System Toolbox UR10e 轨迹视图与 Box5 两候选并列，依次显示拒绝、替代布局、终态六箱；转入独立 hero 前后同一 315° ramp-hold 和时间历程。Utility / Depth / Video。 | “Now the certificate changes a robot placement decision. In our six-box UR10e simulation, the first candidate for box five scores 0.154g, below the 0.25g requirement. The alternative scores 0.554g and is selected. Sampled trajectory checks report no collision flags. In a separate diagonal test, replanning more than doubles the certificate. Under the same 315-degree, 0.23g ramp, the simulated response changes from large tilt and slip to negligible motion.” | `Reject 0.1540 < 0.25g` → `Select 0.5543g` / `6 boxes | sampled collision flags = 0` / `Hero: cert .1907→.3923g; tilt 6.64→0.00186°; slip 72.4→0.028 mm` |
| **2:45–3:00 / 15s** | 对照数据双卡：synthetic 与 BED-BPP；最后冻结代码、`.slx`、公开 GitHub 链接及局限。Utility / Code / Video。 | “On synthetic orders, the candidate improves the certificate's lower tail. On 64 projected BED-BPP order prefixes, it retains 26 completions and improves prefix p05 by 5.26 percent. These are simulation and dataset results. StackGuard connects mathematical bounds, AI stress testing and adaptive placement in a reproducible MATLAB workflow.” | `Synthetic: 36/96 (offline ceiling 52); p05 +7.46% / OOD +13.26%` / `BED-BPP: 26/64 prefixes, 420/512 items, p05 +5.26%` / `Combined stress: 13/64 <.25g` / `No hardware validation` |

45秒机器人段包含实质机器人轨迹与证书驱动选择，GenAI 40秒，单独 Simscape 校准35秒加开场20秒与 hero 对比，Simulink/Simscape展示超过45秒。英文口播可按现场配速删去若干辅助值，数据卡保留精确信息。正式视频中显式展示原生 Simulink 可执行模型与 GenAI 生成的机理字段，不能仅靠流程图或 AI 名称作装饰。

### 画面优先级及过度宣称校正

1. **P0 开场/hero：** 锁定载荷曲线、相同坐标轴与取景，底部实时显示角度/位移；Stage 1 的 10.21° 与 Track B 的6.64°分开标记实验。将 “knows when a stack will fail” 收紧为 “identifies weak directions and rejects risky placements under a modeled load”。将 “true 3D” 或 “Simscape truth” 换成 “3D Simscape simulation / dynamic cross-check”。
2. **P0 GenAI：** 展示有模型身份和冻结记录的实际生成过程与真实 `source` ID，标出假设之后是数值求解；不许后制假装模型现场计算。画面不以14 vs11显著优胜为标题，使用 “Broader discovered family coverage in one seed”。显示 `v1`、近重复25%、基线含义。若 v2 通过预注册去重和多种子门槛再独立替换。
3. **P0 证书：** 给评委一瞬看见 `M cos(Δ/2)` 的几何意义以及 `inner LP ⊂ circular SOCP ⊂ outer LP`。别用 “1e-13 exactness” 或 “SOCP parity” 修饰 MATLAB LP。图中明确 SOCP disk 与 MATLAB 内锥采样 disk 的两个数值层级。
4. **P1 真实数据：** `fig_bedbpp_sensitivity.svg` 只截 nominal 和 combined 两组或简单成对柱形并标 `64 × 8 projected order prefixes`。保留13/64低于0.25g的数据卡；R 补全六组与置信区间。无需把全部144+64组塞进视频旁白。
5. **P1 源码和录制：** 结尾 QR 需要最终公开仓库及英文根 README 可访问性确认。项目编号和比赛 hashtag 放标题或结尾。建议以原始真实仿真录屏和导出的图为主，别将漂亮但非真实运行的 Unreal/动画替代实证。官方允许本地语言带字幕；当前英文旁白仍应配准确英文字幕。录制 1080p/30fps 是目标，所有数值与轴标签至少留足读图时长。

## 4. 送审前按影响排序的修正事项（仅审计建议）

- **立即校正 R/V**：LP 对照对象与精度，E2 的版本冲突，E6 未达标和非均匀偏移，28 个失效的真实模式及非失效拒绝率，Track B ramp-hold 与零误差/碰撞措辞，p05 +7.46%、OOD完成与装载负面结果。
- **补入 BED-BPP**：明确数据来源与使用边界、64前缀/256先验、6种扰动的完整比较、Reserve与Forecast折中、CI含零及无方向漏检的 regime 观察。正式 V1.0 晋升需由负责人另作裁决。
- **Track C v2 验收后再评价**：≥5独立随机种子、near-dup <10%，冻结同域基线与统计规则，分别报告每种子原始/去重计数、家族覆盖、最深越界、拒绝与接受的完整列联表。把生成成本和仿真数量都公开；同一冻结假设池复用时须说明种子独立性的层级。没有达到显著性则沿用 lead 已批准的保守 GenAI 主张。
- **公开交付**：英文根README含官方项目映射、GenAI工具与具体任务、代码与模型结构、依赖、输入与预期输出、可用环境，以及第三方数据获取方式。重新核验真实机器人示例不是全在线集成，以及本机碰撞检查调用日志、无误导性措辞。最终发布前确认公共仓库、数据授权和实际视频。

## 5. 审计证据定位与快照

主文件校验值为本次只读计算所得 SHA-256，可用于核对负责人后续版本差异。原始 BED-BPP 下载文件未在本次重新获取或重新哈希，以下清单中的 dataset hash 是项目归档记录。

| 文件 | SHA-256 |
|---|---|
| `SUBMISSION_README.md` | `f1432a29f098403708b8704ea65edd5a8c8c88083210b5489e704abb212af173` |
| `docs/VIDEO_SCRIPT_3MIN.md` | `54bec1de20bbd7f293ecfbc961f4dccc0c0d53b91c9c7693b4e69bd6ff959947` |
| `matlab/simscape/stage2_results/stage2_results.json` | `ea56c71a7a0faab9f0dec4b5394e1ebefac104f6f55dd8444bd4dfff4d53657f` |
| `matlab/trackb/trackb_results/trackb_results.json` | `23cd7b3914155d7ecbdc97b1450ac76cd66ea3c5f8ab0789ebf87a4baadc9519` |
| `matlab/simscape/trackc_results/trackc_results.json` | `f6f883c399b76eeb1945fed1ecacc6667b6c22e435e6c31c89cbe307470a0011` |
| `experiments/v10_online/v10_online_summary.json` | `18ae8b3b93983d196f6d468546983d26062c3715d8108111ce96a5f505d48ffd` |
| `experiments/v10_bedbpp/bedbpp_summary.json` | `c1354096e0eee94287bfe6db6e2a8dbf416b2253b1e24873c4cdb91dcc09575f` |
| `coordination/lead_global_audit.md` | `5031c1a744d973ab18b059a3bb6db8138070e0553a8ef3dcb2ee8e510c9df1d4` |

补充证据入口：[Stage 1 JSON](../matlab/simscape/stage1_results/stage1_results.json)、[Simscape 冻结协议](../experiments/v10_simscape/PROTOCOL.md)、[Track C v1 协议](../experiments/v10_simscape/TRACKC_PROTOCOL.md)、[BED-BPP 协议](../experiments/v10_bedbpp/PROTOCOL.md)、[订单划分清单](../experiments/v10_bedbpp/bedbpp_order_manifest.json)、[独立保持集报告](../experiments/v10_independent/README.md)、[离线诊断](../diagnose08.py)、[Track B 脚本](../matlab/trackb/run_trackb_ur10e.m)、[Track C v1 脚本](../matlab/simscape/run_trackc_stress3d.m)、[Stage 2 脚本](../matlab/simscape/run_simscape_stage2.m)、[在线评估](../experiments/v10_online/eval_v10_online.py)。
