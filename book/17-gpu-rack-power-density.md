# FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造

> **一句话**：当高速铜缆的信号半径把 72 颗 GPU 锁进同一台机柜、单柜功率从 2020 年全球均值 8.4 kW 跨到 120–142 kW 时，机柜后部装不下标准配电条、空气带不走热量，万卡集群在 0.2–3 Hz 频段的同步迭代还会把单柜跳变直接放大成站级数十兆瓦冲击。
>
> 🎯 **这篇文档解决什么问题**：
> - 为什么为双路 2N 供电设计的机房，接进 4 台风冷 8 卡 GPU 服务器（整柜 40.8 kW）后，单路例行检修会直接导致整柜断电并中断跨柜训练？
> - 为什么冷板液冷带走了 85% 热量后，机柜排风仍越过 65 ℃ 电源线耐温上限，且标准 60 A 或 63 A 双路机柜配电单元（rPDU）连单路径供电都凑不够？
> - 为什么监控上 15 分钟平均功率只有额定值的 70%–90%，行级母线槽脱扣器却因热记忆跳闸，或者柴油发电机组在总负载未超铭牌时欠频停机？
> - 为什么电源架内置每卡 65 J 电容能削平毫秒尖峰，却拦不住大语言模型每几秒一次的集合通信功率谷值？
>
> 使用方式：第 1 章拆解单柜功率从 8.4 kW 跃迁至 142 kW 的硬件动因与机械载荷边界；第 2 章推演 208 V 至 800 V 交直流配电、rPDU 选型、电源架冗余与行级母线算术；第 3 章核算风冷上限及 85:15 液风混合排的水流量与残余风量；第 4 章量化同步训练功率摆动、方波有效值（RMS）发热与多级平抑边界；第 5 章复盘两起电网级数据中心振荡公开事故与两个配电柴发算例；值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **推高单柜密度的直接约束是高速铜互联的物理半径**：训练加速卡热设计功耗（TDP）在五代间从 V100 的 300 W 涨至 B300 的 1,400 W（4.67 倍），同时第五代 NVLink 为维持单卡 1.8 TB/s 带宽采用逾 5,000 根低损耗无源铜缆组成机柜背板，迫使 72 颗 GPU 塞进单柜，把单柜功率从 2020 年全球均值 8.4 kW 推高到 GB200 NVL72 的 120 kW（14.3 倍）与 GB300 NVL72 的 142 kW（16.9 倍）。
- **机柜配电在 170 kW 与 400 kW 处存在两道物理分水岭**：液冷分液管占去机柜后部一侧通道后通常只容得下 2 条竖装 rPDU，标准 240/415 V 60 A（80% 降额，双条 69.0 kW）或 230/400 V 63 A（双条 87.2 kW）均喂不饱百千瓦单柜，需换定制 125 A rPDU（双条 143.8 kW）或改走电源架加 50–54 V 直流母排；内置交流电源模块（PSU）与柜内低压直流母排的实用上限分别约为 170 kW 与 400 kW，跨过 400 kW 后整流需外移至旁置 800 V 直流电源柜。
- **液冷接走 85% 热量后，同排剩余 15% 空气尾热仍不可裸跑**：8 台 120 kW 机柜组成的 960 kW 计算排中，85% 液冷负荷（816 kW）在 10–15 ℃ 温差下需 787.3–1,228.0 L/min 冷却液流量，而网卡、光模块与电源架散出的 144 kW 残余空气热量在 15 ℃ 温升下仍需 17,079 CFM 风量，漏配风侧会导致光模块先于 GPU 过热闪断。
- **同步训练抹平了多机柜统计复用，方波电流打出近两成额外焦耳热**：异步业务在 200 柜叠加后总功率窄幅落在 67.0%–73.0%，而同步训练在计算与集合通信间按 0.2–3 Hz 同相跳变，在万卡集群上形成数十兆瓦阶跃；在 40% 与 100% 间按 50% 占空比切换的方波平均功率为 70.0%，有效值却达 76.2%，导体 $`I^2 R`$ 发热比同均值稳态负载高出 18.4%。
- **功率平抑按毫秒与秒级分层解耦**：GB300 电源架每卡 65 J（整柜 4,680 J）电解电容按单柜 48↔120 kW 方波估算只能完全削平 3.85 Hz 以上的波动；面对 0.2 Hz（半周期需 90.0 kJ）至 3 Hz 的迭代摆动及作业启停，需叠加编译器重排、最低功耗地板、斜率封顶与功率燃烧器（Power Burner）或站级锂电储能。

落回全书四个核心维度：在电力连续性上，百千瓦单柜改写了分支断路器、电源架 N+N/N+1 冗余、行级 1,406–1,992 A 母线槽与 575 kW 功率块的选型边界，并把毫秒级阶跃压力传给 UPS 与柴发；在热余量上，40.8 kW 成为风冷工程分界，百千瓦机柜转为冷板液冷与残余风冷双回路耦合；在物理故障域上，一整排 960–1,360 kW 计算柜由铜背板 NVLink 域、行级母线与分液环路串联，单条母线脱扣或同源 UPS 停机即可中断整组分布式训练；在硬件可靠性上，每几秒重复的数十兆瓦级功率循环既加速配电触头老化，也在芯片裸片制造约 20 ℃ 热循环并诱发界面材料退化。

![单柜功率跨过百千瓦同步改写电与冷四层边界](assets/17-gpu-rack-power-density/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制与算术 | 首选观测与核查工具 |
| --- | --- | --- | --- |
| 第 1 章 | 单柜功率为何六年从 8.4 kW 涨到 142 kW，地面和线缆先撞什么限制？ | 加速卡 TDP 演进、NVLink 铜背板半径、1,800 kg 静动载与 C21/C22 高温插头 | 铭牌核算、楼板荷载签证、排风测温 |
| 第 2 章 | 208 V、400/415/480 V 交流与 50–54 V、800 V 直流怎么选，rPDU 与母线怎么配？ | 交直流电流公式、DGX H100 三路 N+1、双 rPDU 瓶颈、8×33 kW 电源架与 575 kW 功率块 | `cmsh` 的 `powershelfoverview`、`powercircuit overview` |
| 第 3 章 | 风冷为何止步约 40 kW，液冷带走 85% 后行级要配多少水与风？ | 157 CFM/kW 准则、42U 密度比（32 卡对 168 卡）、960 kW 排流量与 144 kW 尾热 | `cmsh` 的 `liquidcoolingoverview`、CDU 流量计 |
| 第 4 章 | 训练为何产生数十兆瓦冲击，电容、固件与储能各拦哪段频率？ | 200 柜同相/异相叠加、方波 RMS 发热 +18.4%、GB200 ≥20% 死区与 GB300 65 J/卡下限 | `nvidia-smi` 毫秒采样、20 点/周波录波器 |
| 第 5 章 | 真实电网和机房在周期算力负载下出过什么故障？ | Dominion 14.7 Hz 极限环与 0.4 Hz 线路告警、ERCOT 23 Hz 振荡、母线与柴发算例 | PMU、DFR 频谱分析、脱扣器热记忆日志 |
| 第 6 章 | 新柜上架、日常巡检、转柴发或功率振荡时按什么阈值处置？ | 12 条量化检查项（均流、母排电压、RMS 电流比、残余风温、斜率封顶与录波） | NVIDIA Mission Control (`cmsh`)、Redfish、BMS 联动 |

## 第 1 章 · 密度跃迁的硬件根源：从 8.4 kW 通用机柜到 142 kW 整柜超算

Uptime Institute 在 2020 年全球数据中心调查中统计，剔除 30 kW 以上离群点后，全球机柜平均功率密度仅为 8.4 kW/柜，71% 受访运营方最常见的机柜密度低于 10 kW（集中在 5–9 kW）[[1]](https://www.lrsitsolutions.com/Resources/f2693775-9704-4281-a0dd-3116d05d0b36/UptimeInstituteAnnualSurvey2020.pdf)。短短六年里单柜功率翻了十余倍，推手是芯片功耗膨胀与柜内无源铜互联半径同时收紧。

### 1.1 单卡功耗涨 4.67 倍叠加铜背板半径，迫使计算单元整柜紧耦合

在芯片层，Schneider Electric 第 110 号白皮书汇总了五代训练加速卡 TDP 轨迹：V100 为 300 W，A100 为 400 W，H100 升至 700 W，Blackwell B200 达 1,000 W，B300 达 1,400 W，五代放大 4.67 倍[[12]](https://download.se.com/files?p_Doc_Ref=SPD_WP110_EN)。单台 8U 风冷 8 卡服务器 NVIDIA DGX H100 最大系统功耗随之达到 10.2 kW，且训练时预期平均功率与峰值功率同为 10,200 W[[2]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/_downloads/9928713c379aa7ae4ab09fc22506fa01/nvidia-dgx-superpod-data-center-design-dgx-h100.pdf)。

若只是单机变热，工程上本可拆柜摊薄密度；堵死这条退路的是高速电互联衰减。H100 代际单机 8 卡构成一个 NVLink 域，DGX SuperPOD 指南将 InfiniBand 线缆长度限制在 50 m 内，推荐每柜部署 4 台 DGX H100（40.8 kW/柜，8 柜组成 326.4 kW 可扩展单元 SU）[[2]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/_downloads/9928713c379aa7ae4ab09fc22506fa01/nvidia-dgx-superpod-data-center-design-dgx-h100.pdf)。到了 Blackwell 代际，大模型张量与专家并行需将 NVLink 域从 8 卡扩至 72 卡（单卡双向带宽 1.8 TB/s，整柜 All-to-All 聚合带宽 130 TB/s、AllReduce 带宽 260 TB/s）。若全用光模块，数百只收发器既额外耗电几十千瓦又拉低可靠性；无源铜缆零功耗但百 G SerDes 有效传输距离仅一两米。因此 GB200 NVL72 在柜背用四组线匣封装逾 5,000 根同轴铜缆，将 18 台 1U 计算托盘（每托盘 2 颗 Grace CPU + 4 颗 GPU）与 9 台 1U NVLink 交换托盘盲插在同一垂直背板内[[5]](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)，单柜功率直接跳上百千瓦台阶。

![单柜功率六年放大逾 16 倍且突破风冷上限](assets/17-gpu-rack-power-density/fig-02.svg)

对照公开披露的六个代表性台阶：

- **通用风冷基线（8.4 kW/柜）**：2020 年全球调查均值，71% 站点常见密度低于 10 kW。
- **风冷 8 卡 GPU 整柜（40.8 kW/柜）**：4 台 DGX H100 叠放（$`4 \times 10.2 = 40.8\text{ kW}`$），为 2020 年均值的 4.9 倍，受散热限制官方不建议单柜超 4 台[[3]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/electrical.html)。
- **开放机柜单电源架台阶（60.0 kW）**：OCP Open Rack V3 HPR V2 72 kW 电源架规范配置 6×12 kW PSU，按 N+1 与双路输入提供 60 kW 可用输出[[11]](https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf)。
- **初代 72 卡整柜（120 kW/柜）**：DGX GB200 NVL72 标称功耗约 120 kW（2020 年均值的 14.3 倍、DGX H100 四机柜的 2.94 倍，8 台计算柜合计约 960 kW）[[4]](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html)。
- **云厂高密计算排（140 kW/柜、1,360 kW/排）**：Microsoft Fairwater AI 超级工厂单柜容纳 72 颗 Blackwell GPU、功率约 140 kW，单排高达 1,360 kW（约 9.7 台满载柜当量），并以两层楼立体排布缩短光铜缆距离[[9]](https://blogs.microsoft.com/blog/2025/11/12/infinite-scale-the-architecture-behind-the-azure-ai-superfactory/)。
- **升级版 72 卡整柜（142 kW/柜）与下一代电源架**：GB300 NVL72 最大整柜功率升至 142 kW（2020 年均值的 16.9 倍）[[6]](https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory/latest/components.html)；NVIDIA Base Command Manager（BCM）11 手册披露的 Vera Rubin 参考架构已配置每柜 4 台 3U 110 kW（54 V DC）电源架，总装机达 440 kW[[7]](https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/powershelf)。

### 1.2 超过 1,800 kg 的柜重、6,000 磅盲插合力与 65 ℃ 电源线耐温死角

单柜跨过 100 kW 时，施工交接最先撞上结构承重与高温排风两道机械门槛。

其一是楼板与机架载荷。单台风冷 DGX H100 净重已达 130.45 kg；整柜液冷形态叠加 27 台计算/交换托盘、8 台电源架、铜母排与分液管后，满配柜重突破 1,800 kg（4,000 lb）[[12]](https://download.se.com/files?p_Doc_Ref=SPD_WP110_EN)。GB200 NVL72 柜体还额外加装逾 100 lb 加固钢材，以承受盲插背部铜线匣时高达 6,000 lb（26.7 kN）的总体配合力[[5]](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)。Schneider WP 110 给出的工程基线为：机架静载大于 2,270 kg、带载推行时的动载大于 1,600 kg，混凝土楼板按单柜超 3,000 kg 验算；活动地板在 AI 机房里主要用于走管与布线，其静动载能力（尤其搬运重柜时的动载）需单独评估，机柜外廓拓至至少 750 mm 宽、1,200 mm 深、48U 高。

其二是热通道线缆与风向。当排风温度可能超过 60 ℃ 时，信号与电力线需做高温降额或迁至冷通道，架顶交换机需在采购阶段指定接口侧进风、电源侧排风（C2P）前置安装，避免倒吸热风[[2]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/_downloads/9928713c379aa7ae4ab09fc22506fa01/nvidia-dgx-superpod-data-center-design-dgx-h100.pdf)。同时标准 IEC 60320 C19/C20 电源插头耐温上限仅 65 ℃，高温排风叠加满载自发热易致护套软化，需替换为耐温 155 ℃ 的 C21/C22 高温连接器（C21 母头兼容设备端 C20 公座）[[12]](https://download.se.com/files?p_Doc_Ref=SPD_WP110_EN)。

---

## 第 2 章 · 机柜与行级供配电改造：从 208 V 交流插座到 50–54 V 母排与 800 V 直流

导体截面积、插头体积与焦耳热损耗（$`I^2 R`$）均由电流决定。要把百千瓦功率送进占地不足 1 平方米的机柜而不堵死后部通道，供配电改造的主线就是逐级升压减流。

### 2.1 电压等级与电流算术：208 V、400/415/480 V 交流与 50–54 V、800 V 直流

三相交流线电流由线电压 $`V_{\mathrm{LL}}`$ 与功率因数 $`\mathrm{PF}`$ 决定（见 [FAC-03](./03-rack-power-budget.md)），直流电流直接由母线电压 $`V_{\mathrm{DC}}`$ 决定：

$$I_{\mathrm{AC,3\phi}} = \frac{P}{\sqrt{3}\, V_{\mathrm{LL}} \cdot \mathrm{PF}}, \qquad I_{\mathrm{DC}} = \frac{P}{V_{\mathrm{DC}}}$$

取满载典型 $`\mathrm{PF} = 0.95`$[[3]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/electrical.html)，同一台 120 kW 机柜在不同配电制式下的电流跨度达 16 倍：

- **北美传统 208 V 三相交流（350.6 A）**：按 NEC 连续负载 80% 降额，单条 120/208 V 60 A 三相支路可用功率仅 $`120\times 3\times 60\times 0.8 = 17.28\text{ kW}`$（WP 126 记 17.3 kW，双条 34.6 kW）；即使给 80 kW 机柜供电，1N 需 5 条回路、2N 需 10 条回路，而机柜加装扩展件最多也只装得下 6 条竖装 rPDU，空间直接破产[[13]](https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)。
- **主流 400 V / 415 V / 480 V 三相交流（182.3 A / 175.7 A / 151.9 A）**：欧亚常采用 230/400 V，北美高密机房普遍升压至 240/415 V 或 277/480 V，进柜电流比 208 V 砍半，使单柜 2–4 条支路接入成为可能。
- **柜内 50–54 V 直流母排（2,400.0 A / 2,352.9 A / 2,222.2 A）**：交流进电源架整流为低压直流后电流跃升至两千余安——120 kW 在 50 V 下为 2,400.0 A，在 OCP Open Rack V3 定义的 51 V（工作范围 46–52 V）与 54 V（52–56 V）下分别为 2,352.9 A 与 2,222.2 A[[10]](https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/)。低压直流只能靠柜背厚铜排就近盲插：GB200 NVL72 配置额定电流达 1,400 A 的高容量垂直母排（50/51/54 V 下单段承载 70.0/71.4/75.6 kW）[[5]](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)，上下分区馈电覆盖整柜；ORv3 要求单个 IT 盲插连接器至少承载 100 A（51 V 下 5.1 kW），配 1.5 A 功率检测针实现软插拔防拉弧，并支持压降差分监测[[10]](https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/)。
- **旁置 800 V 高压直流（150.0 A）**：单柜跨过约 400 kW 后，柜内 54 V 电源架与交流进线将挤占过多计算 U 位。Schneider WP 213 指出行业正收敛至旁置电源柜（Sidecar）输出 +800 V 或 ±400 V 直流，使 120 kW 电流回落至 150.0 A（600 kW 亦仅 750 A）；但直流电流无自然过零点且母线电容短路微秒级放电惊人，需配固态断路器或专用直流灭弧保护与重设计接地[[14]](https://download.se.com/files?p_Doc_Ref=SPD_WP213_EN&p_File_Name=WP213_V1.1_EN.pdf)。

![三种机柜配电架构依次卡在 170 与 400 kW](assets/17-gpu-rack-power-density/fig-03.svg)

### 2.2 rPDU 空间死锁与电源架冗余陷阱：从三路 N+1 到八架 N+N

在 40–170 kW 过渡区间，rPDU 选型与冗余接法存在两处高频踩坑点。

第一处是 40.8 kW 风冷 DGX H100 机柜的“伪 2N”断电陷阱。单台 DGX H100 含 6 颗 PSU，硬件要求至少 4 颗带电才能运行（N+2）。若沿用传统双路 2N 习惯只拉 A、B 两条 rPDU、每条接 3 颗 PSU，任一路停电检修都会使存活 PSU 跌至 3 颗，整柜 4 台服务器瞬间掉电——官方电气规范表 8 将该 2N 接法列为“不可接受”[[3]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/electrical.html)。合规接法是每柜接入 3 条独立 rPDU 构成 N+1（N=2）：平时每路带 13.6 kW（2 颗 PSU/机），单路失电后其余两路保住 4 颗 PSU、各带 20.4 kW。用 IEC 415 V 32 A（单路 21.85 kW，表 7 记 21.8 kW）时搁浅容量仅 1.4 kW（400 V 32 A 为 21.06 kW）；用北美 415 V 60 A（80% 降额，32.78 kW）则每路搁浅 12.3 kW。更需警惕的是：在仅有两套 UPS（A/B）的机房里，3 条 rPDU 必有 2 条同源挂在同一套 UPS 上，单条支路故障虽能容错，但任一套 UPS 整机停机检修仍会让半数机柜同时丢掉 4 颗 PSU 而宕机，唯有三套独立上游电源的增强型 N+1 才支持真在线检修[[3]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/electrical.html)。

第二处是 100–170 kW 液冷柜的双 rPDU 容量死锁。液冷分液管占去机柜后部一侧通道后，常规液冷柜最多装 2 条竖装 rPDU[[13]](https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)。按 Schneider WP 126 表 2 的三相标称容量核算：

![标准 60 A 与 63 A 双 rPDU 均带不动 120 kW 机柜](assets/17-gpu-rack-power-density/fig-04.svg)

非 IEC 最高标准规格 240/415 V 60 A（80% 降额）单条仅 34.5 kW（双条 69.0 kW，距 120 kW 缺 51.0 kW，1N 需 4 条）；IEC 最高标准规格 230/400 V 63 A 单条 43.6 kW，装满 2 条共 87.2 kW，仍缺 32.8 kW[[13]](https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)。要喂饱 120 kW，只能定制 240/415 V 125 A（单条 71.9 kW，双条 143.8 kW）或 IEC 230/400 V 125 A（单条 86.6 kW，双条 173.2 kW），或换 1,400 mm 超深柜塞入第 3 条 100 A rPDU（单条 57.5 kW，双条 115.0 kW，3 条 1N 共 172.5 kW，即约 170 kW 上限）[[13]](https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)[[14]](https://download.se.com/files?p_Doc_Ref=SPD_WP213_EN&p_File_Name=WP213_V1.1_EN.pdf)；若上游用母线插接箱，密闭盒体内的断路器还需再扣一道环境温升降额。

为此，GB200/GB300 NVL72 取消竖装插座 rPDU，由工业鞭线直供 8 台 1U 33 kW 电源架（每架 6×5.5 kW 单相风冷 PSU，8 架总装机 264 kW）[[4]](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html)[[7]](https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/powershelf)。在 120 kW 的 GB200 上，4+4 构成双路 N+N 冗余，单侧 4 架输出 132 kW（1.10 倍余量）；但到 142 kW 的 GB300（或瞬态冲上 >150 kW 的 GB200）时，单侧 132 kW 已低于峰值，单路市电失电时，需提前下调 GPU 功耗墙，避免单侧电源架过载。

### 2.3 行级母线槽、功率块颗粒度与 10 kA 短路故障电流约束

按 8 台 120 kW 机柜成排（960 kW，$`\mathrm{PF}=0.95`$）核算，行级三相总电流在 400 V、415 V、480 V 下分别达 1,459 A、1,406 A、1,215 A；Microsoft Fairwater 的 1,360 kW/排在 415 V 下更高达 1,992 A（480 V 下 1,722 A）。这倒逼上游配电做三项调整[[13]](https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)：

1. **列头功率块扩容至 575 kW 级**：传统 300 kW 列头 PDU 只够带 2.5 台 120 kW 机柜；Schneider 第 108 号参考设计采用 100% 连续额定的 800 A 主断路器（415 V 下 575 kVA/575 kW，按 575 kW 折 4.79 柜；$`\mathrm{PF}=0.95`$ 对应 546.3 kW 有功，折 4.55 柜，整柜接入最多带 4 台 120 kW 机柜），下游按 2.3 节算出的 1,406–1,992 A 行级电流选架空母线槽按柜插接。
2. **机柜入口短路电流压在 10 kA 以内**：上游变压器扩容后阻抗下降，低压侧预期短路电流随之增大，一旦机柜入口超过 10 kA，既超出常规分支保护分断能力，又大幅抬高电弧闪络能量等级；需用高阻抗变压器或限流电抗器把机柜端故障电流限制在 10 kA 以下。
3. **CDU 独立不间断供电与谐波隔离**：行间 CDU 大功率变频泵会注入特征谐波干扰同母线设备，且满载失流 3–4 s 即撞上芯片热降频墙、滞留液持续受热还可能局部沸腾（见 [FAC-07](./07-liquid-cooling.md)），需独立挂接带滤波治理的在线式 UPS。

---

## 第 3 章 · 风冷天花板与风液混合边界：为什么 40 kW 以上绕不开液冷，且不能拆掉风道

液冷成为高密 AI 机柜刚需，是因为空气极低的体积热容与庞大的散热器高度同时锁死了机柜风速与铜背板装机密度。

### 3.1 157 CFM/kW 风量准则与 42U 空间比：32 张卡对 168 张卡

25 ℃ 空气体积比热容仅 $`1.191\text{ kJ/(m}^3\cdot\text{K)}`$，而 40 ℃ 纯水为 $`4.146\text{ kJ/(L}\cdot\text{K)}`$、PG25 溶液为 $`3.987\text{ kJ/(L}\cdot\text{K)}`$，同体积液体携热能力约为空气的 3,480 倍（见 [FAC-07](./07-liquid-cooling.md)）。DGX SuperPOD H100 指南规定风冷 GPU 机柜最小风量为 157 CFM/kW（$`266.7\text{ m}^3/\text{h}\cdot\text{kW}^{-1}`$，对应平均空气温升 11.3 ℃）[[2]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/_downloads/9928713c379aa7ae4ab09fc22506fa01/nvidia-dgx-superpod-data-center-design-dgx-h100.pdf)：8.4 kW 传统柜仅需 1,319 CFM；40.8 kW 四机 DGX H100 柜升至 6,406 CFM（单机标称声功率级 $`L_{\mathrm{WA,m}}`$ 达 97–98.7 dB，冷通道建议宽 ≥1.22 m 并严封盲板）；假想 120 kW 全风冷单柜需 18,840 CFM、8 柜一排高达 150,720 CFM（256,075 $`\text{m}^3/\text{h}`$），迎面风速与风扇自耗电均越过工程边界。

垂直空间同样受限：Schneider WP 110 对比显示，42U 机柜最多叠放 4 台 10U 风冷 8 卡服务器（共 32 颗 GPU），改用微通道铜冷板后 8 卡节点缩至 2U，同柜理论可装 21 台共 168 颗 GPU（密度提升 5.25 倍）[[12]](https://download.se.com/files?p_Doc_Ref=SPD_WP110_EN)。没有芯片级液冷，72 颗 GPU 根本塞不进单柜铜背板的物理半径。

### 3.2 960 kW 计算排的 85:15 液风核算：816 kW 水回路与不可漏算的 144 kW 空气尾热

冷板只覆盖 CPU、GPU 与 NVSwitch 等高热流芯片；GB200/GB300 柜内的 ConnectX-7/ConnectX-8 网卡、BlueField-3 DPU、内存存储与 8 台风冷电源架仍向空气排热[[4]](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html)[[6]](https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory/latest/components.html)。按 85:15 液风分摊核算 8×120 kW = 960 kW 计算排：

![液冷接走 85% 热量后整排仍剩 144 kW 空气尾热](assets/17-gpu-rack-power-density/fig-05.svg)

- **二次侧液冷（85%，整排 816 kW、单柜 102 kW）**：10 ℃ 温差下纯水需 1,180.9 L/min（单柜 147.6 L/min）、PG25 需 1,228.0 L/min（单柜 153.5 L/min）；放宽至 15 ℃ 温差时纯水降至 787.3 L/min（单柜 98.4 L/min）、PG25 为 818.7 L/min（单柜 102.3 L/min）（BCM 11 手册 `liquidcoolingoverview` 命令的示例输出为 70.938 LPM、压差 31 kPa[[8]](https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/rackmanagement)）。
- **空气侧尾热（15%，整排 144 kW、单柜 18 kW）**：单柜残余风热已是 2020 年全球风冷柜均值的 2.1 倍；整排 144 kW 按 15 ℃ 温升仍需行间空调或背门换热器提供 17,079 CFM（29,018 $`\text{m}^3/\text{h}`$；按 157 CFM/kW 则为 22,608 CFM）。旧机房液冷改造若误拆风道或漏封盲板，400G/800G 光模块会先于 GPU 越过 70 ℃ 触发训练通信闪断（遥测见 [OBS-18](https://zyaochen.github.io/sre-observability/18-gpu-rdma-hardware-telemetry/)）。

---

## 第 4 章 · 同步训练的功率摆动与平抑边界：从几十兆瓦阶跃到 65 J/卡电容储能

批量同步并行（BSP）训练让数万张 GPU 在软件屏障指挥下毫秒级同起同停，彻底消灭了传统多租户机房的统计平滑（对比 [FAC-03](./03-rack-power-budget.md) 与 [CTL-17](https://zyaochen.github.io/sre-control/17-power-capping-control/)）。

### 4.1 0.2–3 Hz 批量同步摆动：从单柜 60–150 kW 瞬态到站级数十兆瓦冲击

训练前反向矩阵计算时 GPU 贴近 TDP 甚至在 `<50 ms` 内冲至 110%–150% 电设计功率（EDP），进入跨机 AllReduce 或写检查点时集体回落至约 40% 标称水平[[14]](https://download.se.com/files?p_Doc_Ref=SPD_WP213_EN&p_File_Name=WP213_V1.1_EN.pdf)[[17]](https://arxiv.org/abs/2508.14318)。三组生产实测印证了同一冲击量级：

- **Meta Llama 3（16,384 张 H100）**：万卡同步等待集合通信、检查点及整作业启停，在站级制造数十兆瓦瞬时波动挑战电网极限；午间高温触发 DVFS 还造成 1%–2% 吞吐日内摆动[[15]](https://arxiv.org/abs/2407.21783)。
- **Google TPU 训练集群**：批量同步作业的功率波动达数十兆瓦，爬升几乎瞬时，可能每几秒重复一次并持续数周乃至数月，除冲击变压器、母线、UPS 与柴发外，每次跳变还在裸片制造约 20 ℃ 热循环加速界面材料退化[[16]](https://cloud.google.com/blog/topics/systems/mitigating-power-and-thermal-fluctuations-in-ml-infrastructure)。
- **GB200 单柜冲顶与 0.2–3 Hz 主频带**：Uptime 披露 GB200 机柜在低温液冷攒出热余量后，最坏瞬态可从 60–70 kW 跃升至 150 kW 以上（相对 132 kW 最大功率规格瞬时过载达 20%）[[19]](https://journal.uptimeinstitute.com/electrical-considerations-with-large-ai-compute/)；Choukse 等对生产 DGX H100 训练做频谱分析发现能量集中在 0.2–3 Hz，正中电网区域间（`<1 Hz`）与近区机组机电振荡模态（`1–2.5 Hz`）敏感带[[17]](https://arxiv.org/abs/2508.14318)。

对比 200 台机柜在 0.5 Hz（周期 2.00 s，占空比 50%）下于 40.0% 与 100.0% 间切换的叠加曲线（横轴采样 0.00、0.25、0.50、0.75、1.00、1.25、1.50、1.75、2.00、2.25、2.50、2.75、3.00 s）：

![异步负载互相抵消而同步训练把单柜波动直接放大](assets/17-gpu-rack-power-density/fig-06.svg)

相位随机的 200 台异步机柜合成功率全程落在 67.0%–73.0% 窄带内；同相锁步的 200 台训练机柜则在 100.0% 与 40.0% 间垂直跳变。在 100 台 120 kW 机柜（12.0 MW）集群上，一次 40%→100% 同步恢复即产生 7.2 MW 亚秒级阶跃。

### 4.2 周期方波的有效值发热算术：为什么 70% 平均功率会打出 +18.4% 的额外铜损

SCADA 常按 15 分钟均值抄表，但母线与断路器热记忆单元的温升正比于电流平方积分，由均方根有效值（RMS）决定。设占空比 $`D`$ 下电流在 $`I_{\mathrm{high}}`$ 与 $`I_{\mathrm{low}}`$ 间切换：

$$I_{\mathrm{mean}} = D\, I_{\mathrm{high}} + (1 - D)\, I_{\mathrm{low}}, \qquad I_{\mathrm{rms}} = \sqrt{D\, I_{\mathrm{high}}^2 + (1 - D)\, I_{\mathrm{low}}^2}$$

代入 $`I_{\mathrm{low}} = 0.40`$、$`I_{\mathrm{high}} = 1.00`$、$`D = 0.5`$：平均负载率为 $`I_{\mathrm{mean}} = 70.0\%`$，有效值却达 $`I_{\mathrm{rms}} = \sqrt{0.58} \approx 76.2\%`$，单位时间焦耳发热比同均值平稳负载高出 $`0.58/0.49 - 1 = +18.4\%`$。按 15 分钟均值贴边选型的母线会在周期脉冲下累积填满电子脱扣器热记忆积分而跳闸[[13]](https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)。

### 4.3 四层功率平抑技术对比与 GB300 每卡 65 J 电容的频率边界

从软件到站级储能的四类平抑手段各有明确频段与代价边界：

![单靠机柜电容或功耗地板挡不住秒级功率摆动](assets/17-gpu-rack-power-density/fig-07.svg)

1. **编译器指令重排**：Google 在 TPU 编译器中识别同步标志，将重计算算子摊平至通信窗口前后，削减近 50% 功率摆幅、把芯片热波动从 20 ℃ 压至 10 ℃，性能损耗 `<1%`，但挡不住长检查点或整作业停机[[16]](https://cloud.google.com/blog/topics/systems/mitigating-power-and-thermal-fluctuations-in-ml-infrastructure)。
2. **伴生虚负载与 GPU 硬件功耗地板（MPF）**：软件方案 Firefly 每 1 ms 监测并在通信间隙唤醒备用 GEMM 填谷（性能损耗 `<5%`）。GB200 硬件固件支持斜率限制、停机延时与最高 90% TDP 的 MPF，但论文用 StratoSim 对其生产训练波形仿真，地板设为 90% TDP 时总能耗增加 10.5%，且 90% TDP 地板与 50 ms 窗口最低 110% TDP 的 EDP 之间仍留出 `≥20%` 动态死区——论文举例：若电网要求 100 MW 作业的动态范围不超过 10 MW（10%），仅靠当前 GPU 功率平滑做不到[[17]](https://arxiv.org/abs/2508.14318)。
3. **GB300 电源架内置 65 J/GPU 电容储能**：PSU 腾出一半体积塞入电解电容，72 卡整柜总储量 $`E_{\mathrm{rack}} = 65 \times 72 = 4,680\text{ J}`$[[18]](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/)。对单柜 48↔120 kW（峰峰值 72 kW，半幅充放 36 kW）方波，4,680 J 最多支撑 $`4,680 / 36,000 = 130\text{ ms}`$，可完全削平的最低频率为 $`f_{\min} = 1/(2\times 0.130) = 3.85\text{ Hz}`$。而在 3 Hz、1 Hz、0.2 Hz 迭代主频下，单次半周期分别需 6.0 kJ、18.0 kJ 与 90.0 kJ（整柜电容的 19.2 倍）。
4. **三段硬件协同与柜/站双层储能**：GB300 联合慢斜率启动、65 J/卡电容削稳态期间的快速短时波动（实测 Megatron 训练峰值电网需求降 30%）及停机 Power Burner 缓降[[18]](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/)；超算园区亦可采用柜内超级电容配站级高倍率锂电储能（BESS）覆盖秒至分钟级波动[[14]](https://download.se.com/files?p_Doc_Ref=SPD_WP213_EN&p_File_Name=WP213_V1.1_EN.pdf)。

---

## 第 5 章 · 典型故障与公开事故：从电网级次同步振荡到母线热脱扣与柴发阶跃停机

电力电子电源架与周期性算力负载的耦合已在北美电网引发多起持续振荡事件（电压暂降集体转备用见 [FAC-19](./19-power-capacity-supply-chain.md) 与 [FAC-20](./20-efficiency-sustainability.md)）。

### 5.1 【公开事故】Dominion Energy 服务区数据中心引发的 14.7 Hz 极限环振荡与 0.4 Hz 输电热告警（2025–2026 年披露）

Dominion Energy 团队在 2025 年测量论文[[20]](https://doi.org/10.1016/j.segan.2025.101735)、2026 年 NERC 技术会议[[21]](https://www.nerc.com/globalassets/our-work/workshops/msa-technical-conference-presentations.pdf)及 ESIG 大负荷扰动报告[[22]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)中披露了两宗典型事件。

第一宗发生在多座数据中心集中接入的 115 kV 片区。变电站 B、C、D2 值班员此前曾在某夏日白天发现照明异常闪烁；在重点复盘的典型夜间事件中，邻近一条输电线检修，凌晨 02:05 K 站 4 台共 267 MW 水电机组降出力停机，片区随即出现大幅持续振荡[[20]](https://doi.org/10.1016/j.segan.2025.101735)[[22]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)。4,800 Hz 采样数字故障录波器（DFR）捕获到中心频率约 14.7 Hz（在 14.8–14.6 Hz 漂移）的无阻尼电压与无功振荡。因电网看不到用户围墙内控制参数，振荡持续近 2 小时，直至 03:58 调度员将上游 ±125 MVAR 静止同步补偿器（STATCOM）从 `0` 改设为 -71 MVAR 吸收无功压低母线电压，振荡才平息[[20]](https://doi.org/10.1016/j.segan.2025.101735)。

![弱阻尼与每秒暂降把数据中心推入 14.7 Hz 振荡](assets/17-gpu-rack-power-density/fig-08.svg)

时频小波分析证实：片区电网日常存在与失稳无关、每秒 1 次（1 Hz，每分钟内有约 10 s 加剧，论文推测可能源于某数据中心工作占空比）的周期电压暂降作持续外源激励；水电停机削弱电网短路比后，某座数据中心带调频功能的 UPS 输入级 10–11 Hz 模态阻尼转负发散，撞上控制器硬限幅器后锁入 14.7 Hz 非线性极限环，后经业主确认为站内 UPS 输入级所致[[20]](https://doi.org/10.1016/j.segan.2025.101735)。第二宗事件中，某 AI 训练数据中心注入 0.4 Hz（周期 2.5 s）、幅值约 10 MW 的有功强迫振荡，在邻近一条输电线停运后能量集中涌入剩余重载支路，直接触发 90% 输电热过载告警[[21]](https://www.nerc.com/globalassets/our-work/workshops/msa-technical-conference-presentations.pdf)。

### 5.2 【公开事故】ERCOT 大型电子负荷固件缺陷引发 23 Hz、50 MW 次同步振荡与限电处置（2024 年 10 月）

ESIG 2026 年报告披露了德州 ERCOT 一座爬坡至 330 MW 的大型电力电子算力负荷次同步振荡事件（AEP 另在多座数据中心观测到最高 20 MW 的周期性功率循环）[[22]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)。2024 年 10 月 25 日该站因通信故障在 24 s 内甩掉约 300 MW 负荷，低速 PMU 看似显示 7.5 Hz、25 MW 振荡；10 月 28 日负荷重超 300 MW 时，输电方调用每周波 20 点（1,200 Hz）高速录波器抓波，确认真实模态为约 23 Hz（报告未说明 7.5 Hz 读数的成因，按采样率推断可能是低速 PMU 的混叠）、峰峰值达 50 MW 的次同步振荡，足以威胁近区汽轮发电机大轴扭振安全。

ERCOT 当即将该站用电上限压制在 300 MW 及以下，联合排查定位为部分电力电子设备运行旧版固件（固件批次治理见 [FAC-16](./16-firmware-bmc-fleet.md)）；升级相关设备固件后解除了限电，23 Hz 次同步振荡不再出现，谐波畸变显著改善但仍未达到 IEEE 519 谐波标准要求[[22]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)。针对此类风险，NERC 于 2026 年 5 月发布最高一级的第 3 级警示（基本行动，不是强制性可靠性标准，注册实体须确认并回报执行情况），要求对算力负荷（NERC 拟纳入注册的口径是 20 MW 及以上、60 kV 及以上接入且 IT 负载超过 1 MW）把 IT 与非 IT 负载分开建模，并部署动态故障录波装置[[23]](https://www.nerc.com/globalassets/programs/bpsa/alerts/level-3-computational-load-alert.pdf)。

### 5.3 【示意】按 15 分钟均值选型的 1,250 A 行级母线槽，在同步方波下触发热记忆脱扣

以下为按第 2.3 节与第 4.2 节机制构造的示意场景，数字为可复算算例。某改造机房一排 8 台 120 kW 液冷柜（415 V，$`\mathrm{PF}=0.95`$）初期按列头 15 分钟均值 768 kW（96 kW/柜，1,125 A）复用了存量 1,250 A 母线槽（容量 853.6 kW，均值负载率 90.0%）。整排同步预训练上线后，功率以 0.5 Hz 在 48 kW/柜与瞬态冲顶 144 kW/柜间切换：15 分钟均值仍显示 768 kW（1,125 A），但真实有效值已达单柜 107.3 kW、整排 858.7 kW（1,257 A，额定值的 100.6%，焦耳热高出 +25.0%）；随后进入连续纯计算段维持 120 kW/柜（960 kW，1,406 A，112.5%），已被预热的电子脱扣器热记忆迅速积分饱和跳闸。防线是按满载加瞬态余量选配 1,600–2,000 A 母线，并在有效值超 80%–90% 时联动 GPU 封顶（见 [CTL-17](https://zyaochen.github.io/sre-control/17-power-capping-control/)、[CTL-18](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)）。

### 5.4 【示意】市电中断转柴发带载期间，6 MW 训练集群检查点恢复引发 3.6 MW 毫秒级阶跃停机

以下为按柴发瞬态带载机制构造的示意场景，数字为算例。某 AI 机房配 4 台 2.5 MW 并机柴发（共 10.0 MW），带 2.1 MW 制冷辅机与 6.0 MW（50 柜）训练集群（常规切换见 [FAC-02](./02-ups-generator.md)）。市电中断转柴发后第 4 分钟，集群正处检查点落盘的 40% 低功耗态（2.4 MW），全站出力 4.5 MW（45.0%），涡轮增压处于半载；检查点写完瞬间调度器未感知柴发工况，毫秒级拉起全量前向计算冲至 6.0 MW。虽总功率 8.1 MW（81.0%）未超铭牌，但 +3.6 MW（总额定 36.0%）单步阶跃落入 Uptime 警示的柴发减寿乃至失效区间（总负载在 1 s 内从设计容量的 45%–50% 跃升至 80%–85% 并以数秒周期往复）[[19]](https://journal.uptimeinstitute.com/electrical-considerations-with-large-ai-compute/)，涡轮增压滞后致机组欠频解列级联全停。防线是将 BMS 柴发运行信号硬接入调度器与 Mission Control，强制把单步阶跃锁在柴发容量 10%–15% 内。

---

## 第 6 章 · Runbook：百千瓦级 GPU 机柜上架验收、日常巡检与功率冲击排障清单

现场出现电源架降级、母线温升、光模块过热或站级振荡告警时，按时间尺度四路分流处置：

![高密机柜供电与温升告警按时间尺度四路分流](assets/17-gpu-rack-power-density/fig-09.svg)

先通过 NVIDIA Mission Control（`cmsh`）与节点命令拉取柜级电、液、支路三相及单卡瞬时功耗基线[[7]](https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/powershelf)[[8]](https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/rackmanagement)：

```bash
cmsh -c "rack; electricaloverview"                         # 整柜实时功耗、预算与电隔离状态
cmsh -c "device; use b05-p1-pwr-01; powershelfoverview"    # 电源架 6 颗 PSU 电压、母排电压与均流
cmsh -c "powercircuit; overview RPP-B14-3"                 # 列头支路总功率与三相电流平衡度
cmsh -c "rack; liquidcoolingoverview a05"                  # 单柜供回液温、流量(LPM)与压差(kPa)
nvidia-smi --query-gpu=index,power.draw.instant,power.draw.average,enforced.power.limit --format=csv -lms 100
```

以下 12 条量化检查项覆盖上架验收（1–4）、日常巡检（5–8）与故障应急（9–12）：

- [ ] **楼板承重与机柜静动载验收**：整柜满配超 1,800 kg 时，核验机架静载 >2,270 kg、带载推行动载 >1,600 kg、混凝土楼板 >3,000 kg/柜；搬运经活动地板时铺钢板分摊轮压。
- [ ] **电源线耐温与交换机风向核查**：排风超过 60–65 ℃ 时，将 65 ℃ 上限的 C19/C20 电源线换为耐温 155 ℃ 的 C21/C22 线缆，确认架顶交换机选配 C2P 前置冷风进风道。
- [ ] **多 PSU 节点同源 UPS 排查**：对要求 6 颗 PSU 至少 4 颗带电（存活 PSU ≤4 临界）的 DGX H100 机柜，确认接入 ≥3 条 rPDU 构成 N+1；双 UPS 机房单套 UPS 检修前先排空同源双回路机柜作业。
- [ ] **液冷柜双 rPDU 容量与短路电流复核**：仅容 2 条竖装 rPDU 的百千瓦机柜禁用标准 60 A（双条 69.0 kW）或 63 A（双条 87.2 kW），改配 125 A（双条 143.8 kW）或电源架，扣减插接箱温升降额并核验入口短路电流 `<10 kA`。
- [ ] **电源架母排电压与均流巡检**：每日巡检 `powershelfoverview`，ORv3 51 V 母排跌破 46 V（54 V 跌破 52 V）立即告警；同架 PSU 电流偏差 `>15%` 或盲插差分压降抬升时重插更换。
- [ ] **N+N 电源架单侧降级 132 kW 封顶**：8×33 kW 电源架跌为单侧 4 架（上限 132 kW）时，对峰值 142 kW 的 GB300 或瞬态 `>150 kW` 的 GB200 下调功耗墙，使整柜峰值不超过单侧 132 kW。
- [ ] **行级母线真有效值（RMS）与三相平衡监控**：列头同时采真有效值与 1 s 峰值电流，不单看 15 min 均值；任一相 RMS 超额定 80%–90% 或相间偏差 `>10%` 时限制新增训练并下发封顶。
- [ ] **二次侧单柜流量底线核对**：120 kW 冷板柜满载（85% 液冷即 102 kW）按 15 ℃ 最大温差核查纯水流量 `≥98.4 L/min`（PG25 `≥102.3 L/min`；10 ℃ 温差纯水 `≥147.6 L/min`）；跌破底线 10% 时查 CDU 滤网压差与快插开度。
- [ ] **液冷排 15% 残余风量与光模块壳温巡检**：960 kW 排持续保障 144 kW 空气尾热所需 `≥17,079 CFM` 风量；400G/800G 光模块超 65 ℃ 或电源架进风超 35 ℃ 时排查空 U 盲板与背门风量。
- [ ] **转柴发（On-Generator）斜率闭锁**：BMS 柴发带载信号实时联动调度器，柴发供电期锁定作业启动与检查点恢复斜率，确保 1 s 内有功阶跃 `<15%` 在线柴发容量。
- [ ] **0.2–3 Hz 摆动平滑与能耗核查**：百兆瓦园区开启编译器通信均衡与硬件启动斜率、Power Burner；若启用 90% TDP 最低功耗地板，核算额外电耗（论文对其生产波形的仿真为 10.5%）及残留 `≥20%` 动态范围。
- [ ] **并网点 ≥20 点/周波录波与 0.2–23 Hz 振荡止血**：并网点按 NERC 第 3 级警示部署动态故障录波装置，并参照 ERCOT 排障实践配置 `≥20 点/周波`（`≥1,200 Hz`）高速采样防混叠；检出 0.2–23 Hz 持续振荡时梯度压降集群功率上限，核查 UPS 调压参数与整流固件一致性。

---

## 延伸阅读

- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：七层供电链与 N+1 / 2N 冗余基础。
- 📎 [FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)：通用机柜三相平衡、脱扣曲线与超额订阅前提。
- 📎 [FAC-07｜制冷｜液冷：冷板与浸没、CDU 与二次侧回路、漏液检测与流量故障](./07-liquid-cooling.md)：冷板液冷二次侧水质、快插水锤与失流秒级温升。
- 📎 [FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例](./18-gpu-fleet-hardware-failures.md)：高密紧耦合机群的硬件中断构成与备机算术。
- 📎 [FAC-19｜AI 设施｜电力容量与供应链：电网接入、交付周期、选址约束与容量规划提前量](./19-power-capacity-supply-chain.md)：百兆瓦园区并网排队、主变交期与电压暂降穿越。
- 📎 [CTL-17｜算力与流量护栏｜功率封顶控制环：机柜与机房超额订阅、封顶时延与优先级降频](https://zyaochen.github.io/sre-control/17-power-capping-control/)：从机柜到列头的多级功率封顶时延设计。
- 📎 [CTL-18｜算力与流量护栏｜GPU 功耗墙与热降频：功率上限、时钟调节与同步训练中的慢节点放大](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)：单卡功耗墙与热降频如何放大为同步训练慢节点。
- 📎 [CTL-19｜算力与流量护栏｜训练作业控制：慢节点检测、Checkpoint 间隔的 Young/Daly 公式与自动重启预算](https://zyaochen.github.io/sre-control/19-training-job-control/)：检查点间隔优化与自动重启控制环。
- 📎 [SYS-18｜AI 系统｜AI 节点系统解剖：HGX/NVL72 机内拓扑、内核驱动、锁页内存风暴与统一内存](https://zyaochen.github.io/sre-system/18-ai-node-architecture/)：HGX 与 NVL72 节点机内 NVLink 与 C2C 拓扑。
- 📎 [OBS-18｜AI 遥测与成本｜万卡硬件与通信遥测：DCGM SM 有效利用率、毫秒级功率/PFC 微突发高频采样与训练慢节点（Straggler）定位](https://zyaochen.github.io/sre-observability/18-gpu-rdma-hardware-telemetry/)：毫秒级功率微突发与光模块高频遥测。

## 参考文献

[1] Rhonda Ascierto, Andy Lawrence (Uptime Institute). Uptime Institute Global Data Center Survey 2020 (2020) [https://www.lrsitsolutions.com/Resources/f2693775-9704-4281-a0dd-3116d05d0b36/UptimeInstituteAnnualSurvey2020.pdf](https://www.lrsitsolutions.com/Resources/f2693775-9704-4281-a0dd-3116d05d0b36/UptimeInstituteAnnualSurvey2020.pdf)

[2] NVIDIA Corporation. NVIDIA DGX SuperPOD Data Center Design Reference Guide Featuring NVIDIA DGX H100 Systems, DG-11301-001 v4 (2023) [https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/_downloads/9928713c379aa7ae4ab09fc22506fa01/nvidia-dgx-superpod-data-center-design-dgx-h100.pdf](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/_downloads/9928713c379aa7ae4ab09fc22506fa01/nvidia-dgx-superpod-data-center-design-dgx-h100.pdf)

[3] NVIDIA Corporation. NVIDIA DGX SuperPOD: Data Center Design Featuring NVIDIA DGX H100 Systems — Electrical Specifications (2023) [https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/electrical.html](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/electrical.html)

[4] NVIDIA Corporation. NVIDIA DGX GB Rack Scale Systems User Guide — Hardware Overview (2025) [https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html)

[5] Amr Elmeleegy (NVIDIA). NVIDIA Contributes NVIDIA GB200 NVL72 Designs to Open Compute Project (2024) [https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)

[6] NVIDIA Corporation. NVIDIA GB300 NVL72 AI Factory Reference Architecture — System Hardware & Components (2025) [https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory/latest/components.html](https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory/latest/components.html)

[7] NVIDIA Corporation. NVIDIA Base Command Manager 11 — NVIDIA Mission Control: BCM Power Shelf Integration (2025) [https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/powershelf](https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/powershelf)

[8] NVIDIA Corporation. NVIDIA Base Command Manager 11 — NVIDIA Mission Control: Rack Management and Management Policies (2025) [https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/rackmanagement](https://docs.nvidia.com/base-command-manager/product-manuals/11/nvidia-mission-control/rackmanagement)

[9] Scott Guthrie (Microsoft). Infinite scale: The architecture behind the Azure AI superfactory (2025) [https://blogs.microsoft.com/blog/2025/11/12/infinite-scale-the-architecture-behind-the-azure-ai-superfactory/](https://blogs.microsoft.com/blog/2025/11/12/infinite-scale-the-architecture-behind-the-azure-ai-superfactory/)

[10] Open Compute Project. Open Rack Base Specification Version 3 (2022) [https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/](https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/)

[11] Open Compute Project. Open Rack V3 HPR V2 72kW Power Shelf Specification v1.0.0 (2026) [https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf](https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf)

[12] Wendy Torell, Maria A. Torres Arango (Schneider Electric). How 6 AI Attributes Change Data Center Design, White Paper 110 Version 3 (2025) [https://download.se.com/files?p_Doc_Ref=SPD_WP110_EN](https://download.se.com/files?p_Doc_Ref=SPD_WP110_EN)

[13] Stuart Sheehan, Allegia (Gia) Wiryawan (Schneider Electric). Retrofitting Existing Power Systems for AI Clusters, White Paper 126 Version 1 (2025) [https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper](https://download.se.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)

[14] Wendy Torell, Maria A. Torres Arango, Jim Simonelli (Schneider Electric). 5 Principles for 800 VDC in AI Data Centers: Rack-level Architectures as the Immediate Enabler, White Paper 213 Version 1 (2026) [https://download.se.com/files?p_Doc_Ref=SPD_WP213_EN&p_File_Name=WP213_V1.1_EN.pdf](https://download.se.com/files?p_Doc_Ref=SPD_WP213_EN&p_File_Name=WP213_V1.1_EN.pdf)

[15] Llama Team, AI @ Meta. The Llama 3 Herd of Models, arXiv:2407.21783 (2024) [https://arxiv.org/abs/2407.21783](https://arxiv.org/abs/2407.21783)

[16] Houle Gan, Parthasarathy Ranganathan (Google Cloud). Mitigating power and thermal fluctuations in ML infrastructure (2025) [https://cloud.google.com/blog/topics/systems/mitigating-power-and-thermal-fluctuations-in-ml-infrastructure](https://cloud.google.com/blog/topics/systems/mitigating-power-and-thermal-fluctuations-in-ml-infrastructure)

[17] Esha Choukse et al. (Microsoft, OpenAI, NVIDIA). Power Stabilization for AI Training Datacenters, arXiv:2508.14318 (2025) [https://arxiv.org/abs/2508.14318](https://arxiv.org/abs/2508.14318)

[18] Rouslan Dimitrov, Harry Petty, Neeraj Srivastava, Mathias Blake (NVIDIA). How New GB300 NVL72 Features Provide Steady Power for AI (2025) [https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/)

[19] Daniel Bizo (Uptime Institute Intelligence). Electrical considerations with large AI compute (2025) [https://journal.uptimeinstitute.com/electrical-considerations-with-large-ai-compute/](https://journal.uptimeinstitute.com/electrical-considerations-with-large-ai-compute/)

[20] Chetan Mishra, Luigi Vanfretti, Jaime Delaree Jr., T. J. Purcell, Kevin D. Jones (Dominion Energy, Rensselaer Polytechnic Institute). Understanding the inception of 14.7 Hz oscillations emerging from a data center, Sustainable Energy, Grids and Networks 43: 101735 (2025) [https://doi.org/10.1016/j.segan.2025.101735](https://doi.org/10.1016/j.segan.2025.101735)

[21] Chetan Mishra, Jaime De La Ree Jr. (Dominion Energy). Diagnosing Data Center Oscillations in Dominion Energy, NERC Monitoring and Situational Awareness Technical Conference Presentations (2026) [https://www.nerc.com/globalassets/our-work/workshops/msa-technical-conference-presentations.pdf](https://www.nerc.com/globalassets/our-work/workshops/msa-technical-conference-presentations.pdf)

[22] Energy Systems Integration Group (ESIG) Large Loads Task Force. Large Load Disturbance Events (2026) [https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)

[23] North American Electric Reliability Corporation (NERC). Essential Action to Industry (Level 3 Alert): Computational Load Modeling, Studies, Instrumentation, Commissioning, Operations, Protection, and Control (2026) [https://www.nerc.com/globalassets/programs/bpsa/alerts/level-3-computational-load-alert.pdf](https://www.nerc.com/globalassets/programs/bpsa/alerts/level-3-computational-load-alert.pdf)

---

上一篇：[FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md) · [目录](./README.md) · 下一篇：[FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例](./18-gpu-fleet-hardware-failures.md)
