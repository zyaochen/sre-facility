# FAC-09｜灾害与故障域｜火灾与灭火：锂电池热失控、气体与水喷淋、早期烟雾探测与整栋楼损毁

> **一句话**：数据中心的火多从电源室起，UPS、电池和配电柜是主要火源；气体灭火只在密闭房间里维持约 10 分钟的抑制浓度，对锂电池热失控既不能冷却也不能阻止复燃；消防员射水前要先断掉市电、柴发和电池三路电源，OVH 斯特拉斯堡从下令断电到具备射水条件用了 92 分钟，整栋 SBG2 在这段时间里烧毁。对 SRE 来说，一栋楼就是一个可能整体消失的故障域，冗余设计要按这个前提来做。
>
> 🎯 **这篇文档解决什么问题**：火灾现场有四个反直觉现象。一是火灾探测完全正常，楼照样烧光，OVH 的吸气式探测器在 15 分钟内报遍了六层楼，但楼里没有任何自动灭火系统；二是消防员到场后不能马上射水，数据中心为可用性准备的多路电源恰好是射水的障碍；三是灭火系统本身会让硬盘失效，ING 罗马尼亚的一次放气测试让主数据中心停了 10 小时；四是对锂电池用洁净气体灭火，压不住热失控，可燃气照样在密闭空间里积聚，UL 的试验里喷放 43 分钟后仍然爆燃。本篇按火源、探测、灭火、副作用四段拆开讲，再用三起公开事故逐项对照。
>
> 使用方式：第 1 章讲火源与锂电池热失控，第 2 章讲早期烟雾探测，第 3 章讲气体与水两类灭火方式的算术和失效边界，第 4 章讲噪声、断电和整楼损毁这三种副作用；第 5 章是 OVH、Kakao、ING 三起公开事故与一个示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **火源集中在电源室**：FM Global 数据中心防损规范把带电设备与线缆、UPS 电池和柴发燃油系统列为主要火源，并指出带电设备引起的火在断电之前无法彻底扑灭[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。OVH 斯特拉斯堡的火几乎同时从一间电池室和一台 UPS 起[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)，SK C&C 板桥数据中心的火从地下三层电池室起[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)，Google Cloud europe-west9 的火也烧在电池室[[4]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。
- **气体灭火有固定的有效期**：NFPA 2001 要求洁净气体在受保护高度上维持设计浓度的 85% 至少 10 分钟[[5]](https://www.nfpa.org/news-blogs-and-articles/blogs/2021/03/12/room-integrity-for-gaseous-fire-suppression-systems)，FM 据此指出气体不提供冷却、只能释放一次，锂电池可能在数小时后复燃，因此不建议用卤代烃或惰性气体保护装有锂电池 BBU 的机房[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。UL FSRI 的全尺寸试验里，8.0% 浓度的 Novec 1230 喷放 43 分钟后，积聚的电池气体在集装箱内爆燃[[6]](https://fsri.org/sites/default/files/2021-07/UL9540AInstallationDemo_Report_Final_4-12-21.pdf)。
- **射水前要先断三路电源**：OVH 现场在 00:58 下达全站断电指令，市电 01:50 才从上游变电站切断，铅酸电池还继续供电，BEA-RI 估计到 02:30 现场才电气安全、能大规模射水，间隔 92 分钟[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。韩国政府通报板桥火灾时写明，为防止喷水漏电而切断了全部电力[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。
- **灭火系统会伤硬盘**：Siemens 测试发现噪声超过约 110 dB 时硬盘性能明显下降[[7]](https://www.sensecosystems.com/wp-content/uploads/2016/04/Noise-in-Datacentre-Risk-White-Paper-Rev-Sept-2015-1.pdf)，Johnson Controls 的 12 块硬盘测试把 110 dBZ 定为建议上限，而传统孔板喷嘴的声功率可超过 145 dB[[8]](https://www.johnsoncontrols.com/-/media/project/jci-global/johnson-controls/us-region/united-states-johnson-controls/fire-suppression/gaseous-systems-and-control-panels/documents/bts_whitepaper_impactofsoundoncomputerharddiskdrivesandriskmitigationmeasures.pdf)。按本篇算例，这类喷嘴在半球自由场里要 22.4 m 外直达声才降到 110 dB。
- **整栋楼会一起消失**：OVH SBG2 在运行的 14,046 台服务器全部损毁[[9]](https://corporate.ovhcloud.com/en/newsroom/news/informations-site-strasbourg/)；板桥火灾影响 Kakao 约 34% 的服务器，运维与管理工具只在这一个数据中心内做了冗余，拖慢了恢复[[10]](https://www.kakaocorp.com/page/detail/9900)，全部服务恢复用了约 127.7 小时（本篇按通报的约略时刻复算）。

本篇是全书物理故障域维度的第一篇。前八篇把电力连续性和热余量当作可以靠 N+1、2N 冗余保证的量，火灾打破的正是这个前提：同一栋楼里的 A 路、B 路、电池和冷机会被同一场火、同一次消防断电一起带走。供电冗余的拓扑见 [FAC-01](./01-power-chain.md) 与 [FAC-02](./02-ups-generator.md)，断电后失冷的时间常数见 [FAC-08](./08-thermal-ride-through.md)，楼与园区之间的距离与共享设施留给 [FAC-11](./11-physical-fault-domains.md)。

![火从电源室起步，每失守一道防线故障域就升一级](assets/09-fire-suppression/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 火源与锂电池 | 火最可能从哪里起，锂电池为什么更难灭 | 带电起火、热失控自产热与可燃气、UL 9540A 四级测试 | FM DS 5-32、UL 9540A |
| 第 2 章 · 早期探测 | 怎样在明火之前发现，告警后做什么 | 吸气式感烟四级阈值、气流稀释、采样传输时间 | VESDA 类 ASD、BMS |
| 第 3 章 · 气体与水 | 气体、预作用喷淋各要多少，什么情况下失效 | 全淹没公式、10 分钟保持、联锁延迟、冷却 | NFPA 2001、FM DS 5-32 |
| 第 4 章 · 副作用 | 灭火会不会伤设备，为什么要整楼断电 | 喷嘴噪声、消防断电、整楼故障域 | 声学估算、EPO 设计 |
| 第 5 章 · 公开事故 | 真实火灾里时间花在哪里 | 电源室起火、断电延误、运维工具同楼 | 官方调查报告 |
| 第 6 章 · Runbook | 日常查什么，烟雾告警后先做什么 | 12 项检查与处置阈值 | 探测器日志、BMS、演练记录 |

## 第 1 章 · 火源与锂电池：火从带电的地方起，锂电池让它更难灭

FM 把电气故障列为数据中心最可能的起火源，本篇引用的三份公开调查报告里，起火点都在电源室。FM Global 的数据中心防损规范 DS 5-32 把火灾相关危险源列为带电设备与线缆、供电区域（柴发燃油系统和 UPS 电池）以及备用线缆等可燃物，并写明带电设备和线缆引起的火发展慢、产烟多，在断电之前无法彻底扑灭[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。这句话决定了后面所有章节的走向：只要电还在，火就可能复燃。

### 1.1 电源室是起火点，也是整栋楼的公共设施

三起公开火灾的起火位置都在供电链上。法国工业风险调查局（BEA-RI）对 OVH 斯特拉斯堡火灾的调查报告确认，火在 SBG2 底层的两间「能源室」里几乎同时出现，一处在电池上，一处在一台 UPS 上，两者分处不同房间但电气相连；这些能源室装有火灾探测，没有任何自动灭火系统[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。韩国科学技术信息通信部的调查通报写明，板桥数据中心的火发生在地下三层电池室，锂电池与部分 UPS 没有完全隔开，通报推定火的热量影响到 UPS，UPS 停机导致部分供电中断，电池上方敷设的电力线也被烧坏[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。Google Cloud 2023 年 4 月的 europe-west9 事件则是冷却水管漏水后，一间电池室进水并起火，用了近 16 小时才扑灭[[4]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。

这三起事故的共同点是，起火的设备本身就是为可用性准备的冗余：UPS 和电池存在的理由就是在市电中断时继续供电。它们通常集中在一栋楼的底层或一个专用房间，为整栋楼的所有机房服务，所以电源室起火影响的范围从一开始就是整栋楼。BEA-RI 由此建议，把防火分隔要求从电池室扩大到为电池充电并与之直接相连的电气设备所在房间，因为只加固电池室只能挡住 OVH 两个起火点中的一个[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。

### 1.2 锂电池热失控：自己产热、自己产可燃气

铅酸电池起火已经足够麻烦，锂离子电池又多了两个性质。其一，热失控一旦开始，电芯内部持续放热，相邻电芯被加热后接力失控；FM 指出机柜里装有多个 BBU 时，存在相邻 BBU 过热导致连续热失控的可能，火更大、损失更重，并且有复燃风险[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。压住外部火焰并不等于停止反应。其二，热失控会喷出大量可燃气体。Sandia 国家实验室为地下设施做的锂电池安全白皮书汇总了多项测量：排出气体含氢气、一氧化碳和烃类，各研究测得的混合气可燃下限（LFL）从 5.4% 到 15% 不等，保守取 6%；按 NFPA 1 第 52 章要求通风把可燃气浓度压在 25% LFL 以下，即 1.5%；产气总量保守取 2 L/Wh（文中说明这是 2 倍工程余量）；氟化氢（HF）产量在磷酸铁锂电池中为每 Wh 25 到 198 mg[[11]](https://www.osti.gov/servlets/purl/2432253)。

把这几个数放进机房里算一下。FM 给出的 BBU 容量算法是单电芯 Ah × V / 1000 得到 kWh，再乘以每模组电芯数和每柜模组数[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。示意参数取 3.6 V、2.5 Ah 的电芯，每模组 300 颗，每柜 6 个模组：

$$E_{\text{rack}} = \frac{2.5 \times 3.6}{1000} \times 300 \times 6 = 16.2\ \text{kWh}$$

16.2 kWh 低于 FM 的 20 kWh/柜门槛，在同一区域 BBU 层不超过两层、通道不窄于 1.2 m、层高不超过 9 m 的条件下，可以按数据中心规范而不是储能系统规范处理[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。按 2 L/Wh 上界，这一柜电池全部热失控最多放出 32.4 m³ 气体。在 1,000 m³ 的密闭机房里，完全混合、不排风、不燃烧时的体积分数为：

$$C = \frac{V_g}{V_{\text{room}} + V_g} = \frac{32.4}{1000 + 32.4} = 3.14\%$$

这已经是 25% LFL 控制线 1.5% 的两倍多；两柜同时失控时产气 64.8 m³，体积分数 6.09%，越过 6% 的可燃下限；三柜是 97.2 m³、8.86%。反过来，一柜的产气要压在 1.5% 以下，房间需要 2,127.6 m³ 以上的容积，或者持续的机械排风。这个算例用的是产气上界，Sandia 汇总的实测值多在 0.2 到 1.07 L/Wh 之间[[11]](https://www.osti.gov/servlets/purl/2432253)，但它指出了一个结构性冲突：气体灭火要求房间密闭、关停排风来保持浓度，而锂电池产气要求通风把可燃气稀释掉。第 3.4 节的 UL 试验就是这个冲突的实测结果。

![密闭 1,000 m³ 机房里两柜 BBU 全部热失控就越过可燃下限](assets/09-fire-suppression/fig-02.svg)

### 1.3 UL 9540A：四级测试决定间距和消防配置

UL 9540A 是评估电池储能系统热失控火灾蔓延的测试方法，它的修订与 NFPA 855 的安装要求保持一致，而 UL 9540 是储能系统的基础产品安全标准[[12]](https://www.ul.com/thecodeauthority/knowledge/understanding-UL-9540A-NFPA-855)。第 4 版的四级测试各自产出不同的数据[[6]](https://fsri.org/sites/default/files/2021-07/UL9540AInstallationDemo_Report_Final_4-12-21.pdf)：

- **电芯级**：引发热失控的方法、开始排气和热失控时的表面温度、气体成分、体积与爆炸参数；
- **模组级**：需要几颗电芯失控才会在模组内蔓延，热、烟和可燃气的释放速率与总量，外部火焰和爆燃碎片；
- **单元级**：整台电池柜内的蔓延范围、复燃，相邻墙面与目标柜的温度和热通量；
- **安装级**：在真实安装条件下评估消防方式、火势控制、爆燃防护与人员疏散通道。

第 5 版是逐级递进的：上一级满足判据就不必做下一级，厂商因此把产品设计成能通过单元级判据，不必再做安装级试验。UL 的技术说明介绍，第 6 版保留电芯级和模组级测试，此后不再因判据满足而停止，直接做安装级的大尺度火灾试验，并假设已发生爆燃来评估外壳、间距以及室内安装时建筑消防系统的有效性；单元级测试只保留给住宅储能产品；第 6 版的生效日期定为 2027 年 1 月 1 日，NFPA 855 的 2026 版也新增了附录 G.11 来描述大尺度火灾试验的预期[[12]](https://www.ul.com/thecodeauthority/knowledge/understanding-UL-9540A-NFPA-855)。

![UL 9540A 按电芯、模组、单元、安装四级测热失控蔓延](assets/09-fire-suppression/fig-03.svg)

对数据中心来说，这套测试的意义在于给出两组设计输入：模组级的产气速率决定电池室排风量，单元级和安装级的热通量决定柜间距、防火墙和喷淋强度。采购锂电 UPS 或 BBU 时，要的不是一张合格证书，而是这几级的测试报告本身，以及报告里的试验条件（是否带喷淋、喷水强度、柜间距）是否和自家机房一致。

## 第 2 章 · 早期探测：在明火之前发现，但探测不等于灭火

吸气式感烟探测（ASD，最常见的产品是 VESDA）能在明火之前发现过热线缆的热解烟，这是它在机房里普及的原因；OVH 的案例同时说明，探测做得再好，没有灭火手段也只能保证人员撤离。

### 2.1 四级阈值与气流稀释

吸气式探测器用风机把空气从采样管抽进探测腔，以光学散射或成像方式测量烟浓度（例如 VESDA-E VEP 采用 CMOS 成像器与多光电二极管），单位是每米减光率 % obs/m。Xtralis 的 VESDA-E VEP 规格书列出四级告警（Alert、Action、Fire 1、Fire 2），Alert 与 Action 可在 0.005% 到 2.0% obs/m、Fire 1 可在 0.010% 到 2.0% obs/m 之间设定，Fire 2 可设到 20% obs/m[[13]](https://xtralis.com/file/12015)。

机房里的难点是气流。精密空调每小时把机房空气换几十次，烟还没升到顶棚就被稀释并吸进回风口。Xtralis 2008 年在一间约 26 次/小时换气的测试机房里，把四级阈值设为 0.03%、0.065%、0.1% 和 2.0% obs/m，并在旁边装了灵敏度设到最高档 1.4% obs/m 的光电点式探测器作对照[[14]](https://xtralis.com/file/559)。小功率火源产生的烟浓度峰值大多只有 0.1% 到 0.2% obs/m，火源放在最不利位置（L1）时，吸气式探测器在顶棚和回风口的平均预警时间约 93 秒和 117 秒，柜内采样对机柜内过热电阻和线缆的预警在 26 到 53 秒之间；点式探测器在多数位置和多数柜内试验里没有报警[[14]](https://xtralis.com/file/559)。按设定值计算，点式探测器的阈值是吸气式预警阈值的 46.7 倍。这是厂商自己的演示测试，数字只用于说明数量级。

![点式探测器阈值是吸气式预警阈值的 46.7 倍](assets/09-fire-suppression/fig-04.svg)

### 2.2 FM 对机房探测的几条硬指标

FM DS 5-32 对极早期火灾探测（VEWFD）给出了可以直接核对的指标[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)：

- 吸气式采样从最远端采样孔到探测器的传输时间不超过 60 秒；
- 单层探测时每个采样孔覆盖不超过 18.6 m²，两层探测时每层不超过 37.2 m²；电缆桥架阻挡烟气上升时，在桥架下方和顶棚各布一层；
- 在空调回风口布采样孔，每个孔覆盖不超过 0.4 m² 的回风面积；
- 预警触发后把机房内冷却风速限制在 1.5 m/s 以内，否则烟被吹散，后续探测和灭火都受影响；
- 机房内不装自动启动的排烟系统，本地规范要求时，与喷淋动作信号联锁，而不是与探测信号联锁；
- 告警送到有人值守的位置。

第 4 条和 [FAC-08](./08-thermal-ride-through.md) 讲的热时间常数直接冲突：降风速和关空调能保住烟浓度和灭火剂浓度，却会让满载的 IT 设备在几分钟内升温。FM 自己也提醒，探测到烟就停空调时，要按机房升温速率保证足够的冷却时间，避免温度升到损坏设备或超出保修的水平[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。这个取舍要在设计阶段写进消防联动逻辑，而不是留给值班人员现场判断。

### 2.3 OVH：探测全部正常，楼还是烧光

OVH 斯特拉斯堡的探测系统同时有吸气式和光电点式探测器。BEA-RI 的报告用了相当篇幅肯定它们：探测器准确报警，让夜班的两名技术员和一名保安及时撤离[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。火警记录还显示，起火后 15 分钟内，SBG2 从底层到顶层所有楼层的吸气式探测器都报了警，说明楼体对室外空气、也就对烟气高度通透[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。

这次火灾里探测做到了它能做的一切，缺的是之后的环节：没有自动灭火、市电与电池断不掉、消防水量不足。BEA-RI 的结论是，最安全、最有韧性的设施要同时具备耐火的建筑构造、自动灭火系统和预先制定的安全化与救援策略，几条要作为一个整体来考虑[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。另一个容易被忽略的点是电池本身的监测：OVH 的铅酸电池没有巡检或监控系统，BEA-RI 建议电池数量多时用 BMS 数据做状态监测[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)；韩国政府对板桥火灾的整改要求里，也要求研究在现有电池监控之外增加多种火灾探测手段[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。

## 第 3 章 · 气体与水：两类灭火方式的算术和失效边界

气体灭火保护的是设备，水保护的是建筑；对锂电池而言，只有水能带走热量。这是 FM、BEA-RI 和 UL 试验三方面材料指向的同一个结论。

### 3.1 全淹没气体：药剂量怎么算

洁净气体分两类。卤代烃（HFC-227ea，商品名 FM-200；FK-5-1-12，商品名 Novec 1230）以液化气体储存；惰性气体（IG-541，商品名 Inergen，成分为 52% 氮、40% 氩、8% 二氧化碳）以高压气态储存，与空气混合后只靠物理机制灭火，设计浓度 35% 到 50% 对应把氧浓度降到 14% 到 10%[[15]](https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf)。NFPA 2001 的全淹没用量公式如下，其中 $`V`$ 为防护容积，$`C`$ 为设计浓度（体积 %），$`s`$ 为最低设计温度下的比容，$`s = k_1 + k_2 t`$[[16]](https://dgaconsulting.net/tools/clean-agent-quantity-calculator/)：

$$W_{\text{卤代烃}} = \frac{V}{s}\cdot\frac{C}{100-C}, \qquad X_{\text{惰性气体}} = \frac{s_{\text{ref}}}{s}\ln\frac{100}{100-C}$$

比容常数取 UNEP 哈龙替代品技术报告的表列值：FK-5-1-12 的 $`k_1 = 0.0664`$、$`k_2 = 0.000274`$，HFC-227ea 为 0.1269 与 0.00052[[15]](https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf)。用这两组常数按 ISO Class A 浓度复算，得到 0.779 与 0.625 kg/m³，与 UNEP 表列值一致。带电机房要用更高的浓度：FM 对 480 V 以下带电设备给出 FK-5-1-12 4.7%、HFC-227ea 7.0% 或 7.8%（按认证型号）、IG-541 38.5%[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。按这组浓度和 20 ℃ 计算，一个 1,000 m³ 的机房模块需要 686.1 kg FK-5-1-12、548.2 kg HFC-227ea，或 486.1 m³（20 ℃ 常压）的 IG-541。

惰性气体的代价在储存和人员安全上。IG-541 浓度 38.5% 时残余氧为 $`20.95 \times (1-0.385) = 12.88\%`$；UNEP 把 43% 作为对应约 12% 残余氧的无限制暴露上限，52% 为对应约 10% 残余氧的受限上限[[15]](https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf)。按 UNEP 表列的 Class A 用量折算储瓶容积，1,000 m³ 防护容积需要的储瓶容积约为：哈龙 1301 306 L，FK-5-1-12 465 L，HFC-227ea 545 L，IG-541 3,040 L[[15]](https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf)。惰性气体需要单独的钢瓶间和泄压口，这是改造旧机房时最常卡住的地方。环境方面，HFC-227ea 的 100 年全球变暖潜能值为 3,500（UNEP 2007 年引用的 IPCC 第三次评估报告数值），FK-5-1-12 为 1，惰性气体为 0[[15]](https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf)。喷放时间也不同：卤代烃标称不超过 10 秒，惰性气体为 60 秒量级[[15]](https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf)。

![三种气体只维持 10 分钟，只有水能冷却锂电池](assets/09-fire-suppression/fig-05.svg)

### 3.2 10 分钟：气体灭火的有效期

气体灭火的上限写在 NFPA 2001 的保持要求里：灭火剂在受保护物最高处维持不低于调整后最小设计浓度 85% 的浓度至少 10 分钟，或足够训练有素人员赶到处置的时间。这些药剂几乎不降温，浓度一旦因泄漏下降，氧浓度回升，热量和可燃物都还在，火可能重新烧起来[[5]](https://www.nfpa.org/news-blogs-and-articles/blogs/2021/03/12/room-integrity-for-gaseous-fire-suppression-systems)。所以气体防护区要做房间密封性测试，确认房间能把浓度保持住[[5]](https://www.nfpa.org/news-blogs-and-articles/blogs/2021/03/12/room-integrity-for-gaseous-fire-suppression-systems)。

FM 把这层意思讲得更直接：气体系统的目标是把损失和业务中断压到比只有喷淋时低得多，但保持时间一般只有 10 分钟，这反映了把房间做得足够气密的工程极限；浓度降下去之后，如果起火设备没有断电，火会重新引燃可燃物；如果房间只有气体灭火而带电设备没有断电，结果是火一直烧到可燃物耗尽[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。因此 FM 建议在气体喷放告警时自动或延时断开 IT 设备电源，并把断电的分区、断路器对应关系标注清楚[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。

### 3.3 预作用喷淋：联锁越多，水来得越晚

即使装了气体灭火，NFPA 75 在建筑整体设有喷淋时仍要求机房有喷淋保护；为了减少喷头意外损坏带来的漏水，可以用单联锁或双联锁的预作用系统，并加大管道坡度、增加辅助排水[[17]](https://www.nfpa.org/news-blogs-and-articles/blogs/2020/09/11/can-sprinkler-protection-be-omitted-if-another-extinguishing-agent-is-used)。预作用系统平时管内无水，单联锁需要探测信号先把水放进管网，双联锁要探测信号和喷头动作两个条件同时满足才进水。

FM 按可靠性和维护难度给出的优先顺序是湿式、无联锁预作用、单联锁预作用、双联锁预作用，并特别指出双联锁要等烟雾探测和喷头动作都发生，这段延迟会影响控火和可用水量，预作用阀组的复杂性也降低了系统可用性[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。这在含锂电 BBU 的机房里直接体现为设计参数：FM 给出两种方案二选一：快速响应喷头、喷水强度不低于 8 mm/min（0.2 gpm/ft²），湿式或单联锁按 230 m² 作用面积计算，双联锁按 320 m²；或经 FM 认证的自动细水雾系统；供水持续 60 分钟[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。按 8 mm/min 计算，湿式或单联锁的流量为 1,840 L/min，60 分钟需水 110.4 m³；双联锁的流量为 2,560 L/min，需水 153.6 m³，作用面积多出 39.1%。双联锁多出来的作用面积和水量，可以理解为给出水延迟期间扩大的火场准备的余量。

OVH 在火灾后的「超高韧性」计划里选择了一个折中：优先用气体灭火，以便事故后尽快恢复业务；做不了气体的地方用喷淋，但采用平时管内无水的预作用系统，防止渗漏和误喷[[18]](https://blog.ovhcloud.com/en/posts/hyper-resilience-ovhcloud-business-continuity-and-physical-security-2-5/)。

### 3.4 锂电池：几种灭火介质里只有水能冷却

FM 不建议用卤代烃或惰性气体保护装有分布式锂电 BBU 的数据处理机房，理由有三条[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)：

- **效能**：截至 2019 年没有证据表明气体能扑灭或控制锂电储能系统的火；气体只在保持时间内抑制化学反应，一般 10 分钟，不足以扑灭锂电池火，也挡不住热失控向相邻模组和机柜蔓延；
- **冷却**：FM 的研究表明，冷却周围环境是保护建筑和相邻区域的关键，目前没有办法用喷淋扑灭锂电模组本身的火，而气体完全不提供冷却；
- **一次性**：锂电池火可能在被认为已扑灭数小时后复燃，气体只能喷一次，复燃时房间已经没有保护。

UL 消防研究院（FSRI）2021 年发表的安装级试验把这三条变成了可以对照的数据[[6]](https://fsri.org/sites/default/files/2021-07/UL9540AInstallationDemo_Report_Final_4-12-21.pdf)。试验在带泄爆口的集装箱里放一台 28.9 kWh 的起始单元（9 个模组，每个模组 9 个由 30 颗 18650 电芯组成的模拟电芯）和两台目标单元，做了三组对照：

- **Test 1，无灭火**：首颗电芯热失控 30 秒后气体被引燃，发生局部爆燃；3 小时内起始单元和左侧目标单元的所有模组全部热失控；
- **Test 2，Novec 1230，设计浓度 8.0%**：热失控 1 分钟后两只烟感动作并喷放，集装箱内气体逐渐分层，喷放后 28 分钟内上层气体被引燃，在首次热失控 44 分钟、喷放 43 分钟后发生爆燃，此后发展与 Test 1 类似；
- **Test 3，干式喷水，强度 0.5 gpm/ft²**：喷头动作后延迟 30 秒出水，水保护了相邻墙面和目标单元；42 分钟时仍发生爆燃，起始单元在喷水期间继续蔓延，左侧目标单元只有 1 个模组在停水之后热失控，前方目标单元全程满足温度判据。

0.5 gpm/ft² 折合 20.4 mm/min，约为 FM 对 BBU 机房 8 mm/min 下限的 2.5 倍。试验说明了两件事：喷放后电池排气没有像 Test 1 那样很快被引燃（报告推测可能是 Novec 1230 抑制了明火燃烧），可燃气却在密闭空间里继续积聚，44 分钟时仍然爆燃，之后的发展与无灭火时相似；水也没有阻止起始单元烧完，它的作用是不让火蔓延到旁边。数据中心用锂电池时，可以接受的结果是「这一柜烧完，隔壁不烧」，设计就要围绕这个目标来做：柜间距、垂直隔板、喷淋强度和排风。FM 的做法是在使用分布式锂电的机柜列中每三个机柜加一块不薄于 0.9 mm 的整面钢板作垂直隔断[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。

![Novec 1230 没能阻止爆燃，喷水保住了相邻单元](assets/09-fire-suppression/fig-06.svg)

BEA-RI 在 OVH 报告里引用了自己对另一起锂电池集装箱火灾的调查结论：粉末或惰性气体系统对电池外部的火有意义，损伤较小，但火由锂电池热失控引起时，大量喷水能同时灭火和冷却电池[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。Kakao 火灾后公布的电池室三重灭火措施也按这个顺序排：先在密闭的电气柜内各装独立灭火装置，再启动房间气体灭火并能从其他楼层调用备用气体，气体失败时封闭起火区域并注入冷却水[[10]](https://www.kakaocorp.com/page/detail/9900)。

## 第 4 章 · 噪声、断电与整楼：灭火动作本身的副作用

灭火系统按设计动作时，也会带来三种副作用：气体喷放的噪声让硬盘失效，消防断电让整栋楼停机，火势失控时整栋楼作为一个故障域退出服务。

### 4.1 气体喷放的噪声与硬盘

机械硬盘的磁头偏离磁道中心不到百万分之一英寸就会出问题，声波让盘体振动，磁头偏离磁道，读写先变慢，再报错，严重时磁头划伤盘面[[19]](https://availabilitydigest.com/public_articles/1109/ing-fire-suppression-outage.pdf)。Siemens 的研究排除了压力变化和温度下降，确认气体灭火导致的存储故障来自噪声：噪声超过约 95 dB 就要考虑轻微扰动，超过 110 dB 可能导致性能明显下降；500 Hz 到 8 kHz 及以上都敏感，其中 1.6 kHz 到 8 kHz 最关键；标准喷嘴直射气流产生的远超 140 dB 的噪声可能直接损坏硬盘，但这个量级从未被系统测试过[[7]](https://www.sensecosystems.com/wp-content/uploads/2016/04/Noise-in-Datacentre-Risk-White-Paper-Rev-Sept-2015-1.pdf)。Siemens 在实际放气测试中没有观察到数据丢失或永久损坏，它的静音喷嘴在 500 Hz 到 8 kHz 范围内平均降噪 14 dB[[7]](https://www.sensecosystems.com/wp-content/uploads/2016/04/Noise-in-Datacentre-Risk-White-Paper-Rev-Sept-2015-1.pdf)。

Johnson Controls 与密歇根理工大学测试了 12 块企业级硬盘，记录每块盘在 500 Hz 到 10 kHz 各三分之一倍频程里读写性能下降 50% 时的声压：平均曲线约为 110 dB，个别硬盘在 85 dB 就开始变慢；传统孔板喷嘴的声功率可超过 145 dB，稳压喷放技术约 138 dB；他们建议数据中心在硬盘位置把 500 Hz 到 10 kHz 各频段的声压控制在 110 dBZ 以下[[8]](https://www.johnsoncontrols.com/-/media/project/jci-global/johnson-controls/us-region/united-states-johnson-controls/fire-suppression/gaseous-systems-and-control-panels/documents/bts_whitepaper_impactofsoundoncomputerharddiskdrivesandriskmitigationmeasures.pdf)。

喷嘴给的是声功率级 $`L_W`$，硬盘处受到的是声压级 $`L_p`$。只算顶棚喷嘴向下半球辐射的直达声：

$$L_p = L_W - 10\log_{10}(2\pi r^2)$$

在 2 m 处减去 14.0 dB。145 dB 的喷嘴在 1、2、3、5、10 m 处的直达声依次为 137.0、131.0、127.5、123.0、117.0 dB，要到 22.4 m 外才降到 110 dB；138 dB 的喷嘴依次为 130.0、124.0、120.5、116.0、110.0 dB，要 10.0 m。反过来，若要在 2 m 处不超过 110 dB，喷嘴声功率不能超过 124.0 dB；按 FM 在没有硬盘数据时的缺省值 100 dB，则不能超过 114.0 dB。这个公式忽略了房间混响（会让声压更高），同时把喷嘴的声功率级直接拿来和单个三分之一倍频程的 110 dBZ 阈值比较（Johnson Controls 未说明 145 dB、138 dB 是总声级还是频带峰值，若为总声级则会高估单频带声压），所以这些数字只是数量级估算，不是下界；实际设计要按厂商声学计算方法或 FM 认证资料计算。

![145 dB 喷嘴要 22.4 m 外直达声才降到 110 dB](assets/09-fire-suppression/fig-07.svg)

FM 的对策清单可以直接用于验收[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)：惰性气体用稳压阀控制出口压力；选用列入认证的降噪喷嘴，按认证资料中的喷嘴声压级和硬盘受损阈值确定最小径向距离，没有硬盘数据时取 100 dB；惰性气体喷放时间尽量放到 60 到 120 秒；没有降噪喷嘴时，增加喷嘴数量降低单嘴流量，惰性气体喷放时间放到 90 到 120 秒，小孔径喷嘴离机柜至少 2 m、大孔径至少 3 m；不用气动警笛；为容易受噪声影响的硬盘准备业务连续性方案。Availability Digest 的建议里也有一条是改用不那么敏感的硬盘或固态盘[[19]](https://availabilitydigest.com/public_articles/1109/ing-fire-suppression-outage.pdf)，SSD 没有磁头和盘片，这个机制随存储介质更替而减弱。

### 4.2 射水前要先断电，而电源偏偏断不掉

带电的火不能用水直接扑救，这是消防员的基本安全规则。数据中心的冗余电源让断电变得困难。BEA-RI 总结说，对一个有多路电源的数据中心，电气安全意味着同时切断总进线、停住柴发、让电池放完电[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。OVH 的夜里，这三步分别遇到了不同的障碍[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)：

- **总进线**：现场没有在火灾时容易操作的总断开装置，用户自有的二级变电站离火场太近无法操作，供电公司只能从上游变电站远程切断两路 20 kV 进线，01:50 才生效；
- **柴发**：柴发只按保供电逻辑控制，会在市电中断后自动启动，OVH 人员要先手动停住它们，SBG2 的在 01:13，其余三栋在 01:28；
- **电池**：铅酸电池是最后一个电源，没有人能准确估计它们还能撑多久，供电公司估计约 20 分钟，02:14 时 SBG2 里仍然有电。

美国电气规范对信息技术机房的要求正好针对这个问题。Schneider Electric 的 EPO 白皮书引述 NEC 第 645 条：信息技术机房要有能断开室内全部电子设备电源的装置，包括 UPS 的交直流输入输出，并且断开电池；同一装置还要断开专用空调并关闭防火防烟阀；UL 1778 要求计算机房用 UPS 电池在 EPO 动作后 5 分钟内断开[[20]](https://apcbj.com/pdf/ASTE-5T3TTT_R4_EN.pdf)。同一份白皮书也指出，EPO 专门用来越过数据中心物理设施里的全部冗余和容错，EPO 动作是计划外停机的最大原因之一，所以设计上要防止任何误操作[[20]](https://apcbj.com/pdf/ASTE-5T3TTT_R4_EN.pdf)。这两件事要同时成立：平时 EPO 不能被轻易按下，火灾时它能在几分钟内把一个分区彻底断干净。韩国政府对板桥火灾的整改要求也落在这里，要求能对火灾发生区域单独断电，而不是整栋楼一起断[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。

### 4.3 整栋楼是一个故障域

当火在楼内蔓延开，楼里所有设备一起退出服务，冗余只在楼与楼之间才起作用。OVH SBG2 在运行的 14,046 台服务器全部损毁[[9]](https://corporate.ovhcloud.com/en/newsroom/news/informations-site-strasbourg/)；BEA-RI 引用公开数据称，高峰时约 360 万个网站、46.4 万个域名无法访问，约占 OVH 前两周活跃 IP 的 18%[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。相邻的 SBG1 由集装箱叠放而成，12 个机房中 4 个部分损毁（33.3%）；SBG3 与 SBG2 之间有 2 小时防火墙和一段楼梯间隔开，受损明显较轻，尽管撤离时有防火门被留在开启状态[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。

对上层系统来说，这里有两个直接的结论。第一，楼内的 A/B 双路、2N UPS 都不能当作火灾场景下的独立故障域，跨楼才算；BEA-RI 建议互为冗余或备份的机房之间用防火墙和防火楼板分隔，就是在建筑层面把故障域切开[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。第二，用来恢复服务的工具本身也要在另一个故障域里。Kakao 的复盘写明，火灾断电后监控和分析工具一起瘫痪，服务器迁移和重装所需的环境配置信息大多在板桥，内部账号认证、代码管理、应用发布、wiki 等运维工具有一部分没有做冗余，拖慢了故障初期开发者恢复服务的速度，其中应用发布工具只在板桥内部做了冗余，没有跨数据中心冗余[[10]](https://www.kakaocorp.com/page/detail/9900)。韩国政府的通报还指出，Kakao 的灾备演练只针对部分服务器和网络故障，对一个数据中心整体失效的大型灾难准备不足[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。多活架构本身的设计在 [SRE-12](https://zyaochen.github.io/sre-runbook/12-multi-active-cells/) 和 [SRE-11](https://zyaochen.github.io/sre-runbook/11-dr-objectives/)，本篇只强调一点：演练时要把整栋楼连同它里面的运维工具一起摘掉。

## 第 5 章 · 典型故障与公开事故：电源室起火、断电延误与放气噪声

三起公开事故分别对应本篇的三个机制：OVH 是断电延误与整楼蔓延，板桥是锂电池与运维工具同楼，ING 是灭火系统自身的副作用。Google Cloud europe-west9 2023 年的漏水引发电池室火灾在本书 [FAC-11](./11-physical-fault-domains.md) 第 5.1 节有完整复盘，SRE-RunBook 的 [SRE-11](https://zyaochen.github.io/sre-runbook/11-dr-objectives/) 和 [SRE-03](https://zyaochen.github.io/sre-runbook/03-failure-domains/) 讨论了 RTO 与副本分布，这里只补一个本篇关心的细节：事件时间线记录了建筑消防系统的供水在 22:45（美国太平洋时间）用完[[4]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。

### 5.1 【公开事故】OVHcloud 斯特拉斯堡 SBG2（2021-03-10）：从下令断电到能射水用了 92 分钟

背景。斯特拉斯堡园区有 5 栋独立建筑，SBG5 尚未投运。SBG2 是 6 层模块化建筑，预制混凝土箱体挂在钢结构上，楼板为经膨胀型防火涂层处理的原木，外墙为单层板或铝板，设计目标是让室外空气流过楼体冷却服务器；结构有 1 小时耐火处理，楼板有 1 小时防火处理。供电来自两路 20 kV 进线、柴发和装有大量铅酸电池的能源室，SBG2 有 800 块 30 kg 的电池。园区五栋楼都没有自动灭火系统，消防供水只有一条公共管线和一个消火栓，流量低于 60 m³/h[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。

时间线（以 00:35 首个火警为 t0，来自 BEA-RI 报告，分钟数为本篇复算）[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)：

- t+0（00:35）：安保值班室收到 SBG2 能源室火警，00:37 保安在能源室看到浓黑烟，00:39 疏散，t+7（00:42）报警；
- t+15 分钟内：SBG2 所有楼层的吸气式探测器报警；
- t+23（00:58）：全站断电指令下达（报告未写明下令方）；t+24（00:59）首批消防到场，看到能源室内有电弧，水枪待命；
- t+38（01:13）、t+53（01:28）：OVH 人员先后停掉 SBG2 和其余三栋的备用电源；01:28 消防在 SBG2 立面部署水源，并报告火已蔓延到整个二层（法文 premier étage，即起火底层之上一层；报告第 V.2 节把这一节点记为 01:42）；01:42 有两支水枪在作业，01:49 因水量不足请求消防船支援；
- t+75（01:50）：供电公司在上游变电站远程切断两路 20 kV 进线；
- t+85（02:00）：SBG2 全面燃烧；02:14 楼内仍有电；
- t+115（02:30）：BEA-RI 估计此时现场才电气安全，对应大规模射水开始的时刻，此时 SBG2 已全面燃烧并向相邻楼蔓延；
- t+142（02:57）：法德联合消防船 Europa 到场，提供额外水源；t+173（03:28）：园区不再有电；
- t+370（06:45）：火势受控；t+567（10:02）：火被扑灭，距首警 9 小时 27 分。

OVH 官方的事故页面把起火时间写为 00:47，本篇时间线统一采用 BEA-RI 报告的 00:35[[9]](https://corporate.ovhcloud.com/en/newsroom/news/informations-site-strasbourg/)[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。

![OVH 从下令断电到能射水用了 92 分钟](assets/09-fire-suppression/fig-08.svg)

机制。BEA-RI 没有对起火的直接原因下结论（相关司法鉴定当时尚未完成），只列出可能性：UPS 附近冷却系统带来的液体或湿度、当天早上的维护操作、超出正常范围运行等；起火前几天，这台 UPS 曾因反复无故切到旁路而接受维护[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。对火势扩大的原因，报告列了四条：建筑设计让烟火在楼层间快速传播，没有自动灭火，电气安全化耗时，消防水量不足[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。报告还写到，即使消防水量合规，也很可能来不及在 SBG2 全面燃烧前投入，因此没有足够分隔的情况下，整楼火灾是数据中心运营方和消防部门都要预案的场景[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。

之后。OVH 宣布所有站点全面加装自动灭火并强化防火分区，管理设施和包括电池在内的供电设施移出数据楼主体；新投运的 SBG5 有 19 个以混凝土做 2 小时防火分隔的独立机房，7 个能源室和 3 个电池室在主楼之外，双重 VESDA 探测，冗余气体灭火，另有 120 m³ 储水[[18]](https://blog.ovhcloud.com/en/posts/hyper-resilience-ovhcloud-business-continuity-and-physical-security-2-5/)。服务器层面，OVH 通过加倍生产线把每周产能从 1,500 台提高到 3,000 台以上，用来补足损毁的服务器[[9]](https://corporate.ovhcloud.com/en/newsroom/news/informations-site-strasbourg/)。

### 5.2 【公开事故】SK C&C 板桥数据中心与 Kakao（2022-10-15）：锂电池室起火，运维工具与业务同楼

事实（来自韩国科学技术信息通信部 2022 年 12 月 6 日的调查通报）[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)：

- 10 月 15 日 15:19 左右，SK C&C 板桥数据中心地下三层电池室起火；
- 气体灭火装置动作，但锂电池的特性使气体难以扑灭，初期压制有限；
- 锂电池与部分 UPS 没有完全隔开，通报推定火的热量影响了 UPS，UPS 停机造成部分供电中断；火灾发生在特定空间时，该空间内的 UPS 同时故障，由它们供电的服务器只能断电；
- 电池上方的电力线被烧坏，为防止喷水时漏电造成二次损害，切断了全部电力；
- 消防确认 23:45 完全扑灭；10 月 19 日 05:00 左右恢复供电；Kakao 在 10 月 20 日 23:00 左右恢复全部服务；同楼的 Naver 做了跨数据中心冗余，服务本身没有中断，在切换到其他数据中心的过程中部分功能出错，主要功能约 20 分钟到 12 小时恢复。

按通报时刻（起火、恢复供电与 Kakao 恢复的时刻原文都带「左右」）复算，扑灭约用 8.4 小时，恢复供电约 85.7 小时（约 3.6 天），Kakao 全部服务恢复约 127.7 小时（约 5.3 天）。

![火约 8.4 小时扑灭，Kakao 恢复全部服务用了约 127.7 小时](assets/09-fire-suppression/fig-09.svg)

机制。同一栋楼、同一场火，两家公司的结果相差几天，区别在上层有没有把这栋楼当作一个故障域。通报指出，Kakao 大部分核心功能集中在板桥，Kakao 认证这类许多服务都依赖的核心功能也在板桥，运维和管理工具没有在其他数据中心做冗余，板桥的主用服务器停机后恢复因此被拖慢[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。Kakao 自己的复盘给出了更细的描述：受影响的服务器约占全部服务器的 34%；断电后监控和分析工具瘫痪，故障探测失灵；服务器迁移所需的环境配置信息大多在板桥；应用发布工具只在板桥内部做了冗余，没有跨数据中心冗余，导致全面故障[[10]](https://www.kakaocorp.com/page/detail/9900)。

整改。政府要求运营方研究在电池监控之外增加多种火灾探测手段，在物理上把电池与其他电气设备隔开，重新布置电池室内的电力线，并建立对火灾区域单独断电的能力；要求 Kakao 按数据中心全毁、网络瘫痪的最坏情况做演练[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。Kakao 公布已完成应用发布工具的跨数据中心冗余，下一步计划三重冗余（삼중화），并在电池室实施三重灭火：电气柜内独立灭火装置、可跨楼层调用的气体灭火、失败时封闭区域注入冷却水[[10]](https://www.kakaocorp.com/page/detail/9900)。

### 5.3 【公开事故·媒体报道】ING 罗马尼亚布加勒斯特（2016-09-10）：放气测试后数据中心停了 10 小时，媒体报道指向喷放噪声

事实。2016 年 9 月 10 日（周六），ING 罗马尼亚在布加勒斯特数据中心测试 Inergen 气体灭火系统。BBC 的报道引述 ING 发言人的说法：气体灭火系统的喷放对计算机服务器造成了「意外」损坏，问题从当地时间 13:00 持续到 23:00，提款机、网上银行和网站都不可用；由于自身的通信系统也受到影响，银行无法向客户解释情况；发言人还说，由于损坏的规模和复杂度，通过备份系统恢复的时间比定期测试时更长[[21]](https://www.bbc.com/news/technology-37337868)。噪声超过 130 dB 的说法来自 Motherboard 的报道，ING 发言人没有确认这一细节[[21]](https://www.bbc.com/news/technology-37337868)。

机制。Availability Digest 根据多家媒体报道整理：这次测试的气压高于预期，噪声超过了银行测量设备的 130 dB 上限，损坏了数十块硬盘；银行切换到几英里外的备份数据中心，需要冷启动，并在恢复前先复制了一份数据库[[19]](https://availabilitydigest.com/public_articles/1109/ing-fire-suppression-outage.pdf)。ING 没有公开完整复盘，以上细节来自媒体与第三方整理，硬盘损坏数量等数字没有官方确认。这起事故的价值在于说明：灭火系统的年度测试本身是一项高风险变更，硬盘所在机房的放气测试要按变更流程准备回退方案，包括提前关停或迁走硬盘负载。

### 5.4 【示意】BBU 机柜热失控遇上气体灭火

以下为按机制构造的示意场景，数字为算例。

一个 1,000 m³ 的机房模块原本按 HFC-227ea 设计气体灭火（7.0%，548.2 kg），后来上线一批带锂电 BBU 的机柜，每柜 16.2 kWh，没有重新评估消防方案。某天一柜 BBU 的一个模组热失控，柜内吸气式采样在一分钟内预警，房间升到 Fire 2 后联动关闭空调和防火阀，30 秒延时后喷放气体，可见火焰熄灭。

接下来的发展取决于热失控是否在柜内蔓延。如果蔓延到整柜，产气上界 32.4 m³，在关闭排风的房间里体积分数可达 3.14%，是 25% LFL 控制线的两倍多；若相邻柜被加热接力失控，两柜的上界 6.09% 越过可燃下限。气体的 10 分钟保持期过后，房间不能开门通风（会把氧气送进去），也不能不开门（可燃气在积聚），而气体已经喷完。按 FM 的思路，这个模块从上线 BBU 那天起就该改为喷淋（8 mm/min、60 分钟供水）加每三柜一块钢板隔断，并配置电池室级别的排风，把可燃气压在 1.5% 以下。

这个场景对应 UL FSRI Test 2 的过程，也正是 FM 不建议在含锂电 BBU 的机房用气体灭火的三条理由（第 3.4 节）所针对的情形；单柜超过 20 kWh 时，FM 要求按储能系统规范处理[[6]](https://fsri.org/sites/default/files/2021-07/UL9540AInstallationDemo_Report_Final_4-12-21.pdf)[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。

## 第 6 章 · Runbook：火灾防护的日常检查与烟雾告警后的处置

- [ ] **电源室火灾探测覆盖**：核对 UPS 室、电池室、配电室是否都在吸气式探测覆盖内；从最远采样孔吹烟测试，传输时间超过 60 秒则调整管网或分区[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。
- [ ] **探测阈值与告警路由**：导出探测器配置，核对四级阈值（例如 0.03% / 0.065% / 0.1% / 2.0% obs/m）与联动逻辑；预警（Alert）要进值班系统并有人确认，只响本地声光不算覆盖。
- [ ] **电池状态监测**：BMS 数据接入监控，电池单体温度、电压、内阻有告警；没有 BMS 的铅酸电池组按厂家寿命强制更换，到期未换的列为风险项[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。
- [ ] **锂电 BBU 柜容量盘点**：按 Ah × V / 1000 × 电芯数 × 模组数算每柜 kWh，超过 20 kWh 的机柜按储能系统重新评估消防方案；含 BBU 的机房若只有气体灭火，列为高风险整改[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。
- [ ] **气体防护区密封性**：每年检查防护区围护结构（或用书面管理程序跟踪围护结构变化），确认能在受保护物最高处把浓度保持在调整后最小设计浓度的 85% 以上至少 10 分钟；机房新开孔洞、改桥架后重新测试[[5]](https://www.nfpa.org/news-blogs-and-articles/blogs/2021/03/12/room-integrity-for-gaseous-fire-suppression-systems)。
- [ ] **喷放联动断电**：核对气体喷放告警是否触发该防护区 IT 设备与空调的自动或延时断电，断路器与分区的对应关系有现场标识；演练时实测断电完成时间，超过 10 分钟保持期则视为失效[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。
- [ ] **全站断电路径**：现场确认有一个在火灾时可到达的总断开点，能同时断市电进线、闭锁柴发自启动、断开电池；记录从下令到完全无电的预计分钟数，超过 30 分钟则整改。这个阈值是本篇建议值，OVH 实际用了 92 分钟[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。
- [ ] **EPO 防误触**：EPO 按钮有防护罩和两步确认，分区清晰；每次误触计入变更事故；UPS 电池在 EPO 后 5 分钟内断开的功能按厂家方法验证[[20]](https://apcbj.com/pdf/ASTE-5T3TTT_R4_EN.pdf)。
- [ ] **放气测试作为变更**：灭火系统年度测试前，对硬盘存储做负载迁移或停机准备，确认喷嘴类型、喷放时间（惰性气体配降噪喷嘴时 60 到 120 秒，没有降噪喷嘴时 90 到 120 秒）和喷嘴到机柜距离（小孔径至少 2 m）；警笛不用气动式[[1]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)[[19]](https://availabilitydigest.com/public_articles/1109/ing-fire-suppression-outage.pdf)。
- [ ] **消防水量**：核对园区消防水源能否满足喷淋作用面积 × 强度 × 60 分钟，例如 8 mm/min × 230 m² 需 110.4 m³；只有一个消火栓或流量低于 60 m³/h 的园区，与当地消防确认补充水源[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。
- [ ] **整楼故障域演练**：定期（建议每年至少一次，本篇自拟）把一栋楼的全部服务器、网络和运维工具一起摘掉，检查监控、认证、代码仓库、发布系统是否在另一栋楼可用；恢复时长超过目标则列入整改[[10]](https://www.kakaocorp.com/page/detail/9900)。
- [ ] **消防预案与外部协同**：与当地消防共享楼层图、电源室位置、断电步骤和联系人，定期联合演练（频率按本地消防要求定，来源未给出）；园区扩建后更新预案[[2]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)[[3]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。

## 延伸阅读

- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：锂电 UPS 的后备时长与寿命，以及本篇第 4.2 节里电池为何是最后一个断不掉的电源。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：烟雾预警后关空调会让机房以多快的速度升温。
- 📎 [FAC-10｜灾害与故障域｜雷击、洪水、地震与选址：外部灾害的概率、防护等级与选址取舍](./10-natural-hazards-siting.md)：另一类会整体带走一栋楼的外部灾害。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：楼、园区与可用区之间共享什么、隔多远。
- 📎 [FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md)：灭火系统测试与 EPO 误触这类设施变更的流程控制。
- 📎 [FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md)：放气噪声之外的硬盘故障率基线。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/) 与 [SRE-11｜韧性｜容灾的目标：RTO/RPO、容灾等级与成本](https://zyaochen.github.io/sre-runbook/11-dr-objectives/)：Google Cloud europe-west9 火灾与区域副本分布的完整讨论。
- 📎 [SRE-12｜韧性｜多活与单元化：从主备到 cell 架构](https://zyaochen.github.io/sre-runbook/12-multi-active-cells/)：整栋楼消失后流量和数据怎样在其他故障域里接住。
- 📎 [DATA-05｜存储引擎｜静默损坏、逻辑误删与 PITR 恢复：端到端校验和、物理快照、日志回放速度与恢复演练算术](https://zyaochen.github.io/sre-data/05-corruption-backup-pitr/)：备份放在哪个故障域、恢复演练怎样算时间，整楼损毁时这些决定了数据能否找回。

## 参考文献

[1] FM Global. Property Loss Prevention Data Sheet 5-32: Data Centers and Related Facilities, Interim Revision January 2024 (2024) [https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)

[2] Bureau d'enquêtes et d'analyses sur les risques industriels (BEA-RI). Rapport d'enquête sur l'incendie au sein du centre de stockage de données OVH situé à Strasbourg (67) le 10 mars 2021, N° MTE-BEARI-2022-005 (2022) [https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)

[3] 과학기술정보통신부 (Ministry of Science and ICT, Korea). 디지털서비스 장애 원인 조사결과 발표 등 – 부처 브리핑 (2022) [https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)

[4] Google Cloud. Multiple Google Cloud services in the europe-west9-a zone are impacted, Incident Report dS9ps52MUnxQfyDGPfkY (2023) [https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)

[5] Jonathan Hart. Room Integrity for Gaseous Fire Suppression Systems (NFPA Blog, 2021) [https://www.nfpa.org/news-blogs-and-articles/blogs/2021/03/12/room-integrity-for-gaseous-fire-suppression-systems](https://www.nfpa.org/news-blogs-and-articles/blogs/2021/03/12/room-integrity-for-gaseous-fire-suppression-systems)

[6] Adam Barowy, Alex Klieger, Jack Regan, Mark McKinnon. UL 9540A Installation Level Tests with Outdoor Lithium-ion Energy Storage System Mockups (UL Fire Safety Research Institute, 2021) [https://fsri.org/sites/default/files/2021-07/UL9540AInstallationDemo_Report_Final_4-12-21.pdf](https://fsri.org/sites/default/files/2021-07/UL9540AInstallationDemo_Report_Final_4-12-21.pdf)

[7] Siemens AG. Sinorix Silent Extinguishing: Disruption to Hard Disk Drives Caused by Inert Gas Extinguishing Systems, White Paper (2015) [https://www.sensecosystems.com/wp-content/uploads/2016/04/Noise-in-Datacentre-Risk-White-Paper-Rev-Sept-2015-1.pdf](https://www.sensecosystems.com/wp-content/uploads/2016/04/Noise-in-Datacentre-Risk-White-Paper-Rev-Sept-2015-1.pdf)

[8] Derek Sandahl, Alan Elder, Andrew Barnard. Impact of Sound on Computer Hard Disk Drives and Risk Mitigation Measures (Johnson Controls, 2018) [https://www.johnsoncontrols.com/-/media/project/jci-global/johnson-controls/us-region/united-states-johnson-controls/fire-suppression/gaseous-systems-and-control-panels/documents/bts_whitepaper_impactofsoundoncomputerharddiskdrivesandriskmitigationmeasures.pdf](https://www.johnsoncontrols.com/-/media/project/jci-global/johnson-controls/us-region/united-states-johnson-controls/fire-suppression/gaseous-systems-and-control-panels/documents/bts_whitepaper_impactofsoundoncomputerharddiskdrivesandriskmitigationmeasures.pdf)

[9] OVHcloud. Strasbourg Datacentre: Latest Information (2021) [https://corporate.ovhcloud.com/en/newsroom/news/informations-site-strasbourg/](https://corporate.ovhcloud.com/en/newsroom/news/informations-site-strasbourg/)

[10] Kakao. 우리의 재발 방지 계획 (Kakao Corp, n.d.) [https://www.kakaocorp.com/page/detail/9900](https://www.kakaocorp.com/page/detail/9900)

[11] David Rosewater, Loraine Torres-Castro, Paul Shoemaker. White Paper on Lithium-Ion Battery Safety for Use in Safety Planning at the Waste Isolation Pilot Plant, SAND2023-00556R (Sandia National Laboratories, 2022) [https://www.osti.gov/servlets/purl/2432253](https://www.osti.gov/servlets/purl/2432253)

[12] UL Solutions. Understanding UL 9540A, NFPA 855 and Large-Scale Fire Testing for Battery Energy Storage Systems (The Code Authority, n.d.) [https://www.ul.com/thecodeauthority/knowledge/understanding-UL-9540A-NFPA-855](https://www.ul.com/thecodeauthority/knowledge/understanding-UL-9540A-NFPA-855)

[13] Xtralis. VESDA-E VEP (UL 268 7th Ed.) Product Datasheet (n.d.) [https://xtralis.com/file/12015](https://xtralis.com/file/12015)

[14] Xtralis. IT/Server Room Fire Test Demonstrations – VESDA & Photoelectric Conventional Point Detectors, Technical Report (2008) [https://xtralis.com/file/559](https://xtralis.com/file/559)

[15] UNEP Halons Technical Options Committee. Technical Note #1 Revision 3: New Technology Halon Alternatives (2007) [https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf](https://ozone.unep.org/sites/default/files/2019-05/Technical%20Note%201%20-%20New%20Technology%20Halon%20Alternatives%20-%20Revision%203.pdf)

[16] DGA. Clean Agent Quantity Calculator (NFPA 2001) (2026) [https://dgaconsulting.net/tools/clean-agent-quantity-calculator/](https://dgaconsulting.net/tools/clean-agent-quantity-calculator/)

[17] Jonathan Hart. Can Sprinkler Protection Be Omitted If Another Extinguishing Agent Is Used? (NFPA Blog, 2020) [https://www.nfpa.org/news-blogs-and-articles/blogs/2020/09/11/can-sprinkler-protection-be-omitted-if-another-extinguishing-agent-is-used](https://www.nfpa.org/news-blogs-and-articles/blogs/2020/09/11/can-sprinkler-protection-be-omitted-if-another-extinguishing-agent-is-used)

[18] Jérémy Bouteraa. Hyper Resilience @OVHcloud: Business Continuity and Physical Security (2/5) (OVHcloud Blog, 2022) [https://blog.ovhcloud.com/en/posts/hyper-resilience-ovhcloud-business-continuity-and-physical-security-2-5/](https://blog.ovhcloud.com/en/posts/hyper-resilience-ovhcloud-business-continuity-and-physical-security-2-5/)

[19] Availability Digest. ING Bank Down Ten Hours Due to Fire-Suppression Test (2016) [https://availabilitydigest.com/public_articles/1109/ing-fire-suppression-outage.pdf](https://availabilitydigest.com/public_articles/1109/ing-fire-suppression-outage.pdf)

[20] Stephen McCluer. Understanding EPO and Its Downtime Risks, White Paper 22 Rev 4 (Schneider Electric, n.d.) [https://apcbj.com/pdf/ASTE-5T3TTT_R4_EN.pdf](https://apcbj.com/pdf/ASTE-5T3TTT_R4_EN.pdf)

[21] BBC News. Fire Drill Knocks ING Bank's Data Centre Offline (2016) [https://www.bbc.com/news/technology-37337868](https://www.bbc.com/news/technology-37337868)

---

上一篇：[FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md) · [目录](./README.md) · 下一篇：[FAC-10｜灾害与故障域｜雷击、洪水、地震与选址：外部灾害的概率、防护等级与选址取舍](./10-natural-hazards-siting.md)
