# Gemini 动态故障提议任务（开发性，等预算）

仅依据本提示直接输出 JSON，不调用工具、不运行程序。现有独立单箱切向弹性/阻尼-粘塑性滑移模型，试验29组中，28组峰值低于理想静摩擦上限（静态加速度上限 μg），11组有模型内塑性滑移起始，但没有一组超过5mm；超静态正控滑移约73.7mm。新开发实验用有限正弦交变加速度，峰值 r μg，频率 f_ratio*f_n，f_n=sqrt(k/m)/(2π)，完整 cycles 周后归零并等待0.6秒。方程：T_trial=k*e+c*v；p_dot=sign(T_trial)*max(abs(T_trial)-μmg,0)/(eta+c)；T=T_trial-c*p_dot；v_dot=a-T/m，e_dot=v-p_dot。c=2*zeta*sqrt(m*k)。目标在合法的亚静态峰值下使 max|p| 尽量大，探索可能超过5mm的代理模型失效，不推断真实货物安全。

设置0：m=2kg,k=4000N/m,zeta=.03,μ=.4,eta=10Ns/m。设置1：m=2kg,k=8000N/m,zeta=.15,μ=.45,eta=10Ns/m。每组恰好6个互不相同的参数，r∈[.6,.95]，f_ratio∈[.6,1.4]，cycles为1..5整数。依据弹性共振、屈服后软化/阻尼等机理提议。不准用真实仿真结果，不准运行程序。完整 JSON 数组格式：[{"setting":0,"proposals":[{"r":0.85,"f_ratio":0.92,"cycles":4,"rationale":"中文理由"},... ]},{"setting":1,"proposals":[...]}]。仅输出 JSON，无 Markdown 围栏。每组与随机、确定性物理规则和适应性数值搜索的六次调用公平比较。
