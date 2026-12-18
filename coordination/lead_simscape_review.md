# 主负责人复核记录：3D Simscape 多箱验证与 #254 闭环协议（2026-12-18）

综合审阅：`coordination/deepseek_simscape_review.md`（DeepSeek 第二轮物理/数值审计）与 `coordination/muse_simscape_review.md`（Muse 第四轮评委级评审），基于已冻结参考集 `experiments/v10_simscape/simscape_fixtures.json`。

## 1. 采纳的核心结论

### 来自 DeepSeek 审计
1. **避免平面—平面退化接触**：Simscape Multibody `Spatial Contact Force` 在两个平行 `Brick Solid` 间只输出单一非唯一最近点，会破坏压力中心物理。采纳 **接触 patch 四角小球代理（`Sphere Solid` 对 `Brick Solid`）**，球半径 $r \le 0.02 \min(\text{patch 边长})$（2–5 mm），使支撑多边形与 LP patch 逐点重合，并可直接观测压力中心 $\mathbf{p}(t) = \sum \mathbf{x}_i N_i / \sum N_i$。
2. **静止临界裕度隔离**：实测复算确认 `edge_0` 最坏静止净距仅 `2.58 mm`（临界悬挑），标记 `marginal: true` 仅作解析参考；正式 Simscape 悬挑倾覆测试改用内移 20 mm 冻结的 `edge_0_m20`（`rest_margin = 22.59 mm`，180° 准静态容量 `0.0566 g` vs 0° `0.6320 g`）。
3. **冻结 `diag_band` 反例**：将 DeepSeek §2.6 对角窄带反例按 ×0.4 缩放至标准 `1.2 × 1.2 × 0.84 m` 托盘尺度，质量盒 `[[0.8, 1.2], [0.8, 1.2], [10.0, 16.0]] kg`、$\mu=0.65$，在 0° 与 11.25° 偏移网格共 32 方向完成 SOCP 校验：`worst_disk = 0.1945 g`（315°/135°），四方向轴向评分 `0.2625 g`（高估 **35.0%**）。
4. **双解析自检前置**：任何多箱仿真开始前，必须通过单箱库仑滑移（含 $k, v_{\text{th}}$ 不变性）与高箱倾覆/Housner 摇摆/脉冲容量两项解析自检；使用 `ode23t`（`RelTol 1e-6`, `MaxStep <= 2e-4 s`）并核验 `MaxStep/2` 步长收敛。
5. **多质量点对照与摇摆棘轮证伪**：接受“准静态最坏质量角点与脉冲最坏质量角点在 $\mu$ 饱和及悬挑族结构性不同”，矩阵对每布局测试多质量点并保留摇摆棘轮（$N \le 10$ 次亚圆盘脉冲）边界验证。

### 来自 Muse 评审
1. **双轨一体化闭环**：轨道 A（Simscape Multibody）定位为**动态安全预言机**，轨道 B（#254 Robotics System Toolbox / Sim3D）定位为**在线决策与执行器**，共享同一数据模式与门控反馈接口。
2. **GenAI 严格定位与淘汰门槛**：GenAI 仅用于跨离散—连续空间提出可解释失效假设家族（再由优化器精修），不与贝叶斯优化硬拼连续参数；若两轮等预算未超过“物理规则 + 优化器”或非法/重复率 > 30%，果断收缩为代码/解释角色。
3. **阶段里程碑与视频主线**：第一版先打通 4 布局沉降、步长收敛 `< 5%` 与极坐标校准，再接入 UR10e 机械臂 6 箱无碰撞放置 + 真实门控重规划，最终以 `diag_band` 分屏对比支撑 3 分钟视频。

## 2. 主负责人独立复核与更正

1. **更正 Housner 自由摇摆周期解析式（Self-Check 2）**：
   - DeepSeek §2.4 对 `0.15 × 0.15 × 0.60 m`、`m = 2 kg` 高箱从 $2^\circ$ 释放给出的自由摇摆周期为 $T = 2\pi\sqrt{\kappa/(gR)} = 1.288\text{ s}$。
   - 独立非线性 ODE 复算（`solve_ivp` 积分 $\ddot\theta = -p^2 \sin(\alpha - \theta)$，其中 $R = 0.309233\text{ m}$、$\alpha = 14.0362^\circ$、$\kappa = \frac{4}{3}R^2 = 0.1275\text{ m}^2$、$p = \sqrt{gR/\kappa} = 4.87778\text{ s}^{-1}$）表明：刚体摇摆块具有 V 形势阱，恢复力矩在 $\theta=0$ 处非光滑，其周期依赖初始释放角 $\theta_0$（Housner 1963），**而非**单摆线性周期 $2\pi/p$。
   - 从 $\theta_0 = 2^\circ$ 静止释放至首次回落撞击 $\theta = 0$ 的**精确四分之一周期**为 **`t_1/4 = 0.11706 s`**（线性化 Housner 公式 $\frac{1}{p}\operatorname{arccosh}\frac{1}{1-\theta_0/\alpha} = 0.11661\text{ s}$，无阻尼整周期 `0.46825 s`）。同时复算确认 DeepSeek 给出的准静态倾覆限 $a^* = g b/h = 2.4525\text{ m/s}^2$（`0.2500 g`）与脉冲倾覆速度 $\Delta v_c = \sqrt{2g\kappa(R-h)}/h = 0.5066\text{ m/s}$ **完全精确**。
   - **决策**：Self-Check 2 以**首次回落时间 `t_1/4 = 0.1171 s ± 5%`** 替代 $1.288\text{ s}$（同时消除撞击恢复系数对整周期的干扰）。
2. **水平加速度激励实现（固定托盘 + D'Alembert 体积力）**：
   - 托盘固连于世界系，在每箱质心施加世界系水平惯性力 $\mathbf{F}_i(t) = -m_i a(t)[\cos\theta, \sin\theta, 0]$（已对照 `contact3d.py` 第 42 行严格核对符号：托盘加速度 $+\mathbf{u}$ 对应箱体质心惯性力 $-\mathbf{u}$）。该建模在数学上与无旋转加速托盘完全等价，彻底消除 `Simulink-PS Converter` 二阶微分滤波滞后，并保持 Mechanics Explorer 视角居中。

## 3. 分阶段执行顺序

- **Stage 1（前置标定与模型验收，MATLAB Online R2026b 实跑）**：运行 `matlab/simscape/run_simscape_stage1.m` — (a) 探测 R2026b `sm_lib` 参数名；(b) 执行双解析自检（滑移 + $k/v_{\text{th}}$ 不变性；高箱准静态倾覆 + $2^\circ$ 自由摇摆首次撞击 + 脉冲倾覆）；(c) 验证 4 个冻结布局在 0.3 s 重力沉降下的零异常漂移（沉降位移与初始净距受控）。
- **Stage 2（冻结多箱校准矩阵 + 棘轮证伪）**：Stage 1 全项通过后，在已标定参数下运行冻结多箱斜坡/脉冲/摇摆棘轮矩阵，产出 `A_crit(θ,τ)/r_in` 极坐标表与淘汰项 E1–E6 判定。
- **Stage 3（轨道 B：#254 机械臂闭环与同预算对照）**：基于 `Robotics System Toolbox`（UR10e）实现 6+ 可变箱无碰撞放置、轨迹加速度提取与 StackGuard 门控真实拒绝/重规划。
