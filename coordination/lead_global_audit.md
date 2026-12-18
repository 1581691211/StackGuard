# 主负责人复核记录：Claude Opus 5.5 全球奖冲刺审计（2026-12-18）

对应审计报告：[claude_global_audit.md](claude_global_audit.md)（TriBody `major_plan_fork` 关口 `stackguard-v10-global-prize-audit-20261218`，咨询 `EV-390119`，回执 `EV-706682`，独立空目录 `claude-opus-5-5-high` Plan 模式）。

## 1. 采纳的战略裁决

1. **采纳 Option A（修正版）**：放弃重投入 Unreal Engine Sim3D 联调（ROI 过低），也不主动放弃 GenAI 20 分赛道；按 6 大评分维度聚焦补齐最致命短板与 30 分的文档/视频交付。
2. **接受两项最尖锐的评委漏洞诊断并立即修正口径**：
   - **Track C GenAI 严谨口径**：单一种子 `14/24` vs `11/24` 统计未达显著（$p \approx 0.5$），且存在 `25%` 近似重复。在完成 **去重 `< 10%` + `≥ 5` 种子预注册复跑** 前，绝不宣称“GenAI 显著优于物理规则”；当前仅如实报告“单种子同预算下覆盖独立失效家族数翻倍（`6/8` vs `3/8`）、挖出最深越界 `0.820×M4` 与 5 脉冲棘轮 180° 倾覆，全部 28 例由鲁棒证书 100% 拦截”。
   - **消除仿真自洽与指标歧义**：
     - 明确交代 V0.9 96 订单的 `36/96` 完成率背景（V0.8 `diagnose08.py` 已证明 16/96 数学超体积、离线上限仅 52/96，故 `36/52 = 69.2%`）；
     - 严格保留预注册门槛 `E6 = 1.240 < 1.25` 为**已知未达标偏差**，绝不事后改门槛，并并列报告物理机制（`3.2 mm` 接触球微增等效杠杆臂）与实测 3D 轴向/对角比 `1.350`；
     - 下一步（Codex 17:13 恢复后）优先补跑 **Track C 5 种子去重复现**、**BED-BPP 公开数据许可核验与真实订单测试**、以及桌面端补录 **UR10e 3D 图 + Mechanics Explorer 倾覆对比视频**。
3. **本轮已同步交付**：
   - 竞赛级英文主仓说明：[SUBMISSION_README.md](../SUBMISSION_README.md)
   - 3 分钟展示视频逐镜脚本与录屏指引：[docs/VIDEO_SCRIPT_3MIN.md](../docs/VIDEO_SCRIPT_3MIN.md)

## 2. 仍需用户最终拍板的 5 项事项（源自 Opus 审稿）

1. 若 Track C 5 种子去重复跑后 `GenAI_Hybrid` 失效率仍不具统计显著性，是否正式将 GenAI 主张定格为“高覆盖独立失效家族发现 + 可解释假设生成”？
2. `v10_cert_forecast`（36/96 完成、484/485 箱、p05 尾部 +7.4%/+13.3%）是否待 BED-BPP 测试完成后再正式替代 V0.9 基线？
3. 确认保持 `E6 = 1.240 < 1.25` 为诚实记录的预注册偏差（不改门槛）。
4. 核实 BED-BPP 公开数据集的许可协议后接入 1 组真实订单验证。
5. 确认正式放弃 Unreal Engine Sim3D 联调，将全部视觉精力投入 Simscape Mechanics Explorer + Robotics System Toolbox UR10e 动画录屏。
