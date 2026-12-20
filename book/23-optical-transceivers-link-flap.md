# FAC-23｜AI 设施｜大规模光模块（400G/800G）失效、DOM 遥测预警与静默链路抖动治理

> 万卡 GPU 同步预训练集群将可插拔光模块推到了高频物理耗材的位置。一个 16,384 卡三层 800G Clos 集群需要 81,920 只 OSFP/QSFP-DD 光模块，单只含 DSP 功耗 14–16 W，仅光模块前脸热负荷即达 1.23 MW（PUE 1.25 下合设施电力 1.54 MW）；即使年失效率稳在 1.5%，全群平均每 7.13 小时也会坏掉一只模块。更隐蔽的杀手是 KP4 RS(544, 514) 前向纠错的悬崖效应：一粒端面灰尘带来 1.20 dB 额外衰减，就能把 Pre-FEC BER 从规范上限 2.4e-4 推到 1.0e-3，令 400G 未纠错码字速率在 4 倍误码漂移内暴涨八个量级（从 6.37e-5 /s 跳至 11,960 /s），在端口维持物理 UP 的静默灰故障状态下借 RoCEv2 重传把 16,384 卡步时从 500 ms 拖慢至 900 ms，单条脏光纤即可蒸发 44.44% 集群算力（等价白费 7,282 张 GPU）。
>
> 本篇承接 [FAC-05](./05-air-cooling-airflow.md)、[FAC-13](./13-hardware-failure-rates.md)、[FAC-14](./14-burn-in-acceptance.md)、[FAC-15](./15-repair-rma-spares.md)、[FAC-17](./17-gpu-rack-power-density.md) 与 [FAC-18](./18-gpu-fleet-hardware-failures.md)，依次拆解 400G/800G 封装与失效率算术、DOM/CMIS 遥测退化与 3.0 dB 链路预算、KP4 FEC 纠错悬崖与同步集合通信木桶放大、备件池水位与预测性换件 TCO 盈亏红线、公开文献实证，以及 12 项现场排障与预防 Runbook 清单。全文算例均由 `calc/23.py` 复算，公开资料核对于 2026 年 12 月。

## 核心结论

- **万卡规模把低失效率光模块放大为小时级中断源，800G DSP 热负荷成为机柜前脸散热瓶颈**。Alibaba HPN 实测 NIC-ToR 光链路月失效率为 0.057%（年化 0.684%，约 780.8 FIT）[[2]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)，Meta Llama 3 405B 在 16,384 张 H100 上 54 天录得 35 次 `Network Switch/Cable` 中断（MTBI 37.03 h）[[1]](https://arxiv.org/abs/2407.21783)。【示意】16,384 卡全 800G 三层 Clos（81,920 只模块）在 64 口交换机前脸集中 960 W 功耗，1.5% AFR 对应日均 3.37 只失效（MTBI 7.13 h），扩至 65,536 卡（327,680 只）后 MTBI 缩至 1.78 h；演进至 6 W LPO 可为万卡集群节省 737.28 kW IT 电力（PUE 1.25 下合 921.6 kW），但排障边界与主机 SerDes 强耦合 [[15]](https://www.lpo-msa.org/)。
- **壳温热回流与端面污染主导光模块过早退化，单看静态 MSA 告警必然漏报**。按 NIST Arrhenius 模型与半导体激光器实证 0.7 eV 活化能复算 [[16]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)，壳温相对 45 ℃ 基准升至 70 ℃ 商用上限时老化加速 6.42×（寿命余 15.6%），盲板缺失引发热回流推至 80 ℃ 时更达 12.56×（寿命余 8.0%）。IEEE 802.3bs/df 规定 500 m 单模 DR4/DR8 最大信道插损仅 3.0 dB [[7]](https://standards.ieee.org/ieee/802.3bs/6169/) [[9]](https://standards.ieee.org/ieee/802.3df/11107/)，洁净基线（1.70 dB）只剩 1.30 dB 余量，单处端面脏污（+1.20 dB）加宏弯（+0.80 dB）即以 3.70 dB 击穿预算。
- **KP4 RS(544, 514) 呈垂直纠错悬崖，静默灰故障对算力的杀伤远超硬断链**。RS(544, 514) 每码字最多纠正 15 个 10-bit 符号错 [[7]](https://standards.ieee.org/ieee/802.3bs/6169/)：Pre-FEC BER 在规范线 2.4e-4 时，未纠错概率仅 8.15e-13（400G 约 6.37e-5 /s）；仅恶化 4.17 倍至 1.0e-3，未纠错速率便暴涨至 11,960 /s。【示意】在 16,384 卡同步 AllReduce 中，单条轨因 RoCEv2 重传降速 5× 会将步时由 500 ms 拖长至 900 ms（+80.0%），吃掉全群 44.44% 算力；单次硬闪断触发 15 分钟检查点回滚亦造成 17.5 分钟停算损失，一条日闪 6 次的柠檬链路即烧掉 7.29% 机时。
- **同步训练与无状态业务的预测性换件盈亏精确率相差一个量级，平衡多信号策略可年省 69.3%**。【示意】万卡训练单次非计划换件含 17.5 分钟停算损失达 10,477 美元，是窗口期预防换件（840 美元）的 12.47 倍，盈亏平衡精确率低至 8.02%；无状态 ECMP 业务无作业回滚代价（1,020 美元），盈亏精确率高达 82.35%。在 81,920 只模块算例中，「DOM 斜率 + Pre-FEC BER > 1e-4」联合预警（召回 80%、精确 60%）可将年化总成本由 1,288 万美元降至 395 万美元（省 69.30%）；激进单静态阈值（精确 15%）年误换 6,267 只好模块，成本反弹至 748 万美元且以日均 20.54 次拔插击穿驻场人力。
- **备件须按不可互换 SKU 分池核算，现场严守「先查双端 DOM 与清洁端面，再 A/B 换件」**。Microsoft 对 350,000 条光链路的实证表明，端面脏污与弯折占主导，缺光功率定位时单次抢修仅约 50% 一次修好 [[3]](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)。【示意】81,920 只模块（1.5% AFR、30 天周转）统一池需 125 只备件，拆为 4 类 SKU 孤岛池（联合 99%）需 160 只（+28.0%），3× 批次浪涌需 344 只（0.420%）。

落回全书四维框架：热余量维将 [FAC-05](./05-air-cooling-airflow.md) 回流与 [FAC-17](./17-gpu-rack-power-density.md) 液风混柜推进到 15 W 光模块前脸散热；硬件可靠性维将 [FAC-13](./13-hardware-failure-rates.md)、[FAC-14](./14-burn-in-acceptance.md) 与 [FAC-18](./18-gpu-fleet-hardware-failures.md) 细化至激光器与硅光机理；物理故障域维揭示单条轨光纤经同步屏障的全局放大；维修维扩展 [FAC-15](./15-repair-rma-spares.md) 至多 SKU 分池与预测性 TCO。网络层 RoCEv2 与包喷洒见 [NET-20](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)，检查点周期优化见 [CTL-19](https://zyaochen.github.io/sre-control/19-training-job-control/)。

![400G/800G 光链路失效沿光器件到集合通信逐层放大](assets/23-optical-transceivers-link-flap/fig-01.svg)

| 章节 | 回答的设施与运维问题 | 核心机制与算术模型 | 现场关键观测数据源 |
|---|---|---|---|
| 第 1 章 · 封装、热墙与失效率 | 万卡集群有多少光模块、发多少热、多久坏一只？ | `calc/23.py` Model 1：81,920 模块、960 W/机、MTBI 7.13 h、LPO 省 921.6 kW | 资产 SKU 清单、端口温度 |
| 第 2 章 · DOM 退化与链路预算 | 壳温与脏污如何定量吃光寿命和光功率余量？ | `calc/23.py` Model 2：Arrhenius 70 ℃ 6.42× / 80 ℃ 12.56×、3.0 dB 插损 | `ethtool -m`、SONiC DOM、CMIS |
| 第 3 章 · FEC 悬崖与木桶放大 | 为何端口 UP，AllReduce 步时却暴涨 80%？ | `calc/23.py` Model 3：RS(544,514) 尾概率、11,960 UCW/s、17.5 min 硬闪断 | `ethtool --show-fec`、`mlxlink` |
| 第 4 章 · 备件、排空与 TCO | 备件配多少、何时预测换件、如何自动排空？ | `calc/23.py` Model 4：统一/4-SKU/3×浪涌池、8.02% vs 82.35% 精确率红线 | 备件看板、Drain 控制器、返工率 |
| 第 5–6 章 · 实证复盘与 Runbook | 头部集群踩过哪些坑？值班按哪 12 步收敛？ | Microsoft/Alibaba/Meta/Google/Imbue 实证与 12 项现场清单 | 12 项验收、清洁与隔离动作 |

---

## 第 1 章 · 400G/800G 光模块物理形态、功耗演进与万卡机群失效率

通用计算数据中心中，每台双路服务器仅配 1–2 个 25G/100G 端口，机柜内大量使用无源铜缆（DAC）直连 ToR，且 Clos 网络的 ECMP 天然掩蔽了单条光链路失效。万卡 AI 集群彻底改变了比例：每台 8 卡 GPU 服务器配备 8 张 400G/800G RDMA 计算网卡，跨机架 Scale-Out 全面光互联化，令高速可插拔光模块数量攀升至 GPU 数量的 3–5 倍 [[4]](https://dl.acm.org/doi/10.1145/3651890.3672233) [[6]](https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng)。

### 1.1 封装、调制与光电架构：OSFP/QSFP-DD、DR4/DR8/2xFR4 与 EML/硅光

400G/800G 可插拔光模块在机械封装、光学通道与光芯片材料三条轴上分化出截然不同的运维特征。

在机械与散热封装上，OSFP 与 QSFP-DD 均承载 8 条高速电通道（单通道 50G PAM4 构成 400G，100G PAM4 构成 800G，对应 IEEE 802.3bs/ck/df）[[7]](https://standards.ieee.org/ieee/802.3bs/6169/) [[8]](https://standards.ieee.org/ieee/802.3ck/7282/) [[9]](https://standards.ieee.org/ieee/802.3df/11107/)：
- **OSFP 封装**：壳体较宽，交换机侧集成一体化散热鳍片（Finned Top），服务器网卡侧采用平顶（Flat Top/RHS）配主板冷板或骑行散热片，散热裕量覆盖 15–20 W 以上，成为 800G InfiniBand 与 51.2 Tbps AI 交换机主力 [[13]](https://osfpmsa.org/specification.html)。
- **QSFP-DD 封装**：向下兼容 QSFP28/56 笼子，靠笼顶骑行散热片导热，常规热设计在 12–15 W，步入 800G 后对风道压差与热界面接触压力更为敏感 [[14]](http://www.qsfp-dd.com/specification/)。

在 500 m 至 2 km 单模光纤（SMF，1310 nm）传输规格上，主流分为并行单模与粗波分两类 [[7]](https://standards.ieee.org/ieee/802.3bs/6169/) [[9]](https://standards.ieee.org/ieee/802.3df/11107/)：
- **400GBASE-DR4 / 800GBASE-DR8（并行单模，500 m）**：分别采用 MPO-12（4 对光纤）与 MPO-16 或双 MPO-12（8 对光纤），免去光合分波器且支持交换机 1 分 2 拆分为双 400G（2×DR4），机房白空间成本最低；代价是 MPO 多芯端面面积大，任一纤芯脏污即引发单通道误码。
- **400GBASE-FR4 / 800G 2×FR4（CWDM，2 km）**：将 4 个 100G 波长复用进一对双工 LC 光纤（800G 用双 LC/CS），大幅节省跨厅主干纤芯，但增加波分器件插损与多波长温漂控制成本。

在核心光芯片上，EML（基于 InP 化合物半导体）与硅光（SiPh）各具失效画像 [[21]](https://ieeexplore.ieee.org/document/10035969)：
- **EML 路线**：每通道一颗独立激光器加电吸收调制器，调制带宽高、发射功率充裕，但 800G 需 8 颗 InP 芯片，受晶圆产能制约，每颗激光器有独立阈值电流老化轨迹。
- **硅光（SiPh）路线**：将调制器与波导集成于 CMOS 硅晶圆，以 1–2 颗大功率连续波（CW）激光器分束驱动多通道，具备量产成本优势；但耦合损耗偏高使 CW 激光器驱动电流更大，且硅调制器偏置点对模块内部温度梯度高度敏感，温控失常会直接令消光比崩塌。

### 1.2 DSP 14–16 W 热墙与 LRO/LPO 演进：单机 960 W 与万卡 1.54 MW 算术（【示意】）

单通道 100G PAM4（53.125 GBaud）的高频趋肤损耗会在几英寸 PCB 走线内压扁四电平眼图。标准 400G/800G 模块内置 7 nm/5 nm DSP 芯片执行时钟数据恢复（CDR）与均衡整形，换来了跨厂商互操作性（通过 IEEE 802.3ck 100GAUI-1 C2M 电接口解耦）[[8]](https://standards.ieee.org/ieee/802.3ck/7282/) [[21]](https://ieeexplore.ieee.org/document/10035969)，却让单只 800G 模块功耗跃升至 14–16 W（DSP 自身占约一半）。即便 GPU 服务器改用冷板液冷（见 [FAC-17](./17-gpu-rack-power-density.md)），64 口 51.2 Tbps 交换机前脸仍密集挤着 960 W 纯风冷热源。

为突破热墙，行业推进了 LRO（半重定时，仅保留发射端 DSP）与 LPO（线性直驱，彻底去掉模块内 DSP，依赖主机与交换机 ASIC SerDes 直驱均衡）[[15]](https://www.lpo-msa.org/)。在 `calc/23.py` Model 1 中构造【示意】16,384 卡三层 Clos（Host-Leaf 1:1、Leaf-Spine 1:1、Spine-Core 1:2，共 40,960 条光链路）：采用 400G/GPU + 交换机侧 2×400G 拆分时需 49,152 只物理模块（3.0 只/GPU）；升级为全 800G/GPU 织网则需 81,920 只 800G 模块（5.0 只/GPU），扩至 65,536 卡达 327,680 只。以 81,920 只模块与 64 口交换机为基准，四类路线功耗对照见下表与图 2：

| 光模块技术路线（【示意】81,920 模块基准） | 单模块功耗 | 64 口交换机光功耗 | 万卡 IT 功耗 | PUE 1.25 设施电力 | 核心工程取舍 |
|---|---|---|---|---|---|
| 400G DR4（全 DSP） | 10.0 W | 640.0 W | 819.20 kW | 1,024.00 kW | 成熟可靠，但单口带宽减半 |
| 800G DR8 / 2×FR4（全 DSP） | 15.0 W | 960.0 W | 1,228.80 kW | 1,536.00 kW | 互操作与眼图最优，前脸热压最高 |
| 800G LRO（半重定时） | 10.0 W | 640.0 W | 819.20 kW | 1,024.00 kW | 降耗 33.3%，保留发射端隔离 |
| 800G LPO（线性直驱） | 6.0 W | 384.0 W | 491.52 kW | 614.40 kW | 降耗 60.0%（省设施 921.60 kW），排障边界耦合 |

![800G 封装与 DSP 演进在功耗、热控和互操作间取舍](assets/23-optical-transceivers-link-flap/fig-02.svg)

LPO 在万卡规模可直接省出 737.28 kW IT 功率与 921.60 kW 设施电力，并显著压低前脸温升；但去掉 DSP 后电光噪声不再分段截断，须严格锁定「交换机 × 网卡 × 模块」认证组合，且丧失了模块内部电侧/光侧环回定界能力，当前多先用于同厂短距 Host–Leaf 链路，跨层主干仍以全 DSP 或 LRO 为主 [[15]](https://www.lpo-msa.org/) [[21]](https://ieeexplore.ieee.org/document/10035969)。

### 1.3 万卡机群真实失效率对账与 MTBI 坍缩：从 780 FIT 到 1.78 小时

按 [FAC-13](./13-hardware-failure-rates.md) 口径，年化失效率（AFR）与每十亿小时失效次数（FIT）满足：

$$\text{FIT} = \frac{\text{AFR} \times 10^{9}}{8760}$$

公开万卡集群实测给出了基准锚点：Alibaba HPN（ACM SIGCOMM 2024）录得 NIC-ToR 光链路月失效率 0.057%（年化 0.684%，约 780.8 FIT/链路），全网日均 5,000–60,000 次端口闪断 [[2]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)；Meta Llama 3 405B（16,384 张 H100，54 天 419 次意外中断）中 `Network Switch/Cable` 占 35 次（8.4%，加 7 次 NIC 共 10.0%），仅交换机与线缆项即对应 MTBI 37.03 h [[1]](https://arxiv.org/abs/2407.21783)；Meta 24,576 卡 RoCE 论文同样确认可插拔光模块与跳线是首要物理维护源 [[4]](https://dl.acm.org/doi/10.1145/3651890.3672233)。

当单模块 AFR 乘以机群总数 $`N`$，机群级光模块平均失效间隔为：

$$\text{MTBI}_{\text{fleet}} = \frac{8760}{N \times \text{AFR}}$$

下表用 `calc/23.py` Model 1 复算三种机群规模与三档【示意】AFR 区间（成熟 400G 取 0.5% / 570.8 FIT，稳态 800G 取 1.5% / 1,712.3 FIT，早期或受热压 800G 取 3.0% / 3,424.7 FIT）：

| 机群规模与模块总数（【示意】） | 成熟 400G（0.5% AFR） | 稳态 800G（1.5% AFR） | 受压/早期 800G（3.0% AFR） |
|---|---|---|---|
| 16,384 卡 2×400G 拆分（49,152 只） | 245.8 只/年（0.67/天） · MTBI 35.64 h | 737.3 只/年（2.02/天） · MTBI 11.88 h | 1,474.6 只/年（4.04/天） · MTBI 5.94 h |
| 16,384 卡全 800G 织网（81,920 只） | 409.6 只/年（1.12/天） · MTBI 21.39 h | 1,228.8 只/年（3.37/天） · MTBI 7.13 h | 2,457.6 只/年（6.73/天） · MTBI 3.56 h |
| 65,536 卡全 800G 织网（327,680 只） | 1,638.4 只/年（4.49/天） · MTBI 5.35 h | 4,915.2 只/年（13.47/天） · MTBI 1.78 h | 9,830.4 只/年（26.93/天） · MTBI 0.89 h |

表中 49,152 只成熟 400G 的 MTBI（35.64 h）与 Llama 3 `Network Switch/Cable` 合并口径实测的 37.03 h 处于同一量级（原表将交换机与光缆/模块合并统计，此处作量级交叉校验）。推进至 65,536 卡（327,680 只模块）后，即使维持 1.5% 健康 AFR，全群每天也要坏 13.47 只模块（每 1.78 小时一只）；一旦受热回流推至 3.0%，不到 54 分钟（0.89 h）便掉一只。运行 `calc/23.py --selftest` 可验证全文四组模型的全部数字：

```bash
$ python3 calc/23.py --selftest
SELFTEST PASS: all 4 FAC-23 models verified.
```

---

## 第 2 章 · DOM/DDM 遥测物理退化模型：热漂移、偏置电流与 3.0 dB 链路预算

除键合线断裂或静电击穿外，光模块大多经历数小时至数周的渐进物理退化，并在数字光监控（DOM/DDM）寄存器中留下可量化的漂移曲线。

### 2.1 CMIS 5.x 与 SFF-8636/8472 寄存器体系：为什么只看静态红线会漏报

可插拔模块经 I2C 管理接口向主机暴露传感器读数：10G/25G SFP 与 100G QSFP28 遵循 SNIA SFF-8472 与 SFF-8636 [[11]](https://www.snia.org/technology-communities/sff/specifications) [[12]](https://members.snia.org/document/dl/25916)，400G/800G 8 通道模块统一采用 OIF CMIS 5.x 分页映射 [[10]](https://www.oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf)：
- **Lower Memory（00h:00–7Fh）**：承载模块状态机、外壳温度（1/256 ℃ 分辨率）、供电电压 Vcc（100 μV）与模块级告警锁存位。
- **Page 02h**：存放出厂写入的 High/Low Alarm 与 Warning 静态阈值。
- **Page 11h（多 Bank 逐通道监控）**：记录每条通道的实时发射偏置电流 Tx Bias（2 μA × Page 01h 乘数因子）、发射光功率 Tx Power（0.1 μW）、接收光功率 Rx Power（0.1 μW）以及 `TxLOS`/`RxLOS`/`TxLOL`/`RxLOL` 锁存标志；支持 VDM（Page 20h–2Fh）的模块还可直接暴露 DSP 测得的逐通道 Pre-FEC BER 与信噪比 [[10]](https://www.oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf)。

生产中常见「零 DOM 告警却反复丢包」的根源有三点：
1. **厂商 Page 02h 静态低告警过宽**：Rx Power Low Alarm 常设在 `-9.0` 至 `-11.0 dBm`，而 100G-PAM4 接收端在 `-6.0 dBm` 左右就已逼近 KP4 FEC 悬崖，等静态告警响起时作业早已超时。
2. **忽略相对基线斜率与同模块通道偏度**：DR4/DR8 的 4–8 条通道共走一根 MPO 跳线，正常通道间 Rx 差异 `< 1.5 dB`；若单芯脏污令某通道骤降 2.5 dB，虽绝对功率仍高于静态红线，通道偏度已铁证如山。
3. **I2C 高频轮询触发模块 MCU 锁死**：按 1 s 频率翻读多张 CMIS 扩展页极易把低算力 MCU 拖入 I2C 时钟拉伸超时，引发 DOM 归零甚至端口复位。生产应将 DOM I2C 轮询控制在 15–60 s，而把秒级监控交给交换机/网卡 ASIC 本地的 FEC 与 CRC 寄存器 [[18]](https://github.com/sonic-net/sonic-utilities/blob/master/doc/Command-Reference.md)。

### 2.2 壳温 Arrhenius 加速老化与激光器偏置电流退化（【示意】）

激光器晶格暗线缺陷生长与封装焊点蠕变属热激活过程，遵循 NIST 8.1.5.1 Arrhenius 模型（与 [FAC-14](./14-burn-in-acceptance.md) 及 `tools/arith.py arrhenius` 一致）[[16]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)：

$$AF(T_{\text{base}}, T_{\text{case}}) = \exp\left[\frac{E_a}{k_B} \left(\frac{1}{T_{\text{base}} + 273.16} - \frac{1}{T_{\text{case}} + 273.16}\right)\right]$$

其中 $`1/k_B \approx 11605\ \text{K/eV}`$，按半导体激光器退化实证文献，激光器磨损失效取 $`E_a = 0.7\ \text{eV}`$，硅光与焊点疲劳保守灵敏度取 $`E_a = 0.5\ \text{eV}`$（注：Telcordia GR-468 Issue 2 表 3-1 在缺乏实测数据时对激光器规定保守默认值 0.4 eV、对光电探测器取 0.7 eV；采用更高活化能须经多温度加速老化标定）。商用光模块 MSA 额定壳温上限为 70 ℃ [[13]](https://osfpmsa.org/specification.html) [[14]](http://www.qsfp-dd.com/specification/)。以散热良好的 45 ℃ 壳温为 1.00× 基准（【示意】基准 AFR 1.00%），`calc/23.py` Model 2 复算 45–80 ℃ 加速倍数如下表与图 3：

| 外壳温度 $`T_{\text{case}}`$ | 保守加速（$`E_a=0.5\ \text{eV}`$） | 激光器加速（$`E_a=0.7\ \text{eV}`$） | 折算有效 AFR（【示意】） | 相对寿命（0.7 eV） | 对应机房工况 |
|---|---|---|---|---|---|
| 45 ℃ | 1.00× | 1.00× | 1.00% | 100.0% | 强冷风道、盲板齐全 |
| 55 ℃ | 1.74× | 2.18× | 2.18% | 45.9% | 常规 400G/800G 稳态 |
| 65 ℃ | 2.94× | 4.53× | 4.53% | 22.1% | 高进风温，逼近预警线 |
| 70 ℃ | 3.78× | 6.42× | 6.42% | 15.6% | 商用 MSA 规格红线 |
| 75 ℃ | 4.81× | 9.03× | 9.03% | 11.1% | 空 U 漏风热回流 |
| 80 ℃ | 6.09× | 12.56× | 12.56% | 8.0% | 严重回流或风扇异常 |

![光模块壳温每升 10 ℃ 会令激光器老化提速逾一倍](assets/23-optical-transceivers-link-flap/fig-03.svg)

70 ℃ 是模块能短时维持指标的上限，绝非长期运行点：65 ℃ 时老化已加速 4.53×（静态过温告警尚未触发），冲至 80 ℃ 更飙至 12.56×，使原本 5 年寿命的批次在半年内集中爆发失效。因此大型 AI 集群应将 800G 稳态壳温压在 `< 60 ℃`（65 ℃ 预警、70 ℃ 清零）。

在电流维度，激光器斜率效率随老化下降后，模块内部自动功率控制（APC）闭环会不断推高注入电流以维持 Tx Power 恒定，因此 Tx Bias 总比 Tx Power 更早暴露退化。参照 Telcordia GR-468 以偏置电流漂移 +50% 判定寿终（EOL），【示意】对标称 45.0 mA 的通道设三级门槛：+15%（51.75 mA）入观察表核查槽位温度；+30%（58.50 mA）触发维护窗预测性换件；+50%（67.50 mA）逼近驱动电流上限，随时发生 APC 触顶与 Tx Power 断崖跌落。

### 2.3 IEEE 802.3bs/df 3.0 dB 光链路预算：端面污染与理线宏弯如何瞬间吞掉余量

IEEE Std 802.3bs（400GBASE-DR4）与 802.3df（800GBASE-DR8）将 500 m 单模光纤的最大信道插入损耗限定在 3.0 dB（恰好衰减掉一半光功率）[[7]](https://standards.ieee.org/ieee/802.3bs/6169/) [[9]](https://standards.ieee.org/ieee/802.3df/11107/)。按 `calc/23.py` Model 2 拆解标准 500 m 机房链路（【示意】）：500 m G.652 光纤（0.40 dB/km）仅占 0.20 dB，经 4 对 MPO/LC 配线架连接器（0.35 dB/对）占 1.40 dB，熔接杂项 0.10 dB，洁净基线总插损 1.70 dB，距 3.00 dB 上限只剩 +1.30 dB 全部余量（图 4）：

| 500 m 400G/800G-DR 链路工况（【示意】） | 总损耗 / 有效惩罚 | 规范上限 | 剩余余量 | 链路运行状态 |
|---|---|---|---|---|
| 洁净基线（500 m 光纤 + 4 对连接器） | 1.70 dB | 3.00 dB | +1.30 dB | 健康，Pre-FEC BER 处于 1e-6–1e-5 |
| 基线 + 单端面污染（+1.20 dB） | 2.90 dB | 3.00 dB | +0.10 dB | 悬崖边缘，微温漂即发误码 |
| 基线 + 端面污染 + 理线宏弯（+0.80 dB） | 3.70 dB | 3.00 dB | -0.70 dB | 越界失守，爆发 Post-FEC 静默丢帧 |
| 基线 + 端面污染 + Tx 老化（+1.00 dB） | 3.90 dB | 3.00 dB | -0.90 dB | 越界失守，伴随间歇 LOS 与硬闪断 |

![一次端面脏污加弯折就足以击穿 3.0 dB 链路预算](assets/23-optical-transceivers-link-flap/fig-04.svg)

单模纤芯直径仅 9 μm，肉眼不可见的 5 μm 机房灰尘或指腹油脂就能遮挡半数以上通光截面、叠加 1.0–2.5 dB 衰减，并经拔插把污渍交叉压印到新备件光口 [[17]](https://webstore.iec.ch/en/publication/64254)。同样高发的是理线拐角或柜门挤压导致的宏弯（弯曲半径 `< 15 mm`）以及硬塑料扎带勒紧外护套引发的微弯，不仅叠加 0.8–2.0 dB 损耗，还会随柜门开关与空调气流呈现周期性抖动。

---

## 第 3 章 · KP4 RS-FEC 纠错悬崖与静默灰故障的万卡木桶放大

光链路恶化到临界点时之所以从零丢包瞬间跃变至全面瘫痪，源于 KP4 RS(544, 514) 译码边界的组合数学陡降与同步集合通信的全局屏障放大。

### 3.1 RS(544, 514) 前向纠错边界：Pre-FEC BER 与 Post-FEC 未纠错码字的八量级悬崖

100G-PAM4 将眼高压缩至 NRZ 的三分之一，IEEE 802.3bs/ck/df 强制采用 Clause 119 KP4 RS(544, 514) 前向纠错码 [[7]](https://standards.ieee.org/ieee/802.3bs/6169/) [[9]](https://standards.ieee.org/ieee/802.3df/11107/)：每码字含 $`n = 544`$ 个 10-bit 符号（5,440 bit，其中 $`k = 514`$ 数据符号、30 校验符号），最多完美纠正 $`t = 15`$ 个错误符号；一旦出现 $`\ge 16`$ 个错误符号，该码字成为不可纠正码字（UCW），对应以太网帧因 FCS/CRC 校验失败被接收端 MAC 静默丢弃。

在独立比特错模型下，给定 Pre-FEC BER $`p_b`$，单符号错概率 $`p_s = 1 - (1 - p_b)^{10}`$，码字不可纠正概率为精确二项上尾：

$$P_{\text{ucw}}(p_b) = \sum_{i=16}^{544} \binom{544}{i} p_s^{i} (1 - p_s)^{544 - i}$$

400GBASE-DR4 含 FEC 开销线速约 425 Gbps，每秒流过译码器的码字高达 $`R_{\text{cw,400G}} = 78,125,000\ \text{cw/s}`$（800G 为 156,250,000 cw/s）。`calc/23.py` Model 3 精确求值结果如下：

| Pre-FEC BER（$`p_b`$） | 单码字均错符号（上限 15） | 不可纠正概率 $`P_{\text{ucw}}`$ | 400G 未纠错速率（UCW/s） | 400G 均间隔 | 工程判定 |
|---|---|---|---|---|---|
| 1.0e-5 | 0.054 | 2.14e-34 | 1.67e-26 /s | 实际为零 | 极健康（理想入池区） |
| 1.0e-4 | 0.544 | 1.36e-18 | 1.06e-10 /s | 约 298 年 | 预警门槛：余量耗过半 |
| 2.4e-4 | 1.304 | 8.15e-13 | 6.37e-5 /s | 约 4.36 小时 | IEEE 802.3 规范上限 |
| 5.0e-4 | 2.714 | 2.79e-8 | 2.18 /s | 0.46 秒 | 悬崖失守：静默丢帧启动 |
| 7.0e-4 | 3.796 | 2.25e-6 | 175.4 /s | 5.70 毫秒 | 严重灰故障 |
| 1.0e-3 | 5.416 | 1.53e-4 | 11,960 /s | 83.6 微秒 | RoCEv2 持续重传坍塌 |
| 1.5e-3 | 8.105 | 8.72e-3 | 681,400 /s | 1.47 微秒 | 实质断网，端口仍可 UP |
| 2.0e-3 | 10.783 | 7.94e-2 | 6,202,000 /s | 0.16 微秒 | 逼近 PCS 失锁与硬闪断 |

两组极端对比定义了运维底线：第一，从 1.0e-5 恶化 24 倍到 2.4e-4 期间，Post-FEC 错帧几乎始终归零，只盯 CRC 丢包的监控对前 95% 退化过程完全失明；第二，越过 2.4e-4 后，BER 仅再漂移 4.17 倍至 1.0e-3（常对应 1.0–1.5 dB 光衰），未纠错速率就暴涨 1.88 亿倍（8.3 个量级）至 11,960 /s。加之真实 PAM4 接收端的 DFE 均衡存在连续符号突发错误传播，实际悬崖比独立模型更早到来 [[7]](https://standards.ieee.org/ieee/802.3bs/6169/)，因此生产必须把 Pre-FEC BER 持续 `> 1.0e-4` 或 FEC 直方图高序号 Bin（`>= 8`）出现计数作为强制预警线 [[19]](https://man7.org/linux/man-pages/man8/ethtool.8.html) [[20]](https://networking-docs.nvidia.com/mftswum/4.38.0/mlxlink-utility)。

### 3.2 静默灰故障如何借 RoCEv2 Go-Back-N 把 16,384 卡步时拖慢 80%（【示意】）

卡在 Pre-FEC BER 5.0e-4 至 1.5e-3 区间的静默灰故障经两层放大摧毁万卡吞吐：一方面，传统 RoCEv2 硬件采用 Go-Back-N 重传，每秒数百至上万次 CRC 丢帧会反复打断 QP 序号并触发 DCQCN 降速，令单条 400G 链路好吞吐暴跌至 80–200 Gbps，而稀疏小包的 BGP/BFD 会话依然存活、端口维持 `UP/UP`（详见 [NET-20](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)）；另一方面，同步 AllReduce 的全局屏障强迫全部 16,384 张卡等待最慢单轨完成梯度交换。

在 `calc/23.py` Model 3 【示意】模型中，设健康单步含计算 400.0 ms 与暴露通信 100.0 ms（总步时 500.0 ms）。全群 40,960 条链路中只要有 1 条关键轨进入灰故障、把该轨暴露通信拖慢 2×/4×/5×，全局损失见下表与图 5：

| 单条灰故障链路工况（【示意】16,384 卡集群） | 暴露通信耗时 | 全群单步耗时 | 步时膨胀率 | 有效算力损失 | 等价白费 GPU |
|---|---|---|---|---|---|
| 健康基线（400G 满速，0 UCW） | 100.0 ms | 500.0 ms | +0.00% | 0.00% | 0 张 |
| 轻度未纠错重传（降速 2×） | 200.0 ms | 600.0 ms | +20.00% | 16.67% | 2,731 张 |
| 重度静默灰故障（降速 4×） | 400.0 ms | 800.0 ms | +60.00% | 37.50% | 6,144 张 |
| 越过 FEC 悬崖 Go-Back-N 崩塌（降速 5×） | 500.0 ms | 900.0 ms | +80.00% | 44.44% | 7,282 张 |

![单条灰故障链路经 FEC 悬崖把万卡步时拖慢 80%](assets/23-optical-transceivers-link-flap/fig-05.svg)

一根脏跳线在不触发任何端口 Down 告警的前提下，即可让 16,384 卡集群白费 7,282 张 GPU 当量。这也解释了为何万卡运维宁可把亚健康端口立刻打 Down 切走，也绝不容忍其带病留在同步织网里。

### 3.3 硬链路闪断的时间拆解与柠檬链路复发惩罚

当光功率继续下跌或触发过温保护时，端口进入毫秒至百毫秒级的硬闪断（Link Flap），足以触发 NCCL/RDMA 看门狗超时并迫使整场万卡作业回滚。按 `calc/23.py` Model 3 【示意】拆解（图 6）：15 分钟检查点周期平均作废 7.5 min 已算梯度（参见 [CTL-19](https://zyaochen.github.io/sre-control/19-training-job-control/)），加上 5.0 min 故障定界与端口/节点隔离、5.0 min 热备重排 Rank 与载入检查点，单次硬闪断共消耗 17.5 min（0.2917 h）全群算力。

![单次光链路硬闪断在万卡集群造成 17.5 分钟停算损失](assets/23-optical-transceivers-link-flap/fig-06.svg)

将 17.5 min 代回 81,920 只模块（1.5% AFR，日均 3.37 次失效），纯被动处置每天仅光链路就烧掉 58.92 min（占全群机时 4.09%）。更危险的是未加防抖锁定的柠檬链路：若同一条松动光纤 24 小时内闪断 6 次，单条链路即烧掉 105.0 min（占全群 7.29%）。因此交换机与自愈控制面必须对 24 小时内闪断 `>= 2` 次的端口自动执行 `admin down` 锁定，严禁未经清洁复测自动回池 [[2]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf) [[6]](https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng)。

---

## 第 4 章 · 大规模机群治理：备件池算术、自动排空与预测性换件 TCO

面对数万至数十万只高速光模块，运维治理必须同时答好三道定量题：备件按什么结构与水位储备、发现亚健康后如何无感隔离、以及预测性换件的阈值画在哪里最省钱且不击穿现场人力。

### 4.1 备件池泊松水位：统一池、多 SKU 分池与 3× 批次浪涌（【示意】）

沿用 [FAC-15](./15-repair-rma-spares.md) 与 [FAC-18](./18-gpu-fleet-hardware-failures.md) 的帕尔姆定理泊松备件模型，期均消耗 $`\lambda = N \cdot \text{AFR} \cdot L / 365`$，目标满足率 $`p = 99\%`$ 下求最小整数 $`S`$ 使 $`P(\text{Poisson}(\lambda) \le S) \ge p`$。若存在 $`K`$ 类物理不可互换 SKU（平顶/鳍片、DR8/2×FR4、厂商锁码）或 $`K`$ 个孤岛园区，每池须达联合门槛 $`p^{1/K}`$。

针对 81,920 只 800G 模块（1.5% AFR，年失效 1,229 只），`calc/23.py` Model 4 复算四组【示意】水位：

| 备件池配置场景（【示意】81,920 只 800G 模块） | 周转 $`L`$ | 期均消耗 $`\lambda`$ | 99% 所需备件 $`S`$ | 占在役比例 | 工程启示 |
|---|---|---|---|---|---|
| 统一共享池（14 天快补） | 14 天 | 47.13 只 | 64 只 | 0.078% | 仅适用于单园区单通用 SKU 理想态 |
| 统一共享池（30 天常规周转） | 30 天 | 101.00 只 | 125 只 | 0.153% | 稳态随机波动基线 |
| 4 类 SKU / 4 栋孤岛池（联合 99%） | 30 天 | 25.25 只/池 | 40×4 = 160 只 | 0.195% | 分池多压 35 只库存（+28.0%） |
| 3× 批次或热回流浪涌（4.5% AFR） | 30 天 | 302.99 只 | 344 只 | 0.420% | 抵御批次早期失效与夏季热浪涌 |

两项仓管结论一目了然：收敛 SKU 并打通多厂商兼容 EEPROM 可直接省去近三成分池搁浅库存；同时，纯稳态泊松算出的 0.15%–0.20% 水位扛不住批次受潮或盲板缺失诱发的 3× 浪涌（344 只，0.42%），核心万卡机房驻场备件宜按在役量 0.5%–1.0% 打底，并单列 MPO/LC 跳线与清洁笔高周转库。

### 4.2 自动排空与绕行隔离（Drain + Auto-Remediation）：先清洁再换件的闭环

光层自愈控制面按四条硬约束执行：
1. **软硬异常分级**：24 h 闪断 `>= 2` 次或 5 min 内 Post-FEC UCW 持续增长进入 P1 即时隔离；Pre-FEC BER 持续 15 min `> 1.0e-4`、Tx Bias 较基线抬升 `>= +30%`、单通道 Rx 偏度 `>= 2.5 dB` 或壳温 `>= 68 ℃` 进入维护窗排空队列。
2. **双层拓扑差异化排空**：Leaf–Spine/Core 主干链路存在 ECMP 等价路径，先发 BGP graceful shutdown 并确认流量归零再 `admin shutdown`，全程零中断业务 [[2]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf) [[4]](https://dl.acm.org/doi/10.1145/3651890.3672233)；单归属 Host–Leaf 链路先给节点打 `NoSchedule` 污点，待最近一次异步检查点落盘后由同轨热备无感接管（双平面架构如 Alibaba HPN 可直接降半速切走单平面，免摘整机）[[2]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)。
3. **自动隔离速率熔断**：参照 [CTL-12](https://zyaochen.github.io/sre-control/12-remediation-rate-limits/)，单台交换机并发自动摘除上联不得超过 12.5%，单轨节点隔离不得超过热备余量；触顶即冻结自动化并转人工，防范空调失冷或监控采集故障触发连环自杀。
4. **先双端 DOM 定界与清洁，再 A/B 换件**：现场先对照双端 Tx/Rx 功率与偏置电流（本端 Tx 正常而对端 Rx 骤降优先查光纤与端面；本端 Tx Bias 飙升配 Tx 下降锁定发射端老化），并按 IEC 61300-3-35 用端面显微镜与一键清洁笔处理跳线及光口 [[17]](https://webstore.iec.ch/en/publication/64254)，彻底斩断盲换好模块与交叉污染的返工循环 [[3]](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)。

### 4.3 预测性换件的精确率盈亏红线：为什么 AI 训练是 8.02% 而 Web 集群是 82.35%（【示意】）

设窗口期预防换件单次成本为 $`C_{\text{prev}}`$，线上非计划中断单次成本为 $`C_{\text{unplanned}}`$，预测策略年命中 $`\text{TP}`$ 次、误报 $`\text{FP}`$ 次，精确率 $`P = \text{TP}/(\text{TP}+\text{FP})`$。相比纯被动抢修，净收益为：

$$\text{NetSavings} = \text{TP}\cdot(C_{\text{unplanned}} - C_{\text{prev}}) - \text{FP}\cdot C_{\text{prev}}$$

令净收益大于零，得盈亏平衡精确率：

$$P^{*} = \frac{C_{\text{prev}}}{C_{\text{unplanned}}}$$

将 `calc/23.py` Model 4 【示意】单模块 TCO 代入：800G 模块 800 美元加常规工时 40 美元得 $`C_{\text{prev}} = 840`$ 美元；16,384 卡同步训练单次非计划中断含 17.5 min 全群算力损失（按 2.00 美元/卡时计 9,557.33 美元）加模块 800 美元与紧急派单 120 美元，合 $`C_{\text{unplanned,AI}} = 10,477.33`$ 美元（不对称倍率 12.47×）；而无状态 ECMP Web 业务无作业回滚损失，仅 $`C_{\text{unplanned,Web}} = 1,020`$ 美元。

由此立见两条截然相反的红线：万卡同步训练盈亏平衡精确率仅 8.02%，无状态 ECMP 集群却高达 82.35%——这正是超大规模厂商在通用 Web 网偏保守批次清换、在万卡训练网必须做 DOM/FEC 预测性快换的根本经济学依据。但低盈亏红线不等于纵容低精确率，下表与图 7 对比四种策略在 81,920 模块（年真故障 1,229 只）上的全年总成本与每日换件负荷：

| 换件策略（【示意】81,920 模块 / 1,229 真故障/年） | 召回 | 精确 | TP / FP / FN | 预防成本 | 非计划成本 | 年总成本 | 较被动节省 | 日均换件 |
|---|---|---|---|---|---|---|---|---|
| 纯被动抢修（Reactive Only） | 0.0% | — | 0 / 0 / 1,229 | 0.00 M$ | 12.88 M$ | 12.88 M$ | 0.00% | 3.37 只/天 |
| 保守静态 MSA 告警 | 45.0% | 80.0% | 553 / 138 / 676 | 0.58 M$ | 7.08 M$ | 7.66 M$ | 40.49% | 3.75 只/天 |
| 平衡多信号（DOM 斜率 + BER > 1e-4） | 80.0% | 60.0% | 983 / 655 / 246 | 1.38 M$ | 2.58 M$ | 3.95 M$ | 69.30% | 5.16 只/天 |
| 激进单一静态阈值 | 90.0% | 15.0% | 1,106 / 6,267 / 123 | 6.19 M$ | 1.29 M$ | 7.48 M$ | 41.89% | 20.54 只/天 |

![DOM 与 FEC 换件策略必须按业务耦合度区分精确率红线](assets/23-optical-transceivers-link-flap/fig-07.svg)

平衡多信号策略（召回 80%、精确 60%）以日均 5.16 只的可控负荷将年总成本由 1,287.7 万美元压低至 395.3 万美元（净省 892.3 万美元，即 69.30%）；反之激进单阈值把精确率拉低到 15%，一年误拆 6,267 只健康模块，总成本反比平衡策略多花 352.9 万美元，且日均 20.54 次现场拆插会压垮驻场班次并放大二次污染。

---

## 第 5 章 · 公开文献实证与现场失效解剖

### 5.1 【公开研究】Microsoft SIGCOMM 2017：350,000 条光链路静默包损坏与 50% 返工率

华盛顿大学与 Microsoft 在 ACM SIGCOMM 2017 对 15 座生产数据中心、350,000 条交换机间光链路开展长达 7 个月的实证追踪 [[3]](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)，给出四条经久不衰的工程规律：受损链路高度长尾且多在 `Link UP` 状态下静默制造 CRC 错帧；物理根因中光纤端面污染（17%–57%）与光纤弯折损伤（14%–48%）占据绝对主导，远超模块芯片彻底烧毁；缺少双端光功率定界与标准清洁工艺时，单次现场抢修仅约 50% 一次修好；引入 CORR-OPT 按损坏率自动绕行并结合 DOM 定向派发清洁工单后，一次修好率由 50% 提至 80%，重复故障与尾延迟显著收敛 [[3]](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)。

### 5.2 【公开研究】Alibaba HPN（SIGCOMM 2024）与 Meta Llama 3 / RoCE（2024）：日均数万次闪断下的轨隔离工程

Alibaba HPN 在实测 NIC-ToR 链路月失效率 0.057% 与全网日均 5,000–60,000 次端口闪断后，通过双口 400G 网卡物理隔离的双平面架构（Dual-Plane）对接两台独立 ToR，把单条光模块闪断从「杀死整场训练的作业级中断」降格为「另一平面降半速兜住并延期至窗口维修」 [[2]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)。Meta 在 16,384 卡 Llama 3 405B 预训练（54 天 419 次中断含 35 次网络交换机/线缆事件）与 24,576 卡 RoCE 集群实践中，将光模块壳温、DOM、FEC 与闪断计数实时接入集群健康检查与自动隔离流水线，使 419 次中断中仅 3 次需深度人工介入、有效训练时间稳居 90% 以上 [[1]](https://arxiv.org/abs/2407.21783) [[4]](https://dl.acm.org/doi/10.1145/3651890.3672233)。

### 5.3 【公开研究】Google Jupiter/OCS 与 Imbue 4,088 卡交付：端面污染、热回流与上线烤机拦截

Google 在 ACM SIGCOMM 2022（Jupiter Evolving）与 OFC/JLT 2023 光互连总结中指出，随单通道跃升至 100G-PAM4，链路功率预算急剧收窄，端面预清洁与洁净施工规范的可靠性回报远高于堆硬件；同时以光路交换机（OCS）消减中间层 O-E-O 光电转换跳数，从拓扑源头压缩全网光模块数量与功耗暴露面 [[5]](https://dl.acm.org/doi/10.1145/3544216.3544265) [[21]](https://ieeexplore.ieee.org/document/10035969)。Imbue 在 2024 年公开的 4,088 张 H100 交付复盘则给出了最接地气的设施教训：320 台 InfiniBand 交换机通电未跑满业务时几乎全口报超 70 ℃ 过温，根因是网络机柜交换机间敞开缝隙导致热排风回流至前脸，叠加端口脏污后在负载下集中爆发高误码与闪断；团队封堵回流路径并构建超 97% 理论线速的暴力织网烤机逐口筛除病态模块与线缆后，方才压平早期光层故障 [[22]](https://imbue.com/research/70b-infrastructure/)。

### 5.4 【示意】某 16,384 卡 800G 机群因空 U 盲板缺失引发的架顶光模块批次热退化推演

将前四章模型串为一次完整推演（【示意】场景，数字对应 `calc/23.py`，不对应具名组织）：某 16,384 卡 800G 集群（81,920 只 15 W 模块）扩容交付后，A 区 16 台 64 口架顶交换机下方漏装 2U 盲板，48 ℃ 排风回流至前脸。第 1 周，1,024 只模块壳温停在 65–72 ℃，静态 70 ℃ 告警仅偶发，实际已按 Arrhenius 模型承受 6.42× 热老化加速。第 3 周，12 条带 +1.20 dB 施工脏污的链路在高温漂移下把 Pre-FEC BER 推至 1.0e-3（11,960 UCW/s），端口维持 `UP` 却把全群步时从 500 ms 拉至 900 ms（蒸发 7,282 张 GPU 当量），排查 6 小时才凭 `rx_crc_errors_phy` 锁定叶交换机。第 4 周夏峰进风抬升 3 ℃，顶部壳温冲破 75–80 ℃（9.03×–12.56× 加速），3 条未加锁定防抖的柠檬链路单日闪断 18 次吃掉逾两成机时，且 3× 批次失效（日均 10.10 只）在 7 天内打空了仅按稳态 14 天泊松（64 只）备货的驻场库。停窗封齐盲板把壳温压回 55 ℃ 以下、上线「DOM 斜率 + Pre-FEC BER > 1e-4」联合预警与 3× 浪涌 SKU 备件池（344 只）后，集群恢复连续 30 天零静默灰故障运行。

---

## 第 6 章 · Runbook：400G/800G 光模块验收、DOM 预警与闪断排障 12 项清单

以下 12 项检查对应图 8 的六步治理闭环，按「入池验收、热控、遥测、隔离、维修、备件」排列。不同网卡与 NOS（SONiC、Cumulus、EOS、NX-OS）命令字段略有差异，变更前先在测试机架核验。

![光模块六步治理闭环把闪断拦截在入池与换件之前](assets/23-optical-transceivers-link-flap/fig-08.svg)

- [ ] **1. 新上架链路全量双向 >97% 线速 24 小时烤机验收**：新机架交付或换线后，禁止仅凭 `Link UP` 入池；须逐口跑满 24 h 双向 >97% 线速（`ib_write_bw` 或成对 `nccl-tests`），验收判据为 Pre-FEC BER `< 1e-5`、Post-FEC UCW 增量严格为 0、闪断次数为 0 [[22]](https://imbue.com/research/70b-infrastructure/)。
- [ ] **2. 机柜空 U 盲板封堵与光模块壳温巡检**：现场核查架顶与叶脊交换机上下空 U 盲板与密封条；在 SONiC 批量执行 `show interfaces transceiver dom` [[18]](https://github.com/sonic-net/sonic-utilities/blob/master/doc/Command-Reference.md)，或在宿主机执行 `ethtool -m <netdev> | grep -iE 'temperature|bias|power'` [[19]](https://man7.org/linux/man-pages/man8/ethtool.8.html)。判据：稳态壳温 `< 60 ℃`，`>= 65 ℃` 查风道回流，`>= 70 ℃` 比例清零。
- [ ] **3. 核验 CMIS 5.x 寄存器版本与合理 I2C 轮询周期**：执行 `show interfaces transceiver eeprom -d` 或 `ethtool -m <netdev> hex on` 核对 Byte 0（`0x18` QSFP-DD / `0x19` OSFP）与 CMIS 版本 [[10]](https://www.oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf) [[18]](https://github.com/sonic-net/sonic-utilities/blob/master/doc/Command-Reference.md)。判据：DOM I2C 轮询间隔固定 15–60 s，严禁 1 s 高频扫页锁死模块 MCU，确保完整落库壳温、Vcc、逐通道 Tx Bias 与 Tx/Rx Power。
- [ ] **4. 持续监控 Pre-FEC BER 与 RS(544, 514) 符号错直方图**：宿主机采集 `ethtool --show-fec <netdev>` 与 `ethtool -S <netdev> | grep -iE 'fec|crc|symbol|phy'` [[19]](https://man7.org/linux/man-pages/man8/ethtool.8.html)，NVIDIA 网卡跑 `mlxlink -d <mst_dev> -m -e -c` 看 Raw Physical BER 与 FEC Bin [[20]](https://networking-docs.nvidia.com/mftswum/4.38.0/mlxlink-utility)。判据：Pre-FEC BER 持续 15 min `> 1.0e-4` 进排空队列；`> 2.4e-4` 或任意 UCW / `rx_crc_errors_phy` 增量 `> 0` 立即 P1 灰故障隔离。
- [ ] **5. 建立逐通道 DOM 基线斜率与同模块偏度告警**：入池首日锁定每只模块 Tx Bias 与各通道 Rx Power 基线。判据：单通道 Tx Bias 较基线漂移 `>= +30%`，或 DR4/DR8 同模块单通道 Rx 低于其余均值 `>= 2.5 dB`（MPO 单芯污渍），立即派发窗口期预防工单，不等静态红线。
- [ ] **6. 双端光功率交叉定界，杜绝盲目换件**：排障时同时抓取链路两端 DOM（主机 `ethtool -m` 与对端交换机 `show interfaces transceiver dom`）。判据：本端 Tx 正常而对端 Rx 骤降先查跳线端面与弯折；本端 Tx Bias 飙升配 Tx Power 跌落才锁定本端激光器老化 [[3]](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)。
- [ ] **7. 启用硬闪断自动阻断防抖（Error-Disable）**：在交换机与自愈控制面配置端口闪断计数器。判据：单口 24 h 内 Link Down/Up `>= 2` 次自动置为 `admin down` 锁定并派单，禁止柠檬链路自动 UP 反复中断训练。
- [ ] **8. 执行分层无感排空（Drain）与自动化并发熔断**：主干口先撤 BGP/ECMP 路由待流量归零再 `shutdown`；单归属主机口执行 `kubectl cordon <node>` 与打污点 `ai.sre/optical-degraded:NoSchedule`，待最近检查点完成后由热备顶替。判据：单台交换机自动摘除上联并发上限 `<= 12.5%`，触顶即熔断转人工。
- [ ] **9. 现场维修铁律「先显微检测与一键清洁，再换跳线，最后换模块」**：按 IEC 61300-3-35 规范，任何拆插前必须用电子端面显微镜检视并以专用清洁笔擦拭光纤插芯及模块光口 [[17]](https://webstore.iec.ch/en/publication/64254)。判据：清洁后双端 Rx 回到基线 `±0.5 dB` 且高载 10 min 零 UCW 禁止换模块；严禁将疑脏跳线直插新备件复测。
- [ ] **10. 巡检理线弯曲半径与插拔机械锁紧**：排查周期性抖动链路时核查理线槽、走线架与柜门合页处光纤形态。判据：单模弯曲半径 `>= 30 mm`，严禁塑料硬扎带勒缆（一律改魔术贴），重插确认模块拉环卡扣锁紧到位。
- [ ] **11. 区分 DSP 环回定界与 LPO 认证组合边界**：全 DSP 模块疑难误码可经 CMIS Page 13h 开启 Host/Media Loopback 分离主板 SerDes 与光通道 [[10]](https://www.oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf)；LPO 链路严禁混插未认证跨厂模块，须核对交换机与网卡 SerDes 固件和均衡参数版本一致 [[15]](https://www.lpo-msa.org/)。
- [ ] **12. 按不可互换 SKU 分池维护备件水位并追踪两项月度质量指标**：在资产库按封装、平顶/鳍片、DR8/2×FR4、厂商编码与园区分别核算泊松水位，核心万卡集群备品率不低于 0.5% 并绑定序列号与机柜 U 位热场；月度复盘预测换件精确率（目标 50%–70%，防 `< 20%` 过度替换）与单次维修一次修好率（目标 `> 90%`，告别 50% 盲换返工）。

---

## 延伸阅读

- [FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径](./05-air-cooling-airflow.md)：盲板缺失与旁通回流如何推高架顶光模块进风温。
- [FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md)：FIT、AFR 与置信区间的统计基础。
- [FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截](./14-burn-in-acceptance.md)：Arrhenius 热加速与入池烤机批次拦截。
- [FAC-15｜硬件机群｜维修完整链路：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)：帕尔姆定理泊松备件模型上游推导。
- [FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)：液风混柜中架顶交换机前脸散热瓶颈。
- [FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例](./18-gpu-fleet-hardware-failures.md)：Llama 3、RSC 与 HPN 全栈硬件中断对账与轨分域备机。
- [FAC-21｜索引｜设施排障 Runbook 总表与公开设施事故案例库](./21-facility-runbook-index.md)：全书排障清单总表与公开事故案例库。
- [FAC-22｜索引｜设施工程算术速查：七组公式、适用条件与复算脚本](./22-facility-arithmetic.md)：`tools/arith.py` 设施工程算术速查。
- [NET-20｜AI 基础设施｜万卡集群网络演进与运维：包喷洒、UEC、PD 分离 KV 网络、光模块闪断与慢节点定位](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)：RoCEv2 Go-Back-N、包喷洒与 NCCL 慢节点协议层排障。
- [CTL-19｜算力与流量保护｜训练作业控制：慢节点检测、Checkpoint 间隔的 Young/Daly 公式与自动重启预算](https://zyaochen.github.io/sre-control/19-training-job-control/)：结合 MTBI 与恢复耗时优化检查点周期。

---

## 参考文献

[1] Aaron Grattafiori, Abhimanyu Dubey, Abhinav Jauhri et al. (Meta Llama Team). *The Llama 3 Herd of Models* (arXiv:2407.21783, 2024) [https://arxiv.org/abs/2407.21783](https://arxiv.org/abs/2407.21783)

[2] Kun Qian, Yongqing Xi, Jiamin Cao et al. (Alibaba Cloud). *Alibaba HPN: A Data Center Network for Large Language Model Training* (ACM SIGCOMM 2024) [https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)

[3] Danyang Zhuo, Monia Ghobadi, Ratul Mahajan et al. (UW & Microsoft). *Understanding and Mitigating Packet Corruption in Data Center Networks* (ACM SIGCOMM 2017) [https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)

[4] Adithya Gangidi, Rui Miao, Shengbao Zheng et al. (Meta). *RDMA over Ethernet for Distributed Training at Meta Scale* (ACM SIGCOMM 2024) [https://dl.acm.org/doi/10.1145/3651890.3672233](https://dl.acm.org/doi/10.1145/3651890.3672233)

[5] Leon Poutievski, Omid Mashayekhi, Joon Ong et al. (Google). *Jupiter Evolving: Transforming Google's Datacenter Network via Optical Circuit Switches and Software-Defined Networking* (ACM SIGCOMM 2022) [https://dl.acm.org/doi/10.1145/3544216.3544265](https://dl.acm.org/doi/10.1145/3544216.3544265)

[6] Ziheng Jiang, Haibin Lin, Yinmin Zhong et al. *MegaScale: Scaling Large Language Model Training to More Than 10,000 GPUs* (USENIX NSDI 2024) [https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng](https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng)

[7] IEEE Standards Association. *IEEE Std 802.3bs-2017: Media Access Control Parameters, Physical Layers, and Management Parameters for 200 Gb/s and 400 Gb/s Operation* (2017) [https://standards.ieee.org/ieee/802.3bs/6169/](https://standards.ieee.org/ieee/802.3bs/6169/)

[8] IEEE Standards Association. *IEEE Std 802.3ck-2022: Physical Layer Specifications and Management Parameters for 100 Gb/s, 200 Gb/s, and 400 Gb/s Electrical Interfaces Based on 100 Gb/s Signaling* (2022) [https://standards.ieee.org/ieee/802.3ck/7282/](https://standards.ieee.org/ieee/802.3ck/7282/)

[9] IEEE Standards Association. *IEEE Std 802.3df-2024: Media Access Control Parameters for 800 Gb/s and Physical Layers and Management Parameters for 400 Gb/s and 800 Gb/s Operation* (2024) [https://standards.ieee.org/ieee/802.3df/11107/](https://standards.ieee.org/ieee/802.3df/11107/)

[10] Optical Internetworking Forum (OIF). *Common Management Interface Specification (CMIS) Rev 5.2* (2022) [https://www.oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf](https://www.oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf)

[11] SNIA SFF Technology Affiliate. *SFF-8636: Management Interface for 4-lane Modules and Cables* (SNIA, 2023) [https://www.snia.org/technology-communities/sff/specifications](https://www.snia.org/technology-communities/sff/specifications)

[12] SNIA SFF Technology Affiliate. *SFF-8472: Diagnostic Monitoring Interface for Optical Transceivers* (SNIA, 2023) [https://members.snia.org/document/dl/25916](https://members.snia.org/document/dl/25916)

[13] OSFP MSA Group. *OSFP Specification for Octal Small Form Factor Pluggable Module* (2023) [https://osfpmsa.org/specification.html](https://osfpmsa.org/specification.html)

[14] QSFP-DD MSA Group. *QSFP-DD Hardware Specification* (2023) [http://www.qsfp-dd.com/specification/](http://www.qsfp-dd.com/specification/)

[15] LPO MSA Group. *Linear Pluggable Optics (LPO) Multi-Source Agreement Specifications* (2024) [https://www.lpo-msa.org/](https://www.lpo-msa.org/)

[16] NIST/SEMATECH. *e-Handbook of Statistical Methods, Section 8.1.5.1: Arrhenius Acceleration Model* (2012) [https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)

[17] IEC International Standard. *IEC 61300-3-35: Fibre optic interconnecting devices and passive components — Basic test and measurement procedures — Visual inspection of fibre optic connectors and fibre-stub transceivers* (IEC, 2022) [https://webstore.iec.ch/en/publication/64254](https://webstore.iec.ch/en/publication/64254)

[18] SONiC Foundation (Linux Foundation). *SONiC Command Line Interface Reference — Transceiver DOM & Port Diagnostics* (2025) [https://github.com/sonic-net/sonic-utilities/blob/master/doc/Command-Reference.md](https://github.com/sonic-net/sonic-utilities/blob/master/doc/Command-Reference.md)

[19] Linux Manual Pages. *ethtool(8) — Query or Control Network Driver and Hardware Settings (--module-info, --show-fec, --statistics)* [https://man7.org/linux/man-pages/man8/ethtool.8.html](https://man7.org/linux/man-pages/man8/ethtool.8.html)

[20] NVIDIA Corporation. *mlxlink Utility — NVIDIA Firmware Tools (MFT) Documentation (Eye Opening, Raw BER, Effective BER & FEC Counters)* (2026) [https://networking-docs.nvidia.com/mftswum/4.38.0/mlxlink-utility](https://networking-docs.nvidia.com/mftswum/4.38.0/mlxlink-utility)

[21] Hong Liu, Ryohei Urata, Xiang Zhou et al. (Google). *High-Speed Optical Interconnects for Google Data Centers and AI Clusters* (OFC / IEEE Journal of Lightwave Technology, 2023) [https://ieeexplore.ieee.org/document/10035969](https://ieeexplore.ieee.org/document/10035969)

[22] Imbue Team. *From bare metal to a 70B model: infrastructure set-up and scripts* (2024) [https://imbue.com/research/70b-infrastructure/](https://imbue.com/research/70b-infrastructure/)

---

上一篇：[FAC-22｜索引｜设施工程算术速查：七组公式、适用条件与复算脚本](./22-facility-arithmetic.md) · [目录](./README.md)
