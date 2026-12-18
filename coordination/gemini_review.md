# Gemini 独立查新与 V1.0 重设计评审报告

- **评审基线**：有效基线 `V0.9`（GitHub 提交 `b13b47a4000acece126e929d5fc2acc156cee031`）；旧 V1.0 `correlated` pilot（`2b3040d`）已作废，不纳入有效证据。
- **已读本地文件**：`AGENTS.md`、`HANDOFF.md`、`README.md`、`contact3d.py`、`pilot09.py`、`diagnose08.py`。
- **查新边界声明**：本次查新通过网络检索完成，所有论文与网页结论均基于公开摘要与检索元数据核实，**未直接下载阅读论文 PDF 全文**；凡未核实到原文细节或代码/数据链接之处，均明确标注“未核实”。

---

## 1. 赛事官方规则、Project #254 与 DARL-Pack 核查

### 1.1 MathWorks Global Student Challenge（已核查事实）

根据 MathWorks 官方页面检索结果（主题 *Solving Engineered Systems Problems with Gen AI*，入口 `https://www.mathworks.com/academia/student-competitions/global-student-channels`；提交前请人工直接打开官网终核当季条款）：

- **参赛资格**：全球学位授予高校在读本科生/研究生，年满 18 周岁；可个人或组队（团队指定 1 名领奖代表）；MathWorks 员工不可参加；免费参赛。
- **时间节点**：注册与作品提交截止 **2027 年 3 月 5 日**；获奖公布 **2027 年 4 月 20 日**。
- **软件与交付要求**：
  - 必须使用 **MATLAB**、**Simulink** 及相关工具箱/模块集，并将 **Generative AI** 融入工程工作流。
  - 须归属官方赛道之一（本项目对应 **Robotics**）。
  - 必须提交**公开英文 GitHub 仓库**（含代码、Simulink 模型及详细 README/index.md）和 **3–5 分钟演示视频**（超过 6 分钟不予评审）。
- **评分标准（满分 100 分）**：
  1. Depth of the Solution（解决方案深度，含 MATLAB/Simulink 建模仿真验证）：**20 分**
  2. Generative AI Usage（生成式 AI 在工程工作流中的有效落地）：**20 分**
  3. Real-World Applicability（真实工程适用性）：**15 分**
  4. Novelty（原创性与新意）：**15 分**
  5. Quality of Code, Models, and Documentation（代码/模型/文档质量）：**15 分**
  6. Creativity and Originality of the Video（演示视频创意与表达）：**15 分**

### 1.2 Project #254 原始项目核查（部分核实）

- **项目名称**：*Adaptive Palletizing with Simulation Optimization*（编号 **254**），隶属 MathWorks 官方仓库 `mathworks/MATLAB-Simulink-Challenge-Project-Hub`。
- **核心目标**：基于 MATLAB/Simulink、Robotics System Toolbox、3D 仿真及优化工具箱，构建能自适应不同尺寸、重量与堆叠配置的柔性机器人码垛仿真优化系统（社区讨论如 GitHub Discussion #127 涉及轨迹规划与 `contopptraj` 优化）。
- **未核实项**：未直接读取仓库内 Project #254 的原始 Markdown 说明全文，建议主负责者在 GitHub 仓库直接核对原题细则与推荐工具箱清单。

### 1.3 DARL-Pack (`arXiv:2612.10919`) 核查（摘要级核实，未读全文）

- **标题**：*DARL-Pack: Dual-Attention Reinforcement Learning for Online 3D Bin Packing in Robotic Palletizing*
- **作者与日期**：Beomjoon Lee, Wook Ko, Changjoo Nam；**2026 年 12 月**
- **链接**：`https://arxiv.org/abs/2612.10919`
- **核实结论（仅基于摘要）**：针对机器人在线三维码垛（不可撤销摆放、未知后续箱序），将“全局静力平衡 + 机械臂无碰撞运动可行性”直接内置于可行动作筛选中，利用双注意力（已摆箱体 + 自由空间）和接触特征编码对候选位姿排序。在 1 个合成数据集与 3 个工业数据集上取得最高平均体积利用率，仿真中无倒塌或运动阻塞。
- **数据与代码可用性**：**未核实**到公开 GitHub 代码库或工业数据集下载链接；3 个工业数据集是否包含 BED-BPP 或为闭源数据，需阅读全文确认。
- **与 StackGuard 的关系**：DARL-Pack 关注**静止状态（零水平加速度）下的静力平衡 + 机械臂避障 + 体积利用率**；检索摘要未见其涉及“全方向水平加速度可行域界定”、“质量区间鲁棒界”或“生成式压力测试”。但它已把“在线 3D 码垛 + 刚体静力平衡筛选”做到极强，StackGuard **不能再把“在线静力平衡校验”本身当作创新点**。

---

## 2. 最接近原始论文查新与新意抗推翻评估

### 2.1 最接近文献清单（均仅核实摘要/元数据，未阅读全文）

| 类别 | 标题 / 链接 | 作者与日期 | 核心结论 | 是否读全文 |
|---|---|---|---|---|
| 在线码垛 + 静力平衡 + 避障 | *DARL-Pack: Dual-Attention Reinforcement Learning for Online 3D Bin Packing in Robotic Palletizing* (`https://arxiv.org/abs/2612.10919`) | Lee, Ko, Nam (2026-12) | 双注意力 DRL + 物理静力平衡与机械臂无碰撞过滤；1 合成 + 3 工业集零倒塌。 | 否 |
| 容器装载 + 刚体静力平衡 | *A container loading algorithm with static mechanical equilibrium stability constraints*, Transportation Research Part B, 91:565–581 | Ramos, Oliveira, Gonçalves, Lopes (2016) | 以刚体静力平衡（力/力矩）替代传统底面支撑面积启发式；后续 Ramos/Silva/Oliveira 及 Bracht/Queiroz/Miyazawa 等进一步研究了水平加速度/制动转弯下的动态稳定性指标与物理仿真评估（单篇公式未逐一核实）。 | 否 |
| 机器人装箱 + 摩擦锥平衡 | *Stable Bin Packing of Non-convex 3D Objects with a Robot Manipulator*, ICRA 2019 | Fan Wang, Kris Hauser (2019) | 点接触 + 库仑摩擦锥 + 刚体静力平衡方程嵌入机器人 3D 装箱规划。 | 否 |
| 在线 3D-BPP + 稳定性掩码 | *Online 3D Bin Packing with Constrained Deep Reinforcement Learning* (AAAI 2021) & *Learning Efficient Online 3D Bin Packing on Packing Configuration Trees* (ICLR 2022) | Hang Zhao et al. (2021 / 2022) | CMDP 稳定性掩码与 PCT 层次树结构，确立在线 3D-BPP + 物理可行性过滤主流范式。 | 否 |
| 物理稳定 + 泛化 DRL | *One4Many-StablePacker: An Efficient Deep Reinforcement Learning Framework for the 3D Bin Packing Problem* (`https://arxiv.org/abs/2510.10057`) | Gao et al. (2025-10; v2 2026-07) | 结合物理稳定校验的 DRL 框架，强调跨容器尺寸与随机箱流的稳定性泛化。 | 否 |
| **生成式/扩散模型 + 在线 3D-BPP** | *Diffusion Reinforcement Learning Based Online 3D Bin Packing Spatial Strategy Optimization* (`https://arxiv.org/abs/2604.10953`)；*Spatial Heuristic Strategy based Diffusion Reinforcement Learning for Online 3D Bin Packing* (`https://arxiv.org/abs/2610.32241`) | 未完全核实 / Tong Li, Qingyang Xu (2026-04 / 2026-10) | 将扩散生成模型替代高斯策略用于在线 3D-BPP 多模态空间决策，提升空间利用率。 | 否 |
| 工业真实数据与物理基准 | *BED-BPP: Benchmarking Dataset for Robotic Bin Packing Problems*, IJRR (`https://github.com/floriankagerer/bed-bpp-env`)；*RoboBPP* (`https://arxiv.org/abs/2512.04415`, IJRR 2026, `https://robot-bin-packing-benchmark.github.io/`) | Kagerer et al. (2023)；Wang et al. (2025-12 / 2026) | BED-BPP 提供 10,000+ 真实仓库拣选订单箱序与 Gym 环境；RoboBPP 提供物理仿真驱动的在线机器人装箱基准。 | 否 |

### 2.2 核心命题抗推翻审查：“接触力可行域全方向界 + 生成式压力测试”

- **已被已有工作覆盖、不能宣称原创的部分（已核查事实）**：
  1. 用多面体摩擦锥 LP 检验刚体静力平衡（Wang & Hauser 2019、Ramos 2016、DARL-Pack 2026 等已成熟）。
  2. 用扩散/生成模型做在线 3D-BPP 摆放策略（2026 年已有 `2604.10953`、`2610.32241` 两篇直接撞车）。
  3. 离线装载后用水平加速度或物理仿真评估运输稳定性（Ramos、Bracht 等运筹装载文献已有）。
- **尚未被直接推翻、但需实证支撑的差异化缺口（假设）**：
  - 将 **“多方向水平加速度可行域的内外多面体严密上下界（`contact3d.bracket`）+ 鲁棒质量缩减”** 作为在线决策的实时可计算准静态指标，并与 **“面向未知箱序/质量扰动/最坏加速方向的生成式压力测试（Generative Stress Testing）”** 耦合，最后以 **MATLAB/Simulink + Simscape Multibody** 对准静态界与动态失稳的偏差做闭环验证。
- **关键风险（基于 V0.9 实证）**：
  - `pilot09.py` 在 IID 合成订单上显示：1 步预测把装载箱数从 472 升至 485、完整订单从 33 升至 36，但**共同前缀八方向稳定裕度均值从 `0.35073g` 降至 `0.34378g`**，且均匀采样与历史经验分布结果完全一致。
  - 若在真实工业数据上仍无法证明“生成式箱序预测”优于简单经验频率/一阶马尔可夫基线，则该路线会被评委直接判定为“为用 GenAI 而硬凑”，严重拖累 **Generative AI Usage (20 分)** 与 **Novelty (15 分)**。

---

## 3. 真实数据可得性、最小可复现实验与淘汰条件

### 3.1 真实工业数据可得性（建议优先使用公开真实订单）

1. **首选：BED-BPP（已核实公开）**
   - 仓库：`https://github.com/floriankagerer/bed-bpp-env`
   - 特点：来自 10,000+ 真实生鲜杂货仓库订单，包含真实到达箱序、长宽高、重量、品类与欧标托盘目标，天然具有真实工业订单的 SKU 相关性与品类波次结构，无需人为编造 `p=0.65` 重复概率。
2. **备选：RoboBPP（已核实项目页，具体数据许可待下载确认）**
   - 链接：`https://robot-bin-packing-benchmark.github.io/`（`arXiv:2512.04415`）
   - 特点：含工业物流/装配场景与物理仿真接口，可用于核对物理仿真一致性。
3. **受控合成数据（仅作消融对照，不得作为工业证据）**：
   - 仅保留 1 组 IID 对照（验证无结构时算法不退化）和 1 组明确标注机制的分布漂移（OOD）测试。

### 3.2 力学层次的严格边界（防止概念混淆）

- **静态（Static, $a=0$）**：仅重力下接触力平衡（`limit(..., 0, 8)`），只保证码放静止瞬间不倒。
- **准静态（Quasi-static, 恒定水平加速度 $a_h(\theta)$）**：`contact3d.bracket` 计算的多方向水平加速度可行域内外界，等价于稳态匀加速或缓慢倾角；**不涵盖**路面冲击、1.5–3 Hz 堆叠共振、接触分离再碰撞、箱体变形、偏心质心及动静摩擦差异。
- **动态（Dynamic, 时变激励）**：必须通过 MATLAB/Simulink + **Simscape Multibody** 施加时变制动/转弯加速度曲线与机械臂释放过程进行独立验证，并显式记录“准静态可行但动态滑移/倾覆”的反例。

### 3.3 最小可复现实验方案（基于 V0.9 `b13b47a`，强基线优先）

- **数据切分**：从 BED-BPP 按固定种子独立抽取 **300 训练 / 100 验证 / 100 同分布测试 / 100 分布偏移测试（如按品类或重货比例切分）**；所有超参数与统计分布仅在训练集/验证集冻结，严禁泄露测试集未来箱序。另保留 V0.9 的 96 组 IID 合成订单作回归对照。
- **递增基线（先简单后复杂）**：
  1. `Reserve`（V0.9 无预见基线，冻结不动）
  2. `Uniform-1Step + Floor`（均匀采样 + 稳定裕度下界约束 $g_{\min} \ge \tau$，先堵住 V0.9 掉稳定裕度的漏洞）
  3. `Empirical-1Step + Floor`（训练集无条件经验频率 + 相同下界约束）
  4. `Markov-1Step + Floor`（一阶条件转移/品类条件经验分布 + 相同下界约束）
  5. `Gen-Module`（仅在通过前置检验后启用，二选一）：
     - **分支 A（生成式箱序预测）**：轻量条件生成模型采样未来 1–2 步箱序。
     - **分支 B（生成式压力测试，推荐优先评估）**：用生成模型合成高风险长尾订单、质量区间扰动与最坏加速方向组合，在仿真闭环中自动发现策略失效模式并反哺 MATLAB/Simulink 参数/安全裕度校准。
- **统一验收指标**：
  - 装载箱数、完整订单数/率、离线可达上限对照（沿用 `diagnose08.py` 诊断逻辑）；
  - **共同前缀 8/16 方向稳定裕度均值与 P5/最坏分位数**、实际完成订单稳定裕度（避免少装拉高均值）；
  - 单步决策耗时（ms/箱）与配对差值 Bootstrap 95% 置信区间；
  - 抽取 20–30 个覆盖高低准静态裕度的终态托盘，导入 **Simscape Multibody** 执行时变制动/转弯动态测试，汇报准静态界与动态失稳阈值的秩相关系数及假阳性案例。

### 3.4 明确淘汰条件（Kill Criteria）

1. **条件预测路线淘汰**：在 BED-BPP 测试集与 OOD 集上，生成式箱序预测相对 `Empirical-1Step` / `Markov-1Step` 在完整订单率与共同前缀稳定裕度上无统计显著增益（95% CI 包含 0），或单步耗时 > 200 ms → **立即淘汰“生成式箱序预测”**，全面转向 **分支 B（生成式对抗/长尾压力测试 + Simscape 动态验证闭环）**。
2. **稳定裕度退化淘汰**：任何新策略导致共同前缀八方向稳定裕度均值或 P5 尾部分位数低于 `Reserve` 基线 → 判定方案不合格，不得仅凭多装 1–2 箱通过验收。
3. **准静态-动态脱节淘汰**：若 Simscape Multibody 动态抽检显示 `contact3d.bracket` 准静态裕度与动态临界加速度相关性弱（如 Spearman $\rho < 0.5$）或高频出现高准静态裕度却动态倒塌且无合理解释 → 立即收缩运输安全宣称，重新审视模型假设（联动 DeepSeek 数学审计结果修正安全系数或接触假设）。

---

## 4. 事实、假设与建议速查

- **已核查事实**：MathWorks Global Student Challenge 截止 2027-03-05、100 分制（深度 20 + GenAI 20 + 实用 15 + 新意 15 + 质量 15 + 视频 15）、必须用 MATLAB/Simulink；Project #254 为 *Adaptive Palletizing with Simulation Optimization*；DARL-Pack (`arXiv:2612.10919`) 存在且已做在线静力平衡 + 避障；2026 年已有两篇 Diffusion RL 在线 3D-BPP 论文；BED-BPP 已开源；V0.9 一步预测在 IID 上降低了共同前缀稳定裕度。
- **待验证假设**：真实工业箱序（BED-BPP）是否具备足够强且能被轻量生成模型捕获的局部条件结构；准静态多方向内界能否稳定预测 Simscape 动态制动/转弯阈值。
- **核心建议**：先用 BED-BPP 跑完 `Reserve` / `Empirical` / `Markov` + 稳定裕度下界约束的小规模对照；同时尽早把 GenAI 定位从“押注箱序预测”转向更稳健且更贴合 MathWorks 评分标准的 **“生成式压力测试与失效模式发现 + MATLAB/Simulink/Simscape 动态验证闭环”**。
