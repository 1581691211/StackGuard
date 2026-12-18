## Gate Type
major_plan_fork

## Verbatim User Goal
> 冲刺 MathWorks Global Student Challenge 2026 #254 全球奖，已完 3D Simscape 校准、UR10e 闭环、等预算 3D GenAI 对照与 V1.0 在线基准；请以严苛评委视角审计全盘证据，找出最致命短板并定夺最后冲刺路线（仅据本简报判断，禁工具、禁读源码、禁改文件）。

## Context Summary
- 评分：深度20/GenAI20/实用15/原创15/文档15/视频15，截止 2027-03-05，须公开英文 GitHub + 3分钟视频（含 Simulink & GenAI）。
- SOCP 保持集：10 布局 256 方向 Clarabel SOCP 全最优且被内外锥夹逼 ≤2e-6g，732 见证解残差 ≤8.88e-16；`split_ground` 快于 `unit`。
- 3D Simscape R2026b（Stage1+2）：四角球接触避单点退化；SC1 滑移误差 0.02–0.72%/离散 0.62%，SC2 倾覆 +1.72%/Housner 摇摆 k-无关 0.04%；Stage2 4布局×3质量点全过 E1(0假安全,min=1.00)、E2(100%)、E3(Spearman=1.00)、MaxStep/2≤1.02%；`diag_band` 16方向极坐标图贴合 SOCP，3D 轴向/对角比 1.350（注：`M4/A_ramp(315°)=1.240<1.25`；0.85·disk 棘轮全 settled）。
- Track B #254 UR10e（35.4s）：原生 `linprog` 误差 ≤7.2e-13g（0.066s）；6可变箱 IK 0.00mm/0碰撞，Box5 静可行但 cert=0.154g<0.25g 触发真实拒绝并重规划至 0.554g，过 Simscape 复验(0.003°)；`diag_band` 315°@0.23g 重规划前倾覆(6.64°/72.4mm)→后 cert=0.392g 实测 0.00° 存活。
- Track C 等预算 3D GenAI（96次 3D Simscape，B=24/法，a/M4∈[0.65,0.98]）：预注册 `GenAI_Hybrid`(12冻结假设+12精修) 14/24失效、6/8 独立家族、最深 0.820×M4（胜 `Physics_Rules` 11/24、3/8、0.850；`Random_LHS` 2/24、2/8；`Adaptive_BO` 1/24、1/8）；0非法、25%近似重复(<30%)；全部 28 失效被 StackGuard 鲁棒证书 28/28(100%) 拦截。
- V1.0 在线 144 订单：`v10_cert_forecast` 保持 36/96 完成(484/485箱)，挽回 `v09_forecast` 稳定性 `+0.00631g` (95%CI `[+0.00156,+0.01280]`)，p05 尾部 +7.4%(V0.9) / +13.3%(OOD)。
- 已知短板：(1) Track C 单一种子且 25% 近似重复；(2) 未接 BED-BPP 真实订单；(3) Track B 两张 3D 图无头 0B 待补；(4) 未做 Unreal Sim3D 联调。

## Candidate Options
- **Option A（聚焦补强+锁定主线）**：以 `v10_cert_forecast` 升 V1.0 候选；补 Track C 去重多种子 + 1 组 BED-BPP 真实订单验证 + 补 UR10e 3D 图与 Mechanics Explorer 倾覆录屏，锁定英文主仓与 3 分钟视频。
- **Option B（重投 Sim3D Unreal 联调）**：暂缓文档视频，先建完整 Unreal Sim3D 传送带与逐箱 Simscape 在环重规划。
- **Option C（收缩 GenAI 主张）**：保 V0.9 基线，放弃 Track C GenAI 搜索增益主张，仅以 GenAI 做解释/文档，全押数学+Simscape 深度。

## Requested Reply Format (<= 600 中文字符)
1. 推荐选项及核心理由
2. 评委最可能一刀捅穿的 2 个隐藏漏洞（按致命度排序）
3. 下一步最具体执行清单（≤3条）
4. 仍需人工拍板的事项
