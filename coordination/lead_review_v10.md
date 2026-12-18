# V1.0 重启阶段负责者决策（2026-12-18）

有效基线 b13b47a；主分支从接管提交继续，旧 V1.0 只供审计。已对全部 Python 源码、阶段说明、历史汇总及实验日志恢复上下文，亲自重跑 V0.9 的 96 订单，与历史统计一致。重新设计采用独立开发性实验，后续验证与测试数据需严格分离。

## 环境、分工与证据

- 本机 TriBody 已运行于 127.0.0.1:8765，探针确认 agy CLI 登录（Gemini 额度约 88.6%，仅为当时快照）。TriBody 用于任务状态记录；其默认真实执行模板面向 Codex，Gemini 通过本机 agy 实际运行。Antigravity、Muse、DeepSeek Harness 均有已验证的桌面窗口。Gemini 文献报告及生成排列已落盘；Muse 的独立回复由主负责人从可视界面整理。DeepSeek 已经在其独立桌面会话读取项目数学源码。
- Python 3.13.14 / NumPy 2.5.3；已安装 SciPy 1.17.0 以恢复缺失依赖。MATLAB 在 PATH、常见安装目录、Windows 卸载注册项中未检出；Simulink/Simscape 许可证与可执行环境仍需确认。

## 官方与近邻原文复核

- [MathWorks Global Student Challenge 2026](https://www.mathworks.com/academia/students/competitions/student-challenge/global-student-challenge.html) 已核验官方规则和条款：在读学位学生、年满18岁、非 MathWorks 员工，注册及提交截止 2027-03-05，公告 2027-04-20。必须提交公开英文 GitHub、演示 Simulink 和生成式 AI 的短视频。评分为深度20、GenAI20、实用15、原创15、代码/文档15、视频15；同分依次按深度、实用、原创性。个人实际资格、报名、许可证及最终公开提交状态待确认。Gemini 报告中的赛事 URL 有误，以本条官方链接为准。
- [官方 Robotics 项目清单](https://github.com/mathworks/MATLAB-Simulink-Challenge-Project-Hub/blob/main/megatrends/Robotics.md) 与 [Project #254 原题](https://raw.githubusercontent.com/mathworks/MATLAB-Simulink-Challenge-Project-Hub/main/projects/Adaptive%20Palletizing%20with%20Simulation%20Optimization/README.md) 均已打开。原题包括按箱体数据自适应规划托盘、Sim3D 验证轨迹与布局、Simulink 控制闭环和 URSim/RTDE 路径，允许未知尺寸传送带以及未来订单预测扩展。研究必须最终接入原题工程系统，不应只交 Python 数学程序。
- [DARL-Pack，Lee、Ko、Nam，2026-12-07](https://arxiv.org/html/2612.10919v1) 已核对原文方法、实验与限制。它有静力及倾斜稳定性检查（2°）和机器人运动几何检查，不能简化成只检验零加速度。采用 RoboBPP 的 Repetitive、Diverse、Long Board 数据及 RS 合成基准；原 RoboBPP 测试集私有，所以论文自己留出数据及随机种子流。静力可行性加在线码垛本身已有强先例。
- [Oliveira、Lima、Queiroz、Miyazawa，2021](https://doi.org/10.1590/0101-7438.2021.041.00240379) 已核对全文第3节。三维容器装载已有基于刚体、接触点、向心水平力及摩擦的稳定性方法，并采用容器侧向作用假设。水平加速度与接触力平衡的组合已有直接先例，仍需搜查二维可行域投影、全向裕度界及质量不确定性近邻文献。
- [AR2L，Pan、Chen、Lin，NeurIPS 2023](https://arxiv.org/html/2310.04323) 已核对原文第4节；通过对可观察箱序作有限窗口置换、训练攻击策略来找失败，并平衡平均和最坏收益。因此生成困难排列本身不足以证明原创。未来必须和预算匹配的搜索及反馈机制比较，并保持订单分布约束。
- [Diffusion RL, Han 等，2026-04](https://arxiv.org/abs/2604.10953) 与 [Li、Xu，2026-10](https://arxiv.org/abs/2610.32241) 摘要确认扩散式在线装箱策略已存在。未核验全文细节。
- [BED-BPP，Kagerer 等，2023](https://floriankagerer.github.io/dataset/) 作者页面确认 10003 订单、平均43箱、平均最长重复 n-gram 8、尺寸、重量、品类及箱序字段。真实订单结构值得检验，但须复核原论文的数据生成/排序规则、许可与原始尺寸分布。当前 4×3×6 细小网格与其真实尺寸不同，不能直接用取整投影声称真实工业性能。
- [RoboBPP 原论文，Wang 等，2025](https://arxiv.org/html/2512.04415v1) 第3节确认重复数据16867条时间有序记录，训练子集公开、测试子集私有。公开训练集可以自行划分实验数据，不能宣称在官方私有测试集上验证。应检查公开数据字段和许可后再落地。

## 决策与下一阶段

1. 以固定接触模型的全向加速度域作为数学研究入口。先完成凸投影、内外近似与多方向数值界的小规模验证，并考察三维质量角点削减。通用凸几何结论已有成熟背景，需靠针对码垛约束的数学改进及可检验工程性能建立贡献。
2. 将生成候选箱序的初步试验限定于三组合成多重集，每种方法每组4次评价。实际输出与结果保存在 experiments/v10_reopen。Gemini 产生了更多几何失败，但最坏装载数没有超过确定性排序，未发现力学拒绝。暂不扩大当前开环生成方案；后续仅当引入力学失效标签、独立动态验证及反馈约束后才测试生成式闭环。
3. 真实数据前置审查：先读取 BED-BPP/RoboBPP 数据说明与许可，验证箱序结构是否真的支持预测。划分按订单/时间，训练拟合、验证调参，冻结测试；先做 Reserve、均匀、经验分布、一阶条件分布及稳定性约束的公平比较。分布无信息或简单基线已足够时停止复杂生成预测。对于无可用真实数据的仿真机制明确标注。
4. MATLAB/Simulink 实施路径：先复现接触 LP 与解析单箱等案例（Optimization Toolbox）；将在线放置器接入官方可变箱输入示例，使用 Robotics System Toolbox 与 Sim3D 验证轨迹和碰撞；Simscape Multibody 以同几何、可校准接触/摩擦及受控加速度历程对照准静态区间，报告位移、转角、滑移/倾覆、失效阈值与计算成本。必须核验本机或合法可用的 MATLAB 环境后实际运行。
5. 工程验收：在独立测试中比较完整订单数/装箱数、实际装箱体积、相同订单的共同前缀裕度及完整/实际布局裕度、尾部风险、失败原因及时间。报告配对置信区间。对跨箱序的压力测试按相同多重集与预算比较，避免用少装后的终态裕度替代工程表现。仅在确实验证的指标上作结论。
