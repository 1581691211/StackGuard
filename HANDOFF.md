# StackGuard 本地接管说明

## 当前状态

- 仓库 https://github.com/1581691211/StackGuard （私人仓库）
- 有效基线 V0.9，GitHub 提交 b13b47a4000acece126e929d5fc2acc156cee031
- 原 V1.0 提交 2b3040d4fb3afab6b1dd43c387a63dcf013cc7a8 已作废。correlated.py、correlated.jsonl、report10.py 保留审计历史，不得当作正式 V1.0 验收结果。
- V1.0 已启动重设计的开发性验证。接管阶段提交 `95631e681b97c8ae240d47bfada780ac1b12aff5` 已同步 GitHub，并保持 V0.9 为有效算法基线。已重跑 96 订单、核查官方规则和近邻原文，完成全向准静态加速度域区间与 36 次生成式箱序压力测试。见 `coordination/lead_review_v10.md` 和 `experiments/v10_reopen/README.md`。
- 本机 TriBody 已验证运行。Gemini 通过本地 `agy` 完成第一、二轮查新及压力场景生成，Muse 通过独立桌面会话完成第一轮创新评审（第二轮任务已提交、回复待读取），DeepSeek Harness 完成独立数学审计。主负责人复核报告 `coordination/lead_math_review_v10.md` 记录了接受与更正之处，并得到 Gemini 独立确认候选单位增量载荷充分条件。三方任务保存在 `coordination/`。
- 已完成 `experiments/v10_math_audit` 小规模实验。48 组解析地箱削减比较与完整角点一致；32 组单位增量削减实验中，含筛选成本的总 LP 为 368 次（完整 2176、地箱 696、连通分解地箱 472），混合结果已归档。以该方法作为 V1.0 候选数学方向，需在独立布局上验证、结合外锥及可用的 MATLAB/Simulink 环境实现动态与决策验证。V0.9 核心策略仍为有效基线。先前 36 次开环生成排列测试未超越确定性排序的最坏装载数，暂缓扩大；后续生成式 AI 优先用于可复验的力学反例、动态场景和校准闭环。
- Claude Opus 5.5 已通过本机 Antigravity 完成第一次数学关口审稿（TriBody 正常额度一次），确认削减证明，建议定位为全向不确定加速度域及动态校准的求解引理。独立复核 `coordination/lead_claude_gate_review.md`，并补做静止不可行质量角点与零裕度边界验证。其意见已纳入研究方向，不宣称单独数学创新或正式 V1.0 通过。
- 已完成独立保持集验证与 **MATLAB Online R2026b Update 2 / Simulink 实测对表**（见 `experiments/v10_independent/README.md` 和 `matlab/README.md`）：
  - 10 组独立几何（种子 `2026121801`）在 0° 与 11.25° 偏移网格共 256 方向上，5 种精确方法与全枚举 0 误差（≤1e-7 g），732 个原始单位载荷见证解重放残差 ≤8.88e-16，每网格 1,280 个圆锥 SOCP（CVXPY/Clarabel）角点 0 非最优且全部被内外锥夹逼（≤2e-6 g）；两例局部静止失效均一致拒绝。但需如实记录：`split_ground`（1,664 LP，9.94–11.43 s）在此独立集上优于 `unit`（2,312–2,348 LP）与 `split_unit`（2,184–2,220 LP）。
  - 单箱切向弹-粘塑性代理模型已在真实 **MATLAB Online R2026b Update 2 + Simulink** 构建 `.slx` 并全量实测：29 组冻结用例（`max |ΔF|=2.884e-4 N`、`max |Δpeak_slip|=4.441e-8 m`）与 48 组交变激励等预算压力用例（`max |ΔF|=2.079e-4 N`、`max |Δpeak_slip|=2.908e-7 m`）与 Python 参考解亚微米级一致；48 组亚静态交变激励全部起始滑移但均未超 5 mm 失效阈值（两设定下 Gemini 6 次预算最大滑移 3.960/1.715 mm，高于物理规则/自适应 3.771/1.644 mm 与随机 3.101/1.514 mm，属单轴合成开发结果）。
  - **关键环境突破**：实测 `ver` 确认校园许可下 MATLAB Online R2026b 已包含 **`Simscape Multibody`、`Robotics System Toolbox`、`Simulink 3D Animation`、`Optimization Toolbox`、`Global Optimization Toolbox`、`Stateflow`** 等全套工具箱。
  - **Simscape Multibody 3D 多箱 Stage 1 + Stage 2 全量实测与 Track B (#254 UR10e) 闭环全部打通**（见 `experiments/v10_simscape/README.md` 与 `coordination/lead_simscape_review.md`）：
    - **Stage 1（44.9 s）**：吸收 DeepSeek 第二轮与 Muse 第四轮审稿意见并独立更正 Housner $2^\circ$ 自由摇摆四分之一周期（`0.11706 s`），验证四角球接触代理（SC1 滑移离散 `0.62%`、SC2a 倾覆 `+1.72%`、SC2b 摇摆 $k$-无关 `0.04%`、SC4 `diag_band` `0°` 存活 vs `315°` 倾覆 `10.21°`）。
    - **Stage 2（1,268.2 s）**：4 布局 × 3 质量点斜坡 vs 0.2 s 短脉冲全矩阵 + `diag_band` 16 方向 & `bridge_1` 8 方向极坐标校准（`fig_polar_calibration.png`）：**E1 通过（`min ratio = 1.000`，0 例假安全）**、**E2 `100.0%`（16/16 落入 `[0.90, 1.15]·SOCP`）**、**E3 `Spearman ρ = 1.000`**、**`MaxStep/2` 最大偏差 `1.02% < 5%`**；`diag_band` 实测 3D 轴向/对角比 `1.350` 与 SOCP 一致（诚实记录 `M4/A_ramp(315°)=1.240` 与亚起抬棘轮 `N=1..10` 全部 `settled`）。
    - **Track B #254 UR10e 闭环（35.4 s）**：原生 MATLAB `Optimization Toolbox` (`linprog`) 门控与 Python 误差 `≤ 7.23e-13 g`（16 方向 `0.066 s`）；UR10e 无碰撞放置 6 个可变箱（`IK_err = 0.00 mm`、`col = 0`），**Box 5 候选 1（`0.1540 g < 0.25 g`）真实触发门控拒绝并重规划至 `0.5543 g`**，终态 6 箱过 Simscape 3D 复验（`0.003° / 0.03 mm`）；`diag_band` 重规划前 `315° @ 0.23 g` 倾覆（`6.64° / 72.4 mm`）→ 重规划后证书升至 `0.3923 g` 并实测 `0.00° / 0.0 mm` 存活。
    - **Track C 等预算 3D Simscape 失效发现对照（253.0 s，96 次真实 3D 仿真，每法 24 次预算）**：严格在名义四方向放行区内（`a/M4 ∈ [0.65, 0.98]`）对比 `Random_LHS`（2 失效 / 2 家族 / `min a/M4 = 0.901`）、`Adaptive_BO`（1 / 1 / `0.843`）、`Physics_Rules`（11 / 3 / `0.850`）与预注册冻结假设的 **`GenAI_Hybrid`（14 失效 / 6 家族 / `min a/M4 = 0.820`，非法 0、近似重复 6/24 = 25% < 30% 淘汰线）**；全部 4 方法发现的 **28 例 3D 假安全失效被 StackGuard 鲁棒全向证书 `28/28`（100.0%）全部拦截**（含 `fig_trackc_equal_budget.png`）。
    - **V1.0 在线 144 订单配对基准（`experiments/v10_online/README.md`）**：冻结 V0.9 96 订单上 `v10_cert_forecast` 保持 `36/96` 完成（`484/485` 箱，占 `52/96` 离线上限的 `69.2%`），挽回 `v09_forecast` 稳定性 `+0.00631 g`（95% CI `[+0.00156, +0.01280]`）、p05 尾部 `+7.4%`（OOD 48 订单 `+13.3%`）。
    - **Claude Opus 5.5 全球奖冲刺审计 + Codex 独立核数审稿 + BED-BPP 真实订单 + Track C v2（5 种子 0.0% 去重）全部收口**（见 `coordination/claude_global_audit.md`、`coordination/lead_global_audit.md`、`coordination/codex_submission_audit.md`）：
      - **BED-BPP 外部真实仓库订单前缀与 $\pm 20\%$ 敏感性验证**（`experiments/v10_bedbpp/PROTOCOL.md`、`bedbpp_summary.json`，原始 78.3 MB JSON 仅仓外缓存不入仓）：64 个冻结欧标 8 件前缀（+ 256 独立先验零泄漏）上，`v10_cert_forecast` 保持 26/64 完成、420/512 装箱（vs `v09_forecast` 421），前缀 p05 `+5.26%`（`0.23294 → 0.24520 g`），最坏组合扰动（$\mu=0.60$ + 上重下轻 $\pm 20\%$）0 例静力失稳、终态 p05 `+7.31%`（`0.21513 → 0.23086 g`，追平 `v09_reserve` 且快 `11.6×`）；如实记录 13/64 仍 `<0.25 g`、配对均值 CI 含零且该投影子集无 `M4` 方向高估（明确适用 regime 边界）。
      - **Track C v2（5 种子 + 统一禁忌去重 `0.0%`，`1,018.7 s`，384 次唯一 3D Simscape 仿真）**（`matlab/simscape/trackc_v2_results/trackc_v2_stats.json`、`fig_trackc_v2_5seeds.png`）：全部 4 法 5 种子近重复 `0.0%`（`<10%` 门限）、非法 `0`；`GenAI_Hybrid` 独立失效家族 `4.40 ± 0.55` vs `Physics_Rules` `3.00`（5/5 全胜，$p_1=0.0312$, $d_z=+2.56$）、最深越界 `0.823 ± 0.003` vs `0.850`（5/5 全胜，$p_1=0.0312$）、原始失效率持平（`10.40` vs `11.00`, $p_2=0.875$，严格按用户拍板收束主张），并显著超越同去重 `Adaptive Search`（`+7.00` 失效 / `+2.20` 家族）；全量 384 仿真 2×2 列联表 `TP=86, FN=0`（100% 召回，61 toppled + 25 slipped），`FP=193, TN=105`（64.8% 保守非失效拒识）。
      - **Codex 独立核数审计全项合并 & 自动化回归套件**：已按 `coordination/codex_submission_audit.md` 全项修正 [SUBMISSION_README.md](SUBMISSION_README.md) 与 [docs/VIDEO_SCRIPT_3MIN.md](docs/VIDEO_SCRIPT_3MIN.md)（含 E2 协议偏离双口径披露、E6 `1.240 < 1.25` 保留、LP 同构对比精度、Track B `ramp_hold`、保守拒识率等），新增 `requirements.txt`、`tests/test_stackguard_regression.py` 与 `scripts/verify_reproducibility.py` 并全部通过验证。V0.9（`b13b47a`）仍作为历史基线文档保留，`v10_cert_forecast` 为经合成+OOD+BED-BPP 全面评估的 V1.0 推荐在线策略。
- 之前的候选方向已收敛为 StackGuard，暂时不重新海选赛题。围绕在线码垛、运输稳定性与生成式 AI 的自然结合推进。

## 研究主线与证据

| 阶段 | 代码、数据 | 结论 |
|---|---|---|
| V0.4–0.6 | bridge.py、robust.py、contact3d.py、test3d.py、checked*/ | 从平面模型发展到三维接触力平衡及内外多面体摩擦锥近似。鲁棒质量简化定理有特定假设。 |
| V0.7–0.7.1 | online.py、reserve.py、stress.py、test071/ | 在线几何摆放加准静态力学评分；保留最大连续空位的 Reserve 规则缓解短视。 |
| V0.8 | diagnose08.py、diagnosis08.jsonl、report08.py | 在此前 96 组订单中，23 组完成；73 组失败中有 16 组超体积、28 组受固定几何摆放规则限制、29 组存在可重放的完整摆放。52/96 是给定模型的离线上限。 |
| V0.9 | pilot09.py、pilot09.jsonl、report09.py | 96 组独立合成订单，共 672 箱。Reserve 完成 33 组、472 箱；均匀或历史频率的一步预测各完成 36 组、485 箱。共同前缀八方向稳定裕度均值从 0.35073g 降至 0.34378g。尚未证明复杂生成模型有额外价值。 |

这些结果来自 Python 原型及合成数据，未完成 MATLAB、Simulink、Simscape 动态验证或机器臂验证。没有真实运输安全结论，也没有经充分查新确认的原创性结论。

## 重新设计 V1.0 的原则

1. 先由研究协作者给出独立审查、真实数据或生成机制建议，再决定是否继续条件预测路线。
2. 以 V0.9 的代码与结果为固定基线。保留旧 V1.0 的文件和提交，不覆盖历史日志。
3. 对比无预见、均匀采样、无条件经验分布、简单条件分布等强基线。在数据存在有价值的结构后才投入复杂生成模型。
4. 至少包括独立同分布、训练机制下相关订单、分布变化的测试。各组独立划分训练、验证、测试，先冻结参数后测试。制造规律中的重复概率不可作为真实工厂规律的证据。
5. 同时报告装载数量、完整订单数、稳定裕度、运行时间和失败案例，可用配对差值与置信区间描述比较结果。对于发生不同装载数量的订单，保持共同前缀指标，并补充完整订单与实际装载结果，避免用少装改善均值。
6. 不把局部四方向评分约束称为全方向鲁棒安全认证。实际改进需要通过独立的力学与动态验证。
7. 如查新证明现有方案缺少原创性，及时调整研究命题。

## 桌面多应用协作

让每个应用选择同一份本地 StackGuard 项目目录（若该应用支持读取工作区）。每个应用只写自己的研究报告，主负责者负责代码。不能读工作区的应用可以使用下列提示词，必要时提供指定文件的内容。只有在本机确实有经过授权的应用控制或集成能力时才自动操作这些应用。

### Antigravity / Gemini（优先使用额度）

请在 StackGuard 本地仓库工作。阅读 AGENTS.md、HANDOFF.md、README.md、pilot09.py、diagnose08.py、contact3d.py。针对 V1.0 重做设计开展独立文献调查与评审：
- 从 MathWorks 官网核验当届官方项目 #254、赛事规则、生成式 AI 评分要求。
- 调查在线三维码垛、箱序不确定性、生成式布局和接触力平衡领域的近邻论文。核对文献实际标题、作者、日期、链接及原文结论，特别核实先前提及的 DARL-Pack 引用。
- 找出 StackGuard 可检验的创新缺口，以及可能推翻该缺口的已有工作。
- 建议可获得的工业箱序数据、公开基准或具有合理生产机制的模拟数据；设计针对人为数据规律、分布外测试和简单概率基线的对照实验。
- 给出最小可执行实验计划及淘汰条件；区分已核查事实、假设与建议。
将报告写入 coordination/gemini_review.md。不要修改核心算法或运行大规模实验。

### Muse（创新与竞赛审查）

阅读上述项目背景与 V0.9 数据。以严格评委身份评估方案，提出最多三个能用可重复实验验证的创新点，优先考虑生成式 AI 作为工程控制/设计工具的必要性、数学壁垒、失败场景、MATLAB 实施路径和视觉演示。逐个说明竞争工作、最小实验、潜在风险及判断何时淘汰。若引用论文或规则，标明核查状态及链接。将结果写入 coordination/muse_review.md，暂时不改核心代码。

### DeepSeek（数学审计）

阅读 contact3d.py、robust.py、online.py、reserve.py、V04.md 及现有报告，审查接触力平衡、内外摩擦锥、质量不确定性简化的适用条件，并给出准静态认证和真实动力学不一致的可验证反例。提出可计算稳健性约束与最小测试，不得把必要条件当充分条件。将结论、推导和反例写入 coordination/deepseek_review.md。

### 本地主负责者（Codex）

以 AGENTS.md 和 HANDOFF.md 为项目上下文，读取上述研究报告后独立复核，制定 V1.0 重做实验计划并推进实现。不要继续沿用已作废的 V1.0 数据作为正式结果。若本机无法自动调用桌面应用，明确说明实际限制，保留任务文件供应用分别读取。不要用云端浏览器替代。

## 接管提示

在本地打开该仓库后，发送：
> 接管 StackGuard。先读取 AGENTS.md 和 HANDOFF.md，使用 V0.9 有效基线，按本机 Antigravity/Gemini、Muse、DeepSeek 的分工推进 V1.0 重做。以已验证的证据为准，完成后同步 GitHub。
