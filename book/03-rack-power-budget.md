# FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅

> **一句话**：一个机柜能放多少台服务器，由三个数字的最小值决定：最重那一相的电流、断路器在当前温度下能长期承载的电流、以及 A/B 两路中任何一路单独接住全部负载时的余量；铭牌功率把这个数算得过于保守，超额订阅把它放宽，放宽之后要靠功率封顶兜底。
>
> 🎯 **这篇文档解决什么问题**：机柜层有几类反直觉现象：一条 8.6 kW 的三相 PDU 总负载只有 7.8 kW 时，两根相线已经到 24 A 上限；两路各只用了 40% 的机柜，一路检修时另一路的某一相仍然会过载，因为负载没有按相均分；同样标 32 A 的断路器，装在 50 ℃ 的热通道里，目录给出的长期可用电流只有 30.1 A；按铭牌功率规划的机柜，Google 公开的例子里实测峰值不到铭牌的 60%，多出来的空间如果放满，就要接受一个由负载相关性决定的超限概率。本篇按「相 → 断路器 → 功率预算 → 超额订阅」的顺序拆开，给出每一步的公式和可复算算例，再对照三份公开事故报告。
>
> 使用方式：第 1 章讲机柜 PDU 的单相、三相、wye 与 delta，以及相平衡和中性线电流；第 2 章讲断路器的持续负载降额（北美 NEC 与 IEC 地区的差别）、跳闸曲线和上电冲击；第 3 章讲铭牌功率与实测峰值，以及 2N 机柜的功率预算；第 4 章讲超额订阅的统计依据和封顶兜底；第 5 章对照 Monnit 2026、Wikimedia 2018 与 2019 三份公开报告和一个示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **三相 PDU 的容量由最重的那一相决定**：三相回路的视在功率是 $`\sqrt{3} \times V_{LL} \times I`$，北美 415 V、30 A（持续 24 A）的三相回路是 17.25 kVA [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)；三相按 40/30/30 分配时，最重一相先到 24 A，整条 PDU 只能用到 14.4 kVA。delta 接法的 PDU 更反直觉，Cloudflare 公开的算例里 4 台 1800 W 机箱让两根相线到 22.9 A，整条 8.6 kW 的 PDU 最多只能用到 7.8 kW [[2]](https://blog.cloudflare.com/an-introduction-to-three-phase-power-and-pdus/)。
- **北美断路器按 80% 长期使用，IEC 地区按标称值使用但要按温度降额**：NEC 210.20(A) 要求断路器额定不低于持续负载（3 小时以上）的 125%，30 A 断路器长期只带 24 A [[3]](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/)；IEC 地区的回路按额定值描述，32 A 就是 32 A [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)，但 ABB 目录给出的 S 200 系列 32 A 断路器在 50 ℃ 环境下最大工作电流只有 30.1 A [[4]](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)，而机柜 PDU 通常装在机柜背面的热通道里 [[5]](https://www.ashrae.org/file%20library/technical%20resources/bookstore/ashrae_tc0909_power_white_paper_22_june_2016_revised.pdf)。
- **断路器按时间–电流曲线跳闸，过载越小撑得越久**：IEC 60898-1 规定 1.13 倍额定电流 1 小时内不跳、1.45 倍 1 小时内跳 [[4]](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)；Facebook 实测机柜和 RPP 能承受 10% 过载约 17 分钟，MSB 过载约 5% 最快 2 分钟就跳 [[6]](https://doi.org/10.1109/ISCA.2016.48)。这段时间是功率封顶控制器的反应窗口。
- **铭牌功率远高于实测峰值，群体峰值又低于个体峰值之和**：Google 2007 年的论文里，一台服务器的铭牌约 251 W，实测最高 145 W，不到铭牌的 60%；按集群实际出现过的峰值部署，同样的功率预算可以多放 7.0%–39.1% 的机器 [[7]](https://doi.org/10.1145/1250662.1250665)。
- **超额订阅要有兜底，冗余预留也可以拿来超额订阅**：Facebook 一台 2.5 MW 的 MSB 下接 4 台 1.25 MW 的配电柜 [[6]](https://doi.org/10.1109/ISCA.2016.48)；Microsoft 的 Flex 把 4N/3 分布式冗余里 25% 的预留功率也分配出去，多放 33% 的服务器，故障时要在 10 秒内把负载压回额定 [[8]](https://doi.org/10.1109/ISCA52012.2021.00033)。本篇收录的三份公开报告都出在最低一层：Monnit 2026 年一条 PDU 回路因负载不均跳闸，负载转到备用路后同一位置的断路器也跳了 [[9]](https://status.monnit.com/issues/6ac4148c2318dc6837e94928)。

本篇属于电力连续性维度，位于供电链的最末端。FAC-01 已经给出双路供电的判断规则：同一组负载 A、B 两侧读数之和不能超过单侧额定；本篇在这条规则上叠加持续负载降额、相平衡和环境温度，把「单侧额定」换成真正可用的数字。UPS 后备时长与柴发接力见 FAC-02，Tier 等级与组合可用性见 FAC-04。另外三个维度在这里露出接口：机柜 PDU 位于热通道，断路器的可用电流随热余量变化（FAC-05）；同一条 PDU 回路是机柜内最小的物理故障域（FAC-11）；服务器 PSU 的故障与更换属于硬件可靠性（FAC-13、FAC-15）。

![两条 415 V 30 A 的 PDU，常态可用预算只有 14.4 kVA](assets/03-rack-power-budget/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 三相与相平衡 | 总功率没满，为什么某一相已经到上限 | $`\sqrt{3} V_{LL} I`$、wye 与 delta、向量相加、中性线电流 | 机柜 PDU 的相电流与支路电流读数 |
| 第 2 章 · 断路器 | 这个电流能长期带吗，超了多久会跳 | NEC 80%、IEC 60898-1、温度与并排降额、B/C/D 曲线、上电冲击 | 断路器目录、PDU 支路告警阈值 |
| 第 3 章 · 功率预算 | 一个机柜按多少瓦规划 | 铭牌与实测峰值、群体峰值、碎片化、2N 下每路 40% | 实测功率分布、`calc/03.py` |
| 第 4 章 · 超额订阅 | 预算之上还能多放多少，风险多大 | 相关性、分层超额订阅、零预留冗余、封顶兜底 | 相关系数估算、封顶控制器 |
| 第 5 章 · 公开事故 | 机柜层在哪一环断开 | 负载不均、静默跳闸、失相 | 公开事故报告原文 |
| 第 6 章 · Runbook | 上架前、检修前、告警时先查什么 | 12 项检查与阈值 | 机柜 PDU、Redfish、BMC |

## 第 1 章 · 机柜 PDU 的三相：容量、接法与相平衡

三相 PDU 的铭牌容量是三相平均分配时的上限，任何一相先到额定电流，整条 PDU 就到了上限。所以机柜里第一个要看的数字是每一相的电流，总功率排在后面。

### 1.1 单相与三相：容量公式与线电压

Legrand 的《The iPDU Handbook》（第三版）给出了支路回路的容量公式：单相回路的容量是额定电压乘额定电流，三相回路是 $`\sqrt{3}`$ 乘额定电压乘额定电流，单位是 VA 或 kVA [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。这里的额定电压是线电压，即任意两根相线之间的电压；手册特意强调，无论三相回路有几根线，额定电压总是两根相线之间的电压，不是相线对中性线的电压。三相之间相差 120°，所以北美 120 V 的两根相线之间是 $`120 \times \sqrt{3} = 208`$ V，不是 240 V；同理 400 V 三相取一根相线对中性线，得到 $`400 / \sqrt{3} \approx 230`$ V。

$$S_{1\phi} = V \cdot I, \qquad S_{3\phi} = \sqrt{3} \cdot V_{LL} \cdot I, \qquad P = S \cdot \mathrm{PF}$$

视在功率 kVA 乘功率因数才是有功功率 kW。现代服务器电源带功率因数校正，PF 接近 1，本篇算例都按 PF = 1 处理，kVA 与 kW 数值相同；需要区分时会写出 PF，例如 415 V、24 A 的三相回路是 17.25 kVA，PF 取 0.95 时有功功率是 16.39 kW。

手册的图 5 列出了各地区常见回路的可用功率，`calc/03.py` 按公式逐行重算如下（北美回路按 80% 持续电流计算，原因见第 2 章；国际回路按额定电流计算）：

```text
== 1. Branch circuit capacity (iPDU Handbook Figure 5 rows, recomputed)
  120 V 1ph 20 A (16 A): 1.92 kVA
  208 V 1ph 30 A (24 A): 4.99 kVA
  208 V 3ph 30 A (24 A): 8.65 kVA
  415 V 3ph 30 A (24 A): 17.25 kVA
  415 V 3ph 60 A (48 A): 34.50 kVA
  230 V 1ph 32 A: 7.36 kVA
  400 V 3ph 16 A: 11.09 kVA
  400 V 3ph 32 A: 22.17 kVA
  400 V 3ph 63 A: 43.65 kVA
```

重算值与手册表中的值一致到 0.1（手册写作 1.9、5.0、8.6、17.2、34.5、7.4、11.1、22.2、43.6 kW；17.25 按四舍五入应为 17.3，手册写作 17.2，是截断）。手册在另一张表里把 415/240 V 三相 24 A 写作 17.3 kVA，那是按 $`3 \times 240 \times 24`$ 算的，与 $`\sqrt{3} \times 415 \times 24 = 17.25`$ 的差别来自 240 V 是 415 V 的近似相电压（精确值 239.6 V）。同样是 30 A 的回路，415 V 三相的 17.25 kVA 约是 208 V 单相 4.99 kVA 的 3.5 倍，这是高密机柜转向三相、转向更高电压的直接原因。

![同为 30 A，415 V 三相回路是 208 V 单相的 3.5 倍](assets/03-rack-power-budget/fig-02.svg)

### 1.2 wye 与 delta：插座上拿到的是哪一个电压

三相 PDU 有两种接法。手册的描述是：delta（Δ）接法只有三根相线，任意两根相线之间就是一个支路，插座得到 208 V 或 400 V 的线电压；wye（Y）接法多一根中性线，取两根相线得到线电压，取一根相线对中性线得到 120 V 或 230 V 的相电压 [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。北美常见 208 V delta（3 根相线加地线）和 208/120 V wye（3 根相线加中性线加地线）；400/230 V wye 在欧洲是标准做法，手册说它在北美高功率机柜里也越来越常见。

两种接法的电流关系不同。Cloudflare 2020 年介绍三相 PDU 的文章写了两组公式：delta 中线电压等于相电压，线电流等于 $`\sqrt{3}`$ 倍相电流；wye 中线电压等于 $`\sqrt{3}`$ 倍相电压，线电流等于相电流 [[2]](https://blog.cloudflare.com/an-introduction-to-three-phase-power-and-pdus/)。对机柜 PDU 来说，「相电流」就是每个支路（插座组）里流的电流，「线电流」是 PDU 输入线缆每一根相线上流的电流。输入断路器保护的是线电流，支路断路器保护的是支路电流，两者在 delta 接法里不相等。

### 1.3 相平衡：最重的一相先到上限

wye 接法下每一相独立：415 V wye 每相对中性线是 239.6 V，持续 24 A 时每相能带 5.75 kVA，三相合计 17.25 kVA。负载如果按 40/30/30 分配，最重的那一相在总负载 $`5.75 / 0.4 = 14.4`$ kVA 时就到了 24 A，PDU 只用到平衡容量的 83%。手册把这件事概括为负载平衡：三相均衡时配电效率最高、中性线电流最小；不平衡会多发热，并增加 PDU 或上游断路器跳闸的机会 [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。

delta 接法的不平衡更难心算，因为每根相线同时属于两个支路，线电流是两个支路电流的向量差。Raritan 2011 年的一篇博客给了一个例子：L1/L2 支路上已有 10 A 负载，再在 L2/L3 支路上加一个 10 A 负载，L1 和 L3 各是 10 A，L2 是 17.3 A，不是 20 A；作者的结论是每根线上的电流取决于另外两根线，要做向量加法，没法心算 [[10]](https://www.raritan.com/blog/detail/how-to-calculate-current-on-a-3-phase-208v-rack-pdu-power-strip)。`calc/03.py` 用基尔霍夫电流定律重算，结果一致：

$$I_1 = I_{12} - I_{31}, \qquad I_2 = I_{23} - I_{12}, \qquad I_3 = I_{31} - I_{23}$$

其中三个支路电流分别与 $`V_{12}`$、$`V_{23}`$、$`V_{31}`$ 同相（PF = 1），彼此相差 120°。两个相差 120° 的电流相减，模长是 $`\sqrt{a^2 + b^2 + ab}`$，所以两个 10 A 得到 $`10\sqrt{3} = 17.3`$ A。

Cloudflare 的文章给了一个更接近实际上架的算例 [[2]](https://blog.cloudflare.com/an-introduction-to-three-phase-power-and-pdus/)。208 V、24 A 的 delta PDU 平衡容量是 8.6 kW，每个支路 2.88 kW；把一个支路加到 3.88 kW、另一个减到 1.88 kW，总和仍是 8.6 kW，PDU 已经超出容量。用 1800 W 的 2U4N 机箱上架时，8.6 kW 最多放 4 台，4 台没法均分到 3 个支路，一个支路要放 2 台。脚本按这个摆法重算：

```text
  Cloudflare 2020: 4 x 1800 W chassis, 2 on L1/L2, 1 on L2/L3, 1 on L3/L1
    lines 22.9 / 22.9 / 15.0 A, total 7.2 kW
    margin to 24 A on L1/L2: 1.1 A
    headroom on L1/L2 = 242 W, on L2/L3 = 298 W
    +298 W on L2/L3 and L3/L1 -> lines 24.0 / 24.0 / 17.5 A, total 7.8 kW of 8.6
    branch fuse 20 A at 208 V = 4.16 kW
```

L1、L2 两根相线已经到 22.9 A，离 24 A 只剩 1.1 A；L1/L2 支路再加 242 W，或 L2/L3 支路再加 298 W，就会有一根相线到 24 A。最均衡的补法是在另外两个支路各加 298 W，总负载 7.8 kW 时 L1、L2 同时到 24 A。这些数与原文一致。原文还提醒，支路上通常装的是 20 A 熔断器或断路器，所以把负载集中到一个支路时，那个支路在 208 V × 20 A = 4.16 kW（原文取整为 4.2 kW）就会跳开，远低于 8.6 kW。

![4 台 1800 W 机箱让两根相线到 22.9 A，整条 PDU 只能用到 7.8 kW](assets/03-rack-power-budget/fig-03.svg)

手册给出的工程对策有两条 [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。一是选用按插座交替分相的 PDU：相邻插座按 A-B-C-A-B-C 轮换相位，不是按支路成块分配（A-A-B-B-C-C），插座用不同颜色区分，同型号服务器从上到下插满时自然接近均衡。二是用线电流计量：三相 PDU 的线计量用来平衡各相线的取电，手册写明一根线比其他线多取电会浪费可用功率，wye 接法下还会给中性线带来过大的负担。

### 1.4 中性线电流：平衡时为零，失去一相时与相电流一样大

wye 接法下，三相电流在中性线上按向量相加。线性负载、PF = 1 时：

$$I_N = \left| I_a + I_b \angle{-120^\circ} + I_c \angle{120^\circ} \right| = \sqrt{I_a^2 + I_b^2 + I_c^2 - I_a I_b - I_b I_c - I_c I_a}$$

```text
== 4. Wye neutral current (unity PF, linear loads)
  balanced 24/24/24: I_N = 0.0 A
  24/16/8: I_N = 13.9 A
  one phase off 0/24/24: I_N = 24.0 A
  one phase only 24/0/0: I_N = 24.0 A
  WP 26 theoretical harmonic bound 1.7 x 24 A = 40.8 A
```

三相各 24 A 时中性线电流为 0；24/16/8 时是 13.9 A；某一相失电、另两相仍是 24 A 时，中性线是 24.0 A，与相电流一样大。上游某一相的熔断器熔断，或者按相分别装的单极断路器中某一个跳开，都会让 PDU 进入这种状态（多极断路器过载时各极一起断开，正常情况下不会只断一极）；第 5.3 节是一份失相的公开记录，但报告没有给出 PDU 接法和各相电流。Vertiv 的机柜 PDU 白皮书提醒，选 wye 接法的 PDU 时要确认输入电缆能承受不平衡负载下的中性线电流；同一份白皮书把「某一相输入失电时，接在其余两相上的插座继续供电」列为高可用 PDU 的设计考虑 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/white-paper-rack-pdu-en_7014_0.pdf)。

非线性负载会让中性线电流更大。Schneider WP 26 解释，三次谐波电流在中性线上相加，不会相互抵消；对符合 IEC 谐波标准的设备，在所有回路满载、单台负载不超过 675 W、且都按标准上限产生三次谐波的条件下，中性线电流理论上最多是相电流的 1.7 倍，对 24 A 的回路是 40.8 A [[12]](https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN)。同一份白皮书也说，由于法规要求设备带功率因数校正，这个问题在数据中心里已经不再显著。对今天的机柜，不平衡带来的中性线电流比谐波更值得看。

![失去一相时，中性线电流与相电流一样大](assets/03-rack-power-budget/fig-04.svg)

## 第 2 章 · 断路器：额定、降额与跳闸曲线

断路器上印的额定电流不是机柜能长期带的电流。北美按 80% 用，IEC 地区按 100% 标称、再按温度和并排安装降额；超过额定以后，断路器按时间–电流曲线延时跳开，过载越小，延时越长。

### 2.1 北美：持续负载与 80% 规则

NEC 把持续负载定义为「最大电流预计持续 3 小时或更长的负载」，210.20(A) 要求：支路回路带持续负载时，过流保护装置的额定不低于非持续负载加上 125% 的持续负载 [[3]](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/)。IAEI 杂志 2016 年的一篇文章解释了这个系数的来历：按额定值的 80% 使用过流保护装置，考虑的是装在箱体里时较高的环境温度，也与这类装置在标准中的测试方式一致；UL 489 另有标为「100% 额定」的断路器，可以按额定值长期使用，但有专门的标识和安装条件，在 250 V 及以下只有框架 250 A 及以上的才有，所以 208 V、120 V 机柜回路的 20 A、30 A 断路器都要按 80% 用；额定电压 250 V 以上的多极断路器（例如 415 V 三相）不受这个框架下限约束，能否按 100% 用取决于是否带 100% 额定标识和规定的箱体条件，而且 PDU 输入插头仍受下文 UL 62368-1 的 80% 限制。

$$I_{\text{cont}} \le \frac{I_{\text{rated}}}{1.25} = 0.8 \, I_{\text{rated}}$$

数据中心的 IT 负载几乎都是持续负载，所以北美的机柜回路一般按 80% 规划：15 A 回路长期 12 A，20 A 回路 16 A，30 A 回路 24 A，60 A 回路 48 A。iPDU 手册把 80% 后的数值叫作降额电流或负载容量，北美 PDU 规格书常同时写三个数，例如「每相最大线电流 30 A（wye）、额定电流 24 A（30 A 降额到 80%）」；手册还提到，北美 IT 设备安全标准 UL 62368-1 不允许插头和插座在超过其额定电流 80% 的条件下工作，所以额定 24 A 的 PDU 要配 30 A 的输入插头 [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。

### 2.2 IEC 地区：标称就是额定，但温度和并排会打折

iPDU 手册写明，欧洲和世界其他地区按额定容量描述回路，例如 16 A 和 32 A [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。所以同一张容量表里，北美 30 A 回路按 24 A 算，国际 32 A 回路按 32 A 算。这不代表 IEC 地区的断路器没有余量要求，余量体现在另外两处。

第一处是标准本身的约定电流。ABB 的小型断路器技术目录列出了 IEC/EN 60898-1 对 B、C、D 三种特性的要求：1.13 倍额定电流（约定不脱扣电流）时 1 小时内不跳，1.45 倍（约定脱扣电流）时 1 小时内跳 [[4]](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)。对 32 A 断路器，这两个数是 36.2 A 和 46.4 A。也就是说，略超额定的电流可以维持很久，标准只保证到 1.45 倍才在 1 小时内动作。

第二处是环境温度和并排安装。目录写明，B、C 特性的热脱扣器在 30 ℃ 标定，环境温度升高时，脱扣特性上的电流值每 10 K 约降 6%。另一张表给出 S 200 系列在不同环境温度下允许的最大工作电流，降幅小一些：32 A 断路器在 40 ℃ 时是 31.0 A（97%），50 ℃ 时是 30.1 A（94%）；16 A 断路器在 50 ℃ 时是 15.0 A。多个断路器并排安装时还要再乘一个修正系数，目录的例题是一个 S 202 C16 在 40 ℃、旁边并排 8 个器件时，长期可用电流为 $`15.1 \times 0.77 = 11.63`$ A，只有标称的 73%。

![北美按 80% 用断路器，IEC 地区要按温度与并排再打折](assets/03-rack-power-budget/fig-05.svg)

温度对机柜 PDU 尤其要紧，因为它的位置在热通道一侧。ASHRAE TC 9.9 2016 年的配电设备白皮书把机柜 PDU 的典型位置列为热通道，并指出：服务器入口温度升到 35 ℃ 和 45 ℃ 时，多数服务器的排风温度最高在 58–60 ℃ 之间；机柜 PDU 通常没有风扇、靠自然对流散热，又很难从机柜前面的冷通道取风，所以要按比 IT 设备高得多的温度设计。关于其中的断路器，白皮书写道，多数液压电磁式断路器的额定使用温度是 85 ℃，有些较便宜的热磁式断路器只到 40 ℃；机柜 PDU 内部断路器的误跳闸代价很高，选型时值得向厂商确认这一点 [[5]](https://www.ashrae.org/file%20library/technical%20resources/bookstore/ashrae_tc0909_power_white_paper_22_june_2016_revised.pdf)。制冷侧的热余量怎样变化见 FAC-05 与 FAC-08；对配电来说，环境从 30 ℃ 升到 50 ℃，按 ABB 的表，32 A 断路器的长期可用电流从 32 A 降到 30.1 A。

### 2.3 跳闸曲线：热、电磁与液压电磁

iPDU 手册把断路器分成四类 [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)：热式靠双金属片受热弯曲，能区分短时冲击和持续过载，动作较慢；电磁式靠线圈，电流一到阈值立即跳，对服务器不合适，因为服务器上电冲击可比正常电流高出 30% 到 200%；热磁式把两者结合，延时躲过正常冲击、大电流时快速动作，但热式和热磁式都受环境温度影响；液压电磁式在电磁机构上加液压延时，有两段式响应，过载时延时、短路时快速动作，而且不受环境温度影响。手册说机柜 PDU 里的断路器通常是热磁式或液压电磁式。

IEC 60898-1 的 B、C、D 三种特性规定的是电磁脱扣（瞬时）段的位置：B 特性在 3 倍额定电流时 0.1 秒内不跳、5 倍时 0.1 秒内跳；C 特性是 5 倍和 10 倍；D 特性是 10 倍和 20 倍 [[4]](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)。对 16 A 断路器，瞬时脱扣区间分别是 48–80 A、80–160 A、160–320 A。热脱扣段对三种特性相同，都是上一节的 1.13 倍和 1.45 倍。

在 1.13 倍和瞬时段之间，是一条随过载倍数下降的反时限曲线。Facebook 在 Dynamo 论文里测量了自家各层断路器的跳闸时间（数据来自厂商测试）[[6]](https://doi.org/10.1109/ISCA.2016.48)：断路器只在电流超过额定、并且持续时间与过载幅度成反比时才跳；机柜和 RPP 能承受 10% 的功率过载约 17 分钟（约 1020 秒）；越低层的设备能承受的相对过载越大，例如 RPP 能承受 40% 过载约 60 秒，而 MSB 在同样 60 秒里只能承受约 15%；MSB 过载约 5% 时，最快 2 分钟（120 秒）就会跳。同一篇论文测得，60 秒窗口内功率需求的上涨幅度从 MSB 层的 3% 到机柜层的 30% 不等，足以在几分钟内触发跳闸。

![过载 10% 机柜级能撑约 17 分钟，MSB 过载 5% 只撑 2 分钟](assets/03-rack-power-budget/fig-06.svg)

这条曲线有两个用法。一是反应窗口：Dynamo 据此把功率采样做到亚分钟级，要求在 2 分钟内完成封顶，设计目标是 10 秒内完成控制动作并让功率稳定下来。二是不依赖它：Google 的 Thunderbolt 论文指出，多数断路器在到达额定功率时不会立即跳闸，可能容忍几秒到几十分钟的过载，但能撑多久取决于断路器设计、过载幅度和环境温度，难以预测，过载还会缩短设备寿命，所以他们把高阈值设在受保护限值的 98%，不去动用过载区 [[13]](https://www.usenix.org/conference/osdi20/presentation/li-shaohong)。

### 2.4 上电冲击：单台无害，同时上电会叠加

服务器电源上电时，输入端的大电容充电，会产生几倍于工作电流的冲击。HP 2004 年的技术简报给出的例子是 ProLiant DL380 G2 的规格：每个电源最大 50 A、最长 2 ms；简报写明真实冲击通常远短于 2 ms，单台不成问题，但冲击电流是相加的，多台同时上电很容易超过 50 A [[14]](https://h10032.www1.hp.com/ctg/Manual/c00099859.pdf)。按规格值逐台相加，一条 PDU 上 20 颗电源同时上电的理论上限是 1000 A，持续时间是毫秒级。Vertiv 的机柜 PDU 白皮书给出的量级相近：服务器电源大电容充电造成的冲击可超过 50 A，持续几十微秒 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/white-paper-rack-pdu-en_7014_0.pdf)。

毫秒级及更短的冲击落在曲线的电磁脱扣段，能否引起跳闸取决于峰值相对瞬时脱扣阈值的位置和持续时间。HP 的建议有两条：在每个机柜多装几条 PDU，分散冲击，并确认给这些 PDU 供电的断路器适合这种工况，在欧盟多数地区建议用 D 特性断路器；以及用有序的断电和上电流程，来电后先给一部分设备送电，再送其余设备 [[14]](https://h10032.www1.hp.com/ctg/Manual/c00099859.pdf)。

第二条在可开关的机柜 PDU 上可以自动完成。Vertiv GU2 系列的应用说明写道，上电时序通过错开各插座的接通时间限制冲击，避免过流保护装置误跳；每个插座的上电延时可设 0–600 秒，以 0.25 秒为步长，出厂默认从低号到高号每隔 0.25 秒接通一个插座 [[15]](https://www.vertiv.com/495974/globalassets/products/critical-power/power-distribution/limit-inrush-current--manage-device-power-on-dependencies-on-gu2-switched-rpdus-.pdf)。按默认值，24 个插座全部接通需要 6 秒。这个时序在整机柜断电后恢复时最有用，第 5 章 Wikimedia 的案例里，送电恢复就发生在机柜断路器被复位的那一刻。

## 第 3 章 · 功率预算：铭牌、实测峰值与 2N 下的 40%

机柜的功率预算有两个方向相反的误差：按铭牌功率规划会把机柜填得太空，按单侧读数规划会把 2N 机柜填得太满。前者浪费容量，后者在一路失电时跳闸。

### 3.1 铭牌功率是怎样来的

iPDU 手册对铭牌数据的描述是：设备厂商给出的电气功耗信息，通常是对设备可能取用的最大功率的保守估计 [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。Fan、Weber 与 Barroso 2007 年在 ISCA 发表的《Power Provisioning for a Warehouse-sized Computer》说得更具体：铭牌的主要目的是告诉用户需要什么样的供电设施才能安全供电，是一个保证不会达到的保守值，厂商通常把满配系统里所有部件的最坏功耗相加得到 [[7]](https://doi.org/10.1145/1250662.1250665)。论文的表 1 是一台双路 x86 服务器的部件峰值：CPU 2×40 W、内存 4×9 W、硬盘 12 W、PCI 2×25 W、主板 25 W、风扇 10 W，合计直流 213 W；按 85% 的电源效率折算，铭牌约 251 W。用最耗电的基准测试实测，这台服务器最高只到 145 W，不到铭牌的 60%（脚本算出 57.9%）。

HP 2004 年的简报给了一个现场例子：一个 ProLiant DL360 的部署按每台 292 W 的铭牌规划，实测两颗处理器、两块 18 GB 硬盘的配置平均 192 W，是铭牌的 65.8% [[14]](https://h10032.www1.hp.com/ctg/Manual/c00099859.pdf)。简报称一个 42 台服务器的机柜「未使用的功率」为 8,064 W；按差值计算是 $`42 \times (292 - 192) = 4{,}200`$ W，8,064 W 恰好等于 $`42 \times 192`$，原文这个数与它的文字描述对不上，本篇按 4,200 W 理解。

### 3.2 群体峰值低于单机峰值之和

铭牌之外的第二层保守来自同时性。Fan 等人用半年的功率估算数据统计了机柜、PDU 和集群三个层级的功率分布 [[7]](https://doi.org/10.1145/1250662.1250665)：Websearch 的一些机柜在某些时段达到实测峰值的 98%，整个集群从未超过 93%；Webmail 机柜最高约 92%，集群 86%；Mapreduce 的机柜接近 100%，集群约 90%。三种负载混合后，峰值只有 85%，比任何单一负载都低，因为不同负载之间的峰值相关性比同一负载内部低。一个真实数据中心（含未调优和半部署的服务）的峰值只有实测峰值的 72%。

如果按集群实际出现过的峰值去部署，同样的功率预算能多放的机器比例是 $`1/p - 1`$。论文表 3 给出了各集群的观测峰值，按它重算：

```text
  extra machines if provisioned at observed cluster peak (1/peak - 1), Table 3 peaks:
    Websearch peak 93.5%: 7.0%
    Webmail peak 86.5%: 15.6%
    Mapreduce peak 90.1%: 11.0%
    Mix peak 85.4%: 17.1%
    Real DC peak 71.9%: 39.1%
```

这组结果与论文表 2 中「不封顶」那一行完全一致。论文的结论是：单一调优负载可以多放 7%–16%，混合负载的真实数据中心可以多放 39%（这些是表 2 中不封顶的数字），功率封顶可以作为超额订阅的安全网，帮助拿到这部分空间；同时它明确写道，在机柜层超额订阅风险很高，因为大型互联网服务能让几百台服务器同时进入高负载，较容易利用的超额订阅机会在设施层（几千台服务器）。第 4 章会用一个示意模型解释为什么层级越低风险越高。

![按群体峰值部署，可多放 7.0%–39.1% 的机器](assets/03-rack-power-budget/fig-07.svg)

### 3.3 碎片化：装不下最后一台

第三层损失来自整数。Fan 等人的例子是：一个 2.5 kW 的回路只能放 4 台 520 W 的服务器，第 5 台会超限，于是这个回路至少有 17% 的容量用不上（脚本算出 $`1 - 4 \times 520 / 2500 = 16.8\%`$）[[7]](https://doi.org/10.1145/1250662.1250665)。如果数据中心设计成 PDU 级容量恰好等于下面所有回路容量之和，这种闲置会沿供电链向上累积，最后在数据中心层变成实打实的浪费。Cloudflare 的 2U4N 例子是同一件事在三相上的版本：8.6 kW 的 PDU 放 4 台 1800 W 机箱后，相平衡又让它停在 7.8 kW [[2]](https://blog.cloudflare.com/an-introduction-to-three-phase-power-and-pdus/)。文章接着算了另一种做法：同样的功率换成每台 450 W 的 1U 服务器，可以放 18 个节点，比 4 台 2U4N 的 16 个节点多 2 个。粒度越细，碎片越小，相平衡也越容易。

### 3.4 2N 机柜：每路常态不超过 40%

FAC-01 第 3.4 节的规则是：同一组双路负载，A、B 两侧读数之和不能超过单侧额定。叠加北美的 80% 规则以后，单侧能长期带的是额定的 80%，所以常态下每路不超过额定的 40%。iPDU 手册给出了同样的数字：典型的 1U 服务器机柜装两条 PDU 做冗余，每条加载到 40%，这样一路失电时，另一路不会超过 NEC 要求的 80% 降额电流 [[1]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)。

HP 2004 年简报画了反例 [[14]](https://h10032.www1.hp.com/ctg/Manual/c00099859.pdf)：两条 16 A 的 PDU 各带 12 A，单看每条都在额定以内；一路失电后另一路要承担 24 A，是额定的 150%。简报里的 16 A 已经是 20 A 回路按 NEC 80% 降额后的数值（其表 1 写作 Max load 80% per NEC 16 A），不需要再打八折。简报的原话是，这样加载会破坏冗余，一路失电时整个机柜过载，并说正常运行时每条 PDU 不应超过其额定容量的 50%。它还描述了这种情况怎样发生：电工测量发现 PDU 取用的电流低于容量，于是往机柜里继续加设备。

把本章几个折扣放在一起，就是导读那张图。以北美 A/B 各一条 415 V、30 A 三相 wye PDU 的机柜为例：

```text
== 2. Running example: A/B rack, 415 V 3ph 30 A wye PDU per side
  one side nameplate = 21.56 kVA; A + B nameplate = 43.1 kVA
  one side continuous (80 %) = 17.25 kVA
  rack budget under 2N = 17.25 kVA, i.e. 8.63 kVA per side normally
  per-side normal load as share of side nameplate = 40%
  rack budget as share of A+B nameplate = 40%
  per-phase continuous = 5.75 kVA; heaviest phase 40/30/30 -> 14.4 kVA
  40/30/30 budget as share of balanced = 83%
  IEC counterpart: 400/230 V 3ph 32 A, rated at nominal current
    side = 22.17 kVA, 40/30/30 -> 18.5 kVA
```

两条 PDU 按额定电流合计 43.1 kVA；2N 下机柜只能按单侧算，21.56 kVA；北美持续负载按 80%，17.25 kVA，常态每路 8.63 kVA；三相再按 40/30/30 不平衡，14.4 kVA。最后这个数是两条 PDU 名义容量的三分之一左右。IEC 地区的 400 V、32 A 三相 PDU 单侧是 22.17 kVA，同样的不平衡下是 18.5 kVA，但如果 PDU 位于 50 ℃ 的热通道，第 2.2 节的温度降额还要再乘进去。

## 第 4 章 · 超额订阅：用统计换容量，用封顶兜底

超额订阅是把各层的功率预算按实测分布而不是铭牌分配，让下层容量之和大于上层容量。它能成立靠的是第 3 章的同时性；它的风险由负载之间的相关性决定，所以要有一个在断路器跳闸之前把功率压下来的机制。

### 4.1 每一层都在超额订阅

Dynamo 论文描述了 Facebook 数据中心的配电层级 [[6]](https://doi.org/10.1109/ISCA.2016.48)：每台 MSB 额定 2.5 MW，下面最多接 4 台 1.25 MW 的配电柜（SB），每台 SB 再供 190 kW 的 RPP，RPP 供到机柜。论文写明每一层都是超额订阅的：上级设备供出的功率小于其下级设备峰值之和，MSB 的 2.5 MW 对应下级峰值 $`4 \times 1.25 = 5`$ MW，是 2.0 倍。论文还统计了不同层级的功率波动：机柜层最坏情况的功率变化在不同时间窗口下是 10% 到 50%，MSB 层只有 1% 到 6%，层级越高，负载复用让相对波动越小。

这与 Fan 等人「机柜层超额订阅风险高、设施层机会大」的判断是同一件事的两面 [[7]](https://doi.org/10.1145/1250662.1250665)。

### 4.2 相关性决定超限概率（示意）

下面用一个示意模型说明为什么相关性比台数更要紧。以下为示意参数：一个配电单元下 400 台服务器，每台功率均值 300 W、标准差 60 W，铭牌 500 W；按铭牌规划需要 200 kW，现在只给 140 kW 预算（铭牌的 70%），比均值总和 120 kW 多 20 kW。假设任意两台服务器功率的相关系数都是 $`\rho`$，总功率近似正态分布：

$$\sigma_{\Sigma} = \sigma \sqrt{n + n(n-1)\rho}, \qquad P(\text{超限}) = P\!\left(Z > \frac{B - n\mu}{\sigma_{\Sigma}}\right)$$

```text
  Correlation model (illustrative): 400 servers, mean 300 W, sd 60 W, budget 140 kW
    mean sum = 120 kW; nameplate 500 W x 400 = 200 kW; budget/nameplate = 70%; margin over mean = 20 kW
    rho=0.00: sd_sum = 1.20 kW, P(exceed) = 0.00%
    rho=0.05: sd_sum = 5.49 kW, P(exceed) = 0.01%
    rho=0.10: sd_sum = 7.67 kW, P(exceed) = 0.46%
    rho=0.20: sd_sum = 10.79 kW, P(exceed) = 3.19%
    rho=0.30: sd_sum = 13.18 kW, P(exceed) = 6.46%
```

完全独立时，400 台的总功率标准差只有 1.20 kW，20 kW 的余量几乎不可能被突破。相关系数到 0.05，标准差升到 5.49 kW，超限概率 0.01%；到 0.2 时是 3.19%，到 0.3 时是 6.46%。相关系数来自同一个服务的同步负载、同一时刻的批处理、故障恢复后的集中重启，这些都是机柜层和同一服务的集群里常见的情形。所以超额订阅比例的依据要来自实测的群体峰值分布，并且按服务混合程度分开看，不宜用单机分布套独立假设。这个模型没有考虑时间维度：超限的持续时间和第 2.3 节的跳闸曲线一起，才决定会不会真的跳闸。

![同样 20 kW 余量，相关系数到 0.2 时超限概率升到 3.19%](assets/03-rack-power-budget/fig-08.svg)

### 4.3 把冗余预留也分配出去

第 3.4 节的 40% 来自冗余：2N 的另一半功率平时闲着，只在一路失电时用。Microsoft 2021 年在 ISCA 发表的 Flex 把这部分预留也拿来超额订阅 [[8]](https://doi.org/10.1109/ISCA52012.2021.00033)。它的前提是 4N/3 分布式冗余：每个机柜接一对 PDU，两条 PDU 接到不同的 UPS，每台 UPS 的负载与另外三台各共享约三分之一；一台 UPS 退出时，它的负载按 PDU 与 UPS 的对应关系瞬间转到其余三台。传统做法下，每台 UPS 只能分配 75% 的容量，其余作为预留；Flex 把预留全部分配，服务器数量多出 33%。

代价是故障时的负载会到 133%。论文给出了他们 UPS 的容忍曲线：在最坏的 133% 故障负载下，UPS 能撑 10 秒，之后在 100% 负载下还能再撑 3.5 分钟，让柴发启动接载。所以 Flex 规定，从检测到故障、收集遥测到控制器动作，把功率压回 UPS 额定以下的端到端时间不超过 10 秒；压的方式是关掉有软件冗余的负载，并对不能关的负载做功率封顶。论文也写明了一个限制：在已有的数据中心里只用了部分预留，原因是上游设备（中压变压器、馈线、柴发）的持续负载能力不支持全部负载，且 UPS 电池的过载能力不够撑到检测和控制完成。论文论证 N+1 不适合这种做法，因为冗余电源平时不带载；2N 也不理想，因为一路故障时另一路最坏要承担两倍于常态的负载。

这一节与 FAC-01 的分布式冗余互相印证：4N/3 的每路上限 75% 就是 FAC-01 中 $`(k-1)/k`$ 在 $`k=4`$ 时的值。

### 4.4 封顶是兜底，不是预算

超额订阅之后，断路器的反时限曲线就是封顶控制器的时间预算。三篇论文给出的参数可以放在一起看：

- Dynamo：功率采样间隔几秒，控制动作与功率稳定的目标是 10 秒；叶子控制器的封顶阈值通常是断路器限值的 99%，封顶目标保守地取在限值以下 5%。论文报告 Dynamo 在 6 个月里阻止了 18 次潜在的断电 [[6]](https://doi.org/10.1109/ISCA.2016.48)。
- Thunderbolt：功率每秒读一次，从高功率到被压下来的端到端时间通常是 1–2 秒，按 5 秒做预算；5 秒内接近满载的集群功率上涨不超过受保护限值的 2%，所以高阈值设在 98%；部署后在多个生产集群实现了 9%–25% 的超额订阅 [[13]](https://www.usenix.org/conference/osdi20/presentation/li-shaohong)。
- Flex：故障后 10 秒内把负载压回 UPS 额定 [[8]](https://doi.org/10.1109/ISCA52012.2021.00033)。

Dynamo 论文还记录了一次封顶起作用的过程：一次影响多个数据中心的计划外故障之后，位于艾奥瓦州 Altoona 的一个数据中心在恢复过程中接到明显高于平常的流量，又叠加大量服务器同时启动，一台 SB 的功率逼近断路器限值，SB 级控制器通过封顶把功率压在限值以下 [[6]](https://doi.org/10.1109/ISCA.2016.48)；控制环的经过见 [CTL-17](https://zyaochen.github.io/sre-control/17-power-capping-control/) 第 5.1 节。这次事件和第 2.4 节的上电冲击、第 4.2 节的相关性是同一类现象：恢复时的同步启动让负载高度相关。

封顶控制器本身的设计（采样、分层、优先级、振荡）属于 SRE-Control 的 CTL-17。对设施侧来说，封顶有两个前提要先核实：受保护设备的限值要按本篇第 2 章的降额后数值设置，不能按铭牌；控制器失效时要有不依赖它的保守预算，否则超额订阅就变成了单点。

## 第 5 章 · 典型故障与公开事故：不均衡负载、静默跳闸与失相

三份公开报告都发生在机柜 PDU 这一层，规模远小于 FAC-01、FAC-02 里的设施事故。前两份的机制相同：冗余在纸面上存在，一路的余量或状态在出事之前已经不在了；第三份报告没有说明主机为什么在一侧失相时掉线。下面每个案例只写报告原文明确写到的内容，推断会标明。

### 5.1 【公开事故】Monnit，2026-10-05：一路跳闸后，备用路同一位置的断路器也跳了

Monnit 状态页上的报告 [[9]](https://status.monnit.com/issues/6ac4148c2318dc6837e94928) 写道：10 月 5 日下午，主数据中心的服务离线。机柜里的 PDU 过载，跳开了其中一个断路器；负载转到备用电源路后，那条 PDU 上同一个断路器也跳了，网络设备因此失电。报告对原因的描述是：数据中心的电气系统负载不均，一个回路上的需求过多，这个回路过载断开，切断了把系统连到互联网的设备；设施有两条独立的供电路径，主路失效时由备用路接管，这一次两条路先后都过载了，冗余路径没能阻止停机。

时间线（山地时间）：15:05 与主数据中心的连接中断；15:57 与现场技术员确认网络设备无电且无法上电，开始切到备用数据中心；16:13 服务从备用数据中心恢复；16:50 自己的技术人员到达主数据中心，找到原因并恢复供电；17:05 主数据中心的服务器重新运行。处置包括核实数据安全、把电气负载调匀后再送电。改进项有两条：检查并均衡两个数据中心的电气负载；评估实时告警，在功率过高、尚未断开之前发出警告。

对本篇的意义：报告没有给出电流数值，也没有说明是哪一相或哪一个支路，以下判断只基于报告的文字。「一个回路上需求过多」对应第 1.3 节的不平衡，「备用路上同一个断路器也跳」对应第 3.4 节：一路失电后，同一组负载全部压到另一路对应的回路上，如果这组负载在常态下已经超过单侧回路的 50%（北美 80% 规则下是 40%），另一路就接不住。从 15:05 中断到 16:13 服务恢复是 68 分钟，其中到 15:57 才与现场技术员确认网络设备失电并开始切换，用了 52 分钟，到 17:05 主站点恢复共 2 h 0 min。改进项里的「在断开之前告警」正是第 6 章 Runbook 的第一类检查。

### 5.2 【公开事故】Wikimedia eqsin，2018-10-14：A 路断路器静默跳开，两天后 B 路检修

Wikimedia 的事故报告 [[16]](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power) 记录了服务亚太地区的 eqsin 站点的一次中断。设施方提前一个多月通知了 A 路和 B 路两个计划检修窗口，都标为「影响服务」。10 月 12 日 14:16（UTC）A 路失电，监控发现，10 分钟后站点从 DNS 中摘除。13 日 03:07，A 路看起来已经恢复，站点被放回 DNS；当时不知道还有多条告警未清除，机柜 0603 上半部分（包括全部网络设备）的电并没有恢复。14 日 14:15 B 路按计划失电，站点全黑，亚太用户无法访问；14:16 摘除站点，14:26 大部分递归解析器的 DNS 缓存过期，大部分用户转由 ulsfo 站点服务。14:38 联系设施方报告双路失电，16:02 设施方开出工单，16:25 技术员告知已复位一个跳开的 A 路机柜内断路器，站点恢复。

报告的结论有四条：人工分拣检修通知容易出错；重新放回流量之前要先做一次监控健康检查，所有告警清除或能合理解释；eqsin 没有路由器和机柜冗余，一路供电再加一条 PDU 或一颗电源的故障就能让站点下线；eqsin 的 PDU 既没有设施方监控，也没有自己监控。对应的工单 [[17]](https://phabricator.wikimedia.org/T206861) 里，工程师回复说据他所知 PDU 是不可管理的型号，并猜测 PDU 的上半部分和下半部分接在不同的断路器上，这能解释为什么同一个机柜只有上半部分没电；断路器为什么跳开，报告和工单都没有说明。

对本篇的意义：这起事故里没有任何过载数字，失效的是可见性。从 13 日 03:07 放回流量算起，机柜上半部分实际只靠 B 路运行了 35 h 8 min；从 A 路失电到 B 路失电共 47 h 59 min，这段时间里没有任何系统把「机柜内某条支路的断路器状态」报出来。站点全黑 2 h 10 min，其中联系设施方到开出工单用了 84 分钟，工单到复位用了 23 分钟。按第 1 章的结构，一条 PDU 内部按支路或分段装多个断路器，只看 PDU 输入电压或机柜总功率看不出某一段已经断开；第 6 章的支路断路器状态检查就是针对这一点。

![A 路断路器跳开未被发现，B 路检修时站点全黑](assets/03-rack-power-budget/fig-09.svg)

### 5.3 【公开事故】Wikimedia eqiad，2019-01-15：PDU 一侧失去一相

三个月后，Wikimedia 的另一份报告 [[18]](https://wikitech.wikimedia.org/wiki/Incidents/20190115-PDU-fuses-blown) 记录了 eqiad 机房 A3 机柜的一次部分断电，报告标题是 PDU 熔断器熔断。时间线写道 18:24（UTC）A3 机柜 B 侧 PDU 失去至少一相的供电（报告注明当时尚不清楚）；附带的聊天记录显示，17:51 已有工程师转述现场「失去了一相」，当时只有不冗余的带外管理交换机掉线，18:17 起陆续出现服务器电源冗余告警，18:23 起有主机掉线。报告列出了掉线的 9 台主机，其中两台数据库代理导致多个内部服务受影响，处置是手工修改 DNS 把流量切到别的代理；机柜里其余主机报告失去双路供电。报告没有说明这几台主机为什么在 B 侧失相时掉线。

改进项里与本篇直接相关的有三条：PDU 导出的功率指标要进入监控系统；需要自己的文档，说明 PDU、相、熔断器额定和更换熔断器的方法；数据库代理要分散到不同机柜。按第 1.4 节，如果是 wye 接法的 PDU 失去一相，另外两相仍可供电，两相电流相等时中性线电流与相电流相同（报告没有给出这台 PDU 的接法和电流读数）；接在失电那一相上的设备是否掉电，取决于它的另一颗电源是否健康，这是 FAC-01 第 3.1 节的问题在相这一级的版本。

### 5.4 【示意】B 路检修，A 路一相过载

以下为按机制构造的示意场景，数字为算例。

一个 IEC 地区的机柜，A、B 两侧各一条 400/230 V、32 A 三相 wye PDU，单侧容量 22.17 kVA。机柜总负载 16.5 kW，按 PF = 1 计是单侧容量的 74.4%，低于常见的按总功率写的告警线。但上架时没有按相分配，三相分别带 7.5 kW、5.0 kW、4.0 kW。常态下两路均流，A 侧 L1 只有 16.2 A，是 32 A 的 51%。

B 路按计划检修，负载全部转到 A 侧：

```text
== 10. Illustrative rack (section 5.4): 400/230 V 3ph 32 A per side, B side under maintenance
  rack total 16.5 kW = 74.4% of one side 22.17 kVA
  normal per side, L1 = 16.2 A (51% of 32 A)
  phase currents on A alone: 32.5 A (101.5%), 21.7 A (67.7%), 17.3 A (54.1%)
  neutral on A alone: 13.5 A
  L1 vs ABB S200 32 A at 50 C (30.1 A): 108%
  L1 as multiple of In: 1.01; 1.13 In = 36.2 A at 30 C, ~31.8 A at 50 C (estimate)
  same 16.5 kW balanced on A alone: 23.8 A per phase (74%)
```

A 侧 L1 到 32.5 A，是额定的 101.5%，中性线 13.5 A。在 30 ℃ 标定条件下，这离 1.13 倍的 36.2 A 还有距离，断路器会一直合着。但这条 PDU 装在热通道里，检修当天热通道 50 ℃：按 ABB 目录的表，32 A 断路器在 50 ℃ 的最大工作电流是 30.1 A，L1 是它的 108%；按目录「每 10 K 约降 6%」做线性估算，50 ℃ 时的约定不脱扣电流降到约 31.8 A，L1 已经在它之上，断路器可能在一小时内的任何时刻跳开；如果改用同一目录的降额表（50 ℃ 时等效额定 30.1 A）推算，约定不脱扣电流约为 $`1.13 \times 30.1 = 34.0`$ A，L1 还在它之下。两种估算结论相反，能确定的只是 L1 已经超过目录允许的最大工作电流。跳开以后，如果 L1 是单独一个单极断路器，机柜三分之一的插座失电；如果 PDU 输入用的是三极断路器，三极一起断开，A 侧整条 PDU 失电。两种情况下 B 路都还在检修。

同样 16.5 kW 如果三相均分，A 侧单独运行时每相 23.8 A，是额定的 74%。问题出在相的分配，与机柜总功率无关；检修前的检查如果只看「A 侧总功率低于单侧容量」，会得出可以检修的结论。

## 第 6 章 · Runbook：机柜配电与功率预算的检查项

下面的检查项按「上架前、日常巡检、单路检修前、告警时」的顺序排列。阈值来自本篇第 1–4 章，可用 `python3 calc/03.py` 复算；北美与 IEC 地区分别标出。

- [ ] **按相看负载，不只看总功率**：从机柜 PDU 读每一相（wye）或每根相线（delta）的电流。最重一相超过最轻一相 20% 以上时（本篇建议阈值），在下一次上架或检修前调相；delta PDU 用第 1.3 节的公式算线电流，不用支路电流代替。
- [ ] **两侧之和与持续降额**：对每个 2N 机柜，取 A、B 两侧同一相的电流之和，与单侧该相的持续电流比较。北美按断路器额定的 80%（30 A 回路为 24 A），IEC 地区按第 2.2 节的温度降额后数值；超过 100% 则任一路失电都会让这一相过载，列入整改。常态每侧单相超过额定的 40%（北美）时同样标记。
- [ ] **支路断路器状态**：支持 Redfish 的机柜 PDU 读 `/redfish/v1/PowerEquipment/RackPDUs/{id}/Branches/{id}` 的 `BreakerState`，取值为 `Normal`、`Tripped`、`Off` [[19]](https://github.com/DMTF/Redfish-Publications/blob/main/json-schema/Circuit.v1_10_0.json)；不支持的用厂商 SNMP MIB。任何 `Tripped` 立即告警，不等待功率阈值；不可管理的 PDU 记为盲区，在单路检修前人工核对每个支路。
- [ ] **中性线电流**：wye PDU 读 `PolyPhaseCurrentAmps.Neutral`（Redfish Circuit 模型同时提供 `Line1`–`Line3`）。中性线电流超过最大相电流的 50% 时（建议阈值）检查相平衡；接近相电流时检查是否失去一相。
- [ ] **额定值以降额后为准**：核对 PDU 和上游 RPP 的告警阈值是否按 `RatedCurrentAmps`（Redfish 定义为已按安全规范降额后的额定电流）或按本篇第 2 章的降额值设置。按铭牌额定设置的阈值，在北美要下调到 80%。
- [ ] **热通道温度与断路器类型**：记录机柜 PDU 所在位置的排风温度和 PDU 内部断路器类型。热磁式断路器所在位置温度超过 40 ℃ 时，按厂商降额表重算可用电流；ASHRAE 白皮书提到部分热磁式断路器额定只到 40 ℃，选型时优先选不受温度影响的液压电磁式。
- [ ] **上电时序**：可开关 PDU 确认已启用插座上电延时，整柜断电恢复时不同时接通；无开关 PDU 的机柜，恢复送电时按 HP 建议分批合闸。复位跳开的断路器前，先确认引起跳闸的负载已经移走或已经调相，避免复位后立即再跳。
- [ ] **功率预算按实测峰值，不按铭牌**：新机型上架前，用压力测试测出单机峰值，不用铭牌值。第 3.1 节的两个公开例子里，Google 那台服务器的实测峰值是铭牌的 57.9%，HP 的 DL360 部署实测的是平均功率，为铭牌的 65.8%（平均值不能直接当峰值用）；预算按实测峰值乘机柜台数，再按第 3.4 节的 2N 规则和相平衡打折。
- [ ] **超额订阅比例有依据**：超额订阅的比例来自同一层级实测功率分布的峰值（例如过去 6 个月的 99.9 分位或最大值），按服务混合程度分组。单一服务占满一个机柜或一个 RPP 时，按第 4.2 节的思路假设相关性高，不做或少做超额订阅。
- [ ] **封顶控制器的限值与反应时间**：核对封顶控制器保护的每一层设备的限值是否为降额后数值；从功率越限到功率压回的端到端时间要短于该层断路器在对应过载幅度下的跳闸时间（第 2.3 节的量级是 RPP 40% 约 60 秒、MSB 5% 约 2 分钟）。控制器失联时的默认行为写进文档。
- [ ] **单路检修前的检查单**：检修前一天，把检修路上的每个机柜按「另一侧单独运行时每相电流」重算一遍，任何一相超过降额后的持续电流就先调相或迁移负载；同时确认另一侧所有服务器的 PSU 健康（FAC-01 第 6 章）。检修窗口结束、放回流量前，确认所有支路断路器为 `Normal`、所有电源冗余告警已清除。
- [ ] **跳闸后的处置顺序**：支路跳闸告警时，先确认对侧同一组负载所在回路的电流，超过降额后持续电流的 80% 时（建议阈值）立即对这组负载降载或封顶，防止对侧再跳；再查跳闸原因（过载、失相、设备短路），最后才复位。Monnit 2026 年的事故里，备用路上同一个断路器就是在负载转移后跳开的。

## 延伸阅读

- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：本篇第 3.4 节的「两侧之和」规则、PSU 健康检查与分布式冗余的负载上限。
- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：第 4.3 节 Flex 依赖的 UPS 过载容忍时间与柴发接力。
- 📎 [FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径](./05-air-cooling-airflow.md)：第 2.2 节热通道温度的来源，以及送回风温度怎样随负载变化。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：一条 PDU 回路、一台 RPP、一台 SB 分别对应多大的故障域。
- 📎 [FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)：机柜功率升到几十 kW 以后，三相 PDU、母线和电源架的选型变化。
- 📎 [CTL-17｜算力与流量护栏｜功率封顶控制环：机柜与机房超额订阅、封顶时延与优先级降频](https://zyaochen.github.io/sre-control/17-power-capping-control/)：第 4.4 节封顶控制器的采样、分层与优先级设计。
- 📎 [CTL-18｜算力与流量护栏｜GPU 功耗墙与热降频：功率上限、时钟调节与同步训练中的慢节点放大](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)：GPU 机柜里功率上限在芯片侧怎样落实。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：第 4.2 节的相关性在软件故障域中的对应。
- 📎 [SRE-10｜地基｜容量与过载：排队论、利用率与压测](https://zyaochen.github.io/sre-runbook/10-capacity-overload/)：利用率与余量在服务容量层面的算法，可与第 3、4 章的功率预算对照。

## 参考文献

[1] Legrand (Server Technology, Raritan). The iPDU Handbook: A Definitive Guide to Intelligent Rack Power Distribution, Third Edition (n.d.) [https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)

[2] Rob Dinh. An introduction to three-phase power and PDUs (Cloudflare Blog, 2020) [https://blog.cloudflare.com/an-introduction-to-three-phase-power-and-pdus/](https://blog.cloudflare.com/an-introduction-to-three-phase-power-and-pdus/)

[3] Thomas A. Domitrovich. 100% vs 80%: Choosing the right OCPD solution (IAEI Magazine, 2016) [https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/)

[4] ABB. Electrical installation solutions for buildings, technical details: Miniature circuit breakers (2019) [https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)

[5] ASHRAE TC 9.9. Data Center Power Equipment Thermal Guidelines and Best Practices (2016) [https://www.ashrae.org/file%20library/technical%20resources/bookstore/ashrae_tc0909_power_white_paper_22_june_2016_revised.pdf](https://www.ashrae.org/file%20library/technical%20resources/bookstore/ashrae_tc0909_power_white_paper_22_june_2016_revised.pdf)

[6] Qiang Wu, Qingyuan Deng, Lakshmi Ganesh, Chang-Hong Hsu, Yun Jin, Sanjeev Kumar, Bin Li, Justin Meza, Yee Jiun Song. Dynamo: Facebook's Data Center-Wide Power Management System, ISCA (2016) [https://doi.org/10.1109/ISCA.2016.48](https://doi.org/10.1109/ISCA.2016.48)

[7] Xiaobo Fan, Wolf-Dietrich Weber, Luiz André Barroso. Power Provisioning for a Warehouse-sized Computer, ISCA (2007) [https://doi.org/10.1145/1250662.1250665](https://doi.org/10.1145/1250662.1250665)

[8] Chaojie Zhang, Alok Gautam Kumbhare, Ioannis Manousakis, et al. Flex: High-Availability Datacenters With Zero Reserved Power, ISCA (2021) [https://doi.org/10.1109/ISCA52012.2021.00033](https://doi.org/10.1109/ISCA52012.2021.00033)

[9] Monnit. Service Outage: October 5, 2026 (Monnit Status Page, 2026) [https://status.monnit.com/issues/6ac4148c2318dc6837e94928](https://status.monnit.com/issues/6ac4148c2318dc6837e94928)

[10] Henry Hsu. How to Calculate Current on a 3-phase, 208V Rack PDU (Power Strip) (Raritan Blog, 2011) [https://www.raritan.com/blog/detail/how-to-calculate-current-on-a-3-phase-208v-rack-pdu-power-strip](https://www.raritan.com/blog/detail/how-to-calculate-current-on-a-3-phase-208v-rack-pdu-power-strip)

[11] Vertiv. Considerations for a Highly Available Intelligent Rack Power Distribution Unit, white paper (2016) [https://www.vertiv.com/globalassets/documents/white-papers/white-paper-rack-pdu-en_7014_0.pdf](https://www.vertiv.com/globalassets/documents/white-papers/white-paper-rack-pdu-en_7014_0.pdf)

[12] Neil Rasmussen. Hazards of Harmonics and Neutral Overloads, White Paper 26 Rev 1 (Schneider Electric, n.d.) [https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN](https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN)

[13] Shaohong Li, Xi Wang, Xiao Zhang, Vasileios Kontorinis, Sreekumar Kodakara, David Lo, Parthasarathy Ranganathan. Thunderbolt: Throughput-Optimized, Quality-of-Service-Aware Power Capping at Scale, OSDI (2020) [https://www.usenix.org/conference/osdi20/presentation/li-shaohong](https://www.usenix.org/conference/osdi20/presentation/li-shaohong)

[14] Hewlett-Packard. Powering the data center efficiently: best practices, technology brief TC040401BP (2004) [https://h10032.www1.hp.com/ctg/Manual/c00099859.pdf](https://h10032.www1.hp.com/ctg/Manual/c00099859.pdf)

[15] Vertiv. Limit Inrush Current and Manage Device Power-On Dependencies on GU2 Switched rPDUs, application brief (2025) [https://www.vertiv.com/495974/globalassets/products/critical-power/power-distribution/limit-inrush-current--manage-device-power-on-dependencies-on-gu2-switched-rpdus-.pdf](https://www.vertiv.com/495974/globalassets/products/critical-power/power-distribution/limit-inrush-current--manage-device-power-on-dependencies-on-gu2-switched-rpdus-.pdf)

[16] Wikimedia Foundation. Incidents/2018-10-15 eqsin-power (Wikitech, 2018) [https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)

[17] Wikimedia Foundation. T206861 Power incident in eqsin (Phabricator, 2018) [https://phabricator.wikimedia.org/T206861](https://phabricator.wikimedia.org/T206861)

[18] Wikimedia Foundation. Incidents/20190115-PDU-fuses-blown (Wikitech, 2019) [https://wikitech.wikimedia.org/wiki/Incidents/20190115-PDU-fuses-blown](https://wikitech.wikimedia.org/wiki/Incidents/20190115-PDU-fuses-blown)

[19] DMTF. Redfish Circuit schema v1.10.0, Redfish-Publications (2026) [https://github.com/DMTF/Redfish-Publications/blob/main/json-schema/Circuit.v1_10_0.json](https://github.com/DMTF/Redfish-Publications/blob/main/json-schema/Circuit.v1_10_0.json)

---

上一篇：[FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md) · [目录](./README.md) · 下一篇：[FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)
