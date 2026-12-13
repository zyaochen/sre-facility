# FAC-07｜制冷｜液冷：冷板与浸没、CDU 与二次侧回路、漏液检测与流量故障

> **一句话**：水在常温常压下的体积热容约为干空气的 3,500 倍，液冷靠这一物性优势突破了百千瓦机柜的散热极限，同时也把水力管网推进到硅裸片上方，使冷却失效窗口从分钟级压缩到秒级，并引入微通道堵塞、异种金属电偶腐蚀与跨柜漏液三类故障域。
>
> 🎯 **这篇文档解决什么问题**：把后门换热器（RDHx）、冷板直冷（D2C）、单相与两相浸没放到同一套热力学与水力学标尺下拆解；算清 100–120 kW 机柜的风液分担、冷却液流量及 CDU 板换端差对 ASHRAE W 等级的反向约束；讲透二次侧 TCS 回路中分液器（Manifold）、快插接头（UQD）、微米级过滤、丙二醇缓蚀化学、漏液联动水锤及秒级失流温升的工程机理。
>
> 使用方式：第 1–4 章拆解物理机制与工程算术，第 5 章复盘三起公开液冷事故与一例复合故障推演；接手高密集群投运验收或值班排障可直接对照第 6 章 Runbook 逐条核查。百千瓦机柜配电改造归入 [FAC-17](./17-gpu-rack-power-density.md)，风冷与蓄冷罐的分钟级热缓冲归入 [FAC-08](./08-thermal-ride-through.md)。文中公开资料核对于 2026 年 12 月。

---

## 导读 · 先给结论

- **水的体积热容约为空气的 3,500 倍，但冷板液冷仍留下 10%–40% 的风冷尾热**：在 25 ℃、1 atm 基准下，纯水体积热容为 4,168.5 kJ/(m³·K)，干空气仅为 1.191 kJ/(m³·K)，相差 3,500 倍 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)（按 4 ℃ 水与 0 ℃ 空气基准为 3,243 倍，导热系数相差 23.4 倍，强迫对流换热系数相差约 30 倍 [[14]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-AQKM3N_EN)）。单相冷板通常带走整机 60%–90% 的热量 [[15]](https://download.se.com/files?p_Doc_Ref=SPD_WP133_EN&p_enDocType=White+Paper)；100 kW 机柜按 80:20 液风分担时，液侧 80 kW 仅需 77.2–120.4 L/min 冷却液，而剩余 20 kW 内存、电源与光模块尾热在 15 ℃ 空气温升下仍需 4,030 m³/h（2,372 CFM）风量，相当于整台满载传统风冷柜。
- **CDU 物理隔离一次侧（FWS）与二次侧（TCS），板换端差决定机房能否摆脱冷机**：铜微通道冷板翅片间距常小于零点几毫米 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)，精密加工流道可细至 50 μm 及以下 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)，靠 CDU 板换实现零混水换热，并维持二次侧供液高于机房露点至少 2 ℃ 防凝露。当高密芯片要求二次侧满足 ASHRAE S30（供液 ≤30 ℃）时，扣除 CDU 板换 4 ℃ 端差，一次侧进水上限被压至 26 ℃，退回 ASHRAE W27（2–27 ℃）区间，夏季湿球偏高地区仍需机械制冷补冷 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)。
- **二次侧水质与过滤门槛比一次侧严格一个数量级，直接补纯水会诱发腐蚀**：一次侧过滤常取 300–500 μm [[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)，而二次侧主回路常用 25–50 μm 滤芯 [[8]](https://www.opencompute.org/documents/ocp-wp-l-lcdu-test-methodology-performance-rating-r1-pdf/)，部分细通道冷板还要求 <5 μm 级旁路精滤，氯离子（<5 ppm）、硬度（<20 ppm）与细菌（<100 CFU/mL）上限仅为一次侧的十分之一 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)。回路内混用阳极指数差逾 0.4 V 的铜（0.35 V）与铝（0.75–0.95 V），或用纯去离子水补液冲淡 PG25 缓蚀剂，均会引发电偶腐蚀与微通道堵塞 [[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)。
- **漏液自动干预受制于蒸发慢渗盲区与快关水锤风险**：地板下慢渗若遇水分蒸发仅留丙二醇残迹会绕过导电检漏绳，需靠储液罐液位与光电折射传感补盲；若检漏信号直接触发 2.0 m/s 流速干管毫秒级电磁阀快关，按本篇示意参数（PG25、2.0 m/s、波速 1,200 m/s，见 4.2）估算可激起约 24.3 bar 水锤尖峰，越过 OCP UQD 快插 6.89 bar 最大工作压力乃至 20.68 bar 最小爆破压力，单柜误报直停列头 CDU 更会让同排 10+ 台正常机柜集体断流 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)。
- **冷板断流后的热时间常数在秒级，二次侧水泵依赖 UPS 与主动热备冗余**：实测 160 W CPU 在 45 ℃ 供液下双泵全停仅 23 s 即升至 87 ℃ 降频（20 ℃ 供液下为 34 s）[[21]](https://doi.org/10.1115/1.4039137)，冷备泵自投切换曾测得 27 ℃ 瞬态温跃 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)。按加速卡局部等效热容 154.7 J/K 估算，700 W 与 1,000 W 芯片断流升温速率达 4.52 ℃/s 与 6.46 ℃/s，从 65 ℃ 冲至 85 ℃ 降频线仅需 4.4 s 与 3.1 s。

在全书四个耦合维度上，本篇处于制冷链从机房房间深入服务器机箱内部的交汇点：能量流上，芯片千瓦级热流经导热界面材料（TIM）、微通道冷板、二次侧冷却液与 CDU 板换传向一次侧设施水（W17–W45）；时间常数上，冷板秒级热容、厂房管网 3–5 分钟输运延迟与室外冷却塔 15 分钟调节窗口跨三个数量级错配 [[24]](https://www.osti.gov/servlets/purl/3013860)；故障域上，单台列头液-液 CDU 覆盖 300 kW 至 1.6 MW 整排算力，将单机风扇故障收敛为跨柜共享的水力故障域（见 [FAC-11](./11-physical-fault-domains.md)）；人机边界上，设施团队掌管一次侧阀门与水化学，IT 运维操作盲插托盘与 BMC 遥测，分界点落在 CDU 法兰与机柜分液器之间。

![CDU 隔开二次侧微通道与一次侧设施水两套回路](assets/07-liquid-cooling/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 / 接口 |
|---|---|---|---|
| 第 1 章 | 四种液冷各自改了什么，百千瓦机柜要多少水与风？ | 热容比 3,500×、风液分担与 PG25 黏度压降 | `calc/07.py` 流量与风量复算 |
| 第 2 章 | CDU 怎样隔离双水路，端差为何锁死冷机选型？ | 板换端差 ATD（2–6 ℃）、露点 +2 ℃、S/W 等级倒推 | Redfish `ThermalEquipment/CDUs` |
| 第 3 章 | 分液器、快插、微米滤芯与冷却液化学在现场怎么坏？ | UQD 带压插合力、双轨水质、铜铝电位差、`Flow/ΔP` | 折光仪、`Filters` 压差遥测 |
| 第 4 章 | 慢渗为何漏报，快关阀为何打爆接头，断流还剩几秒？ | 4 线定位绳、负压防漏、儒可夫斯基水锤、秒级热容 | Redfish `LeakDetectors`、UPS 联锁 |
| 第 5 章 | 真实集群里液冷故障如何演变成数十小时停机或丢包？ | 跨柜喷溅、IB 交换机失冷、慢渗盲区、18 MW 摆动 | 故障域隔离、滚动均值控塔 |
| 第 6 章 | 投运验收、日常巡检与漏液失流应急怎么逐项落地？ | 先电后水、慢关防锤、主动热备与季度水化验 | 12 条现场核查清单 |

---

## 第 1 章 · 四种液冷形态与流量算术：后门换热器、冷板、单相与两相浸没

不同液冷技术路线回答的是同一个几何与热阻问题：把液体换热面推进到离晶体管多近的位置。换热面越贴近裸片，固体与空气热阻越小，允许供水温度与单柜功率上限越高，但对服务器结构、介质绝缘性与现场维护工艺的改造越深。

### 1.1 为什么风冷在 40–50 kW 机柜附近撞上物理墙

ASHRAE TC 9.9 在 2021 年液冷白皮书中记录了高密风冷在机箱内部遭遇的三重物理瓶颈 [[2]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Emergence-and-Expansion-of-Liquid-Cooling-in-Mainstream-Data-Centers_WP.pdf)：

- **风扇寄生功耗侵蚀机柜电预算**：服务器风扇功耗占比曾从定速风扇时代的约 20% 压到多核时代的 2% 以下，而随着芯片功耗攀升，部分高密服务器的风扇功耗又回到整机功率的 10%–20%；一台 50 kW 风冷柜仅风扇就要消耗至少 5 kW 电力，并额外占用约 8% 的机房 UPS 容量。Google 在 Hot Chips 2025 披露的实测同样印证，液冷 TPU v3 单芯片分摊的泵功不到同功耗风冷风扇电耗的 5% [[20]](https://hc2025.hotchips.org/assets/program/tutorials/HC2025.T1DCRacks.S3.Padilla.pdf)。
- **声学噪声与机械盘共振**：风扇声压近似随转速 5 次方增长，数据中心与单机声压级已到需按 OSHA 考虑听力防护的水平，声波振动还会干扰机械硬盘（HDD）磁头寻道定位。
- **热流密度攀升而最高壳温下探**：多芯片先进封装与同封装高带宽显存（HBM）令允许最高壳温从早年的 80–90 ℃ 收紧至 70 ℃ 低段 [[2]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Emergence-and-Expansion-of-Liquid-Cooling-in-Mainstream-Data-Centers_WP.pdf)。在约 100 W/(m²·K) 的空气强迫对流换热系数下，即便按 ASHRAE H1 等级将冷通道送风压到推荐区间 18–22 ℃（允许下限 15 ℃） [[3]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)，单插槽功耗走过 300 W 逼近 400 W 时，标准 1U/2U 服务器的风冷设计已越来越困难 [[2]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Emergence-and-Expansion-of-Liquid-Cooling-in-Mainstream-Data-Centers_WP.pdf)。

改用水基冷却液后，传热能力跨上三个数量级：25 ℃、1 atm 下干空气体积热容为 $`1.191\ \text{kJ/(m}^3\text{\cdot K)}`$，纯水达 $`4,168.5\ \text{kJ/(m}^3\text{\cdot K)}`$，相差 3,500 倍（4 ℃ 水对 0 ℃ 空气基准为 3,243 倍，导热系数 0.6089 对 0.026 W/(m·K) 为 23.4 倍，强迫对流换热系数约 3,000 对 100 W/(m²·K) 为 30 倍 [[14]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-AQKM3N_EN)）。同样按 15 ℃ 温升搬运 1 kW 热量，空气需 201.5 m³/h（118.6 CFM），40 ℃ 纯水仅需 0.96 L/min。

### 1.2 四条主流技术路线：RDHx、冷板 D2C、单相浸没与两相浸没

按液体是否直接接触发热器件及是否发生相变，工程路线分为间接液冷（后门换热器）与直接液冷（冷板式、浸没式）[[6]](https://www.opencompute.org/documents/cold-plate-cooling-loop-requirements-rev-2-pdf/)。

![四种液冷路线按液侧捕热率与改动深度分级](assets/07-liquid-cooling/fig-02.svg)

1. **后门换热器（RDHx，风-液间接液冷）**：在标准风冷机柜后门安装水冷盘管，服务器内部零液路改动，靠机身风扇（被动式）或门体自带风扇（主动式）吹过盘管，把机柜热排风在回流机房前降回冷通道温度 [[5]](https://datacenters.lbl.gov/sites/default/files/dc_compressorguide.pdf)。RDHx 供水高于露点即可无冷凝运行，适合 20–50 kW（乃至配合高风压设计扩展至更高功率）存量风冷机房改造，或作为冷板机柜回收剩余 10%–40% 风冷尾热的搭档。短板是热量仍需先跨过“芯片→空气”高热阻界面，解不了单颗千瓦芯片的局部热点。
2. **单相冷板直冷（D2C）**：将内有 50–500 μm 微通道的铜冷板涂覆导热界面材料（TIM）紧压在 CPU、GPU、HBM 与交换芯片上方，通入抑制去离子水或 25% 丙二醇水溶液（PG25）带走服务器 60%–90% 的热量（取决于接入液冷的部件数量），机柜式 L-L CDU 可支撑 40–80 kW 单柜 [[15]](https://download.se.com/files?p_Doc_Ref=SPD_WP133_EN&p_enDocType=White+Paper)，NVIDIA MGX 液冷机柜最高支持 120 kW [[18]](https://developer.nvidia.com/blog/building-the-modular-foundation-for-ai-factories-with-nvidia-mgx/)，同时保留 19 英寸或 ORv3 机架维护生态（另有少数两相微通道冷板方案，因背压与干度分配复杂较少用于超大规模集群）。Google 自 2018 年 TPU v3 起规模化部署冷板，至 2024 年底突破 1 GW 液冷容量：其演进从 TPU v3 的有盖封装（lidded）串联水路，升级为 TPU v4 的裸片直触凸台冷板（bare-die pedestal）、并联水路加机电主动流量调节阀 [[20]](https://hc2025.hotchips.org/assets/program/tutorials/HC2025.T1DCRacks.S3.Padilla.pdf)。NVIDIA GB200 NVL72 的 18 台 1RU 计算托盘与 9 台交换托盘全部采用液冷，机柜同时配 1,400 A 母线排 [[17]](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)；NVIDIA 另称 MGX 液冷机柜可为 Blackwell GPU 提供单柜最高 120 kW [[18]](https://developer.nvidia.com/blog/building-the-modular-foundation-for-ai-factories-with-nvidia-mgx/)。不过冷板并非通吃一切场景：Google 在总结 175 W 推理芯片 TPU v4i 时指出，液冷需把 TPU 放在若干相邻机柜中以分摊冷却基础设施，这对本就由多个相邻机柜组成的训练超算不是问题；而低延迟推理需要全球铺开，部分已满的机房难以腾出相邻机柜，因此推理芯片应保持风冷以便部署 [[19]](https://markgottscho.com/cv/papers/2021_NJouppi_ISCA.pdf)。
3. **单相浸没式液冷**：将拆除风扇的服务器浸入开口槽体（tub）或密封刀片箱体的介电碳氢合成油（GTL/PAO）或酯类油中，捕获 >95% 整机热量、单柜可超过 100 kW [[14]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-AQKM3N_EN)，省去服务器风扇 [[12]](https://www.opencompute.org/documents/ocp-base-specification-for-immersion-fluids-20221201-pdf/)。工程代价集中在流体物性与材料相容性：40 ℃ 合成碳氢油体积热容约 1.754 kJ/(L·K)（不足水的一半），动力黏度却在 4.2 mPa·s 以上，需换用宽齿距散热器；拔插维护需配行车与沥油盘；长期浸泡会使 PVC 线缆塑化剂析出硬化、橡胶密封件溶胀、普通硅脂冲刷流失，非气密光模块更会因油液渗入透镜间隙改变折射率而断连。
4. **两相浸没式液冷**：服务器浸入沸点约 50 ℃ 的氟化液密封箱体，靠芯片表面核态沸腾汽化潜热吸热（液侧捕热约 100%），蒸汽上升至顶部水冷冷凝盘管液化回滴，IT 侧无需循环泵，单柜功率密度可达 50–100 kW 乃至更高 [[14]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-AQKM3N_EN)。落地受三道硬约束限制：一是热流密度一旦越过临界热通量（CHF），芯片表面形成连续蒸汽膜（膜态沸腾）导致换热系数大幅跌落而瞬间过热；二是开盖维护时高密度氟化蒸汽易逸散损耗且部分介质全球变暖潜能值（GWP）高昂 [[12]](https://www.opencompute.org/documents/ocp-base-specification-for-immersion-fluids-20221201-pdf/)；三是环保法规收紧下，核心氟化液供应商 3M 于 2022 年 12 月宣布在 2025 年底前全面停产所有 PFAS 与氟化液产品 [[13]](https://news.3m.com/2022-12-20-3M-to-Exit-PFAS-Manufacturing-by-the-End-of-2025)，迫使行业重做替代介质认证。

### 1.3 百千瓦机柜的风液分担、流量算术与黏度代价

对单相冷板机柜，设总热负荷为 $`P_{\text{rack}}`$（kW），液冷捕热比例为 $`\alpha`$，则液侧带走 $`P_{\text{liq}} = \alpha P_{\text{rack}}`$，空气侧承担尾热 $`P_{\text{air}} = (1 - \alpha) P_{\text{rack}}`$。给定冷却液体积热容 $`\rho c_p`$（$`\text{kJ/(L\cdot K)}`$）与进出柜温差 $`\Delta T`$（℃），机柜所需冷却液流量 $`Q_{\text{liq}}`$（L/min）为：

$$Q_{\text{liq}} = \frac{60 \cdot P_{\text{liq}}}{\rho c_p \cdot \Delta T}$$

在 40 ℃ 平均温度下，纯水体积热容为 $`4.146\ \text{kJ/(L\cdot K)}`$，25% 丙二醇缓蚀液（PG25）按 `calc/07.py` 取 1,012 kg/m³ 与 3.94 kJ/(kg·K) 估算约为 $`3.987\ \text{kJ/(L\cdot K)}`$（OCP PG25 规范 [[9]](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/) 只规定组分、pH 与杂质限值，不给热物性数值）。当设计温差取 $`\Delta T = 10\ \text{℃}`$ 时，纯水与 PG25 单位热负荷流量系数分别为 1.45 与 1.50 L/(min·kW)；当温差放宽至 $`\Delta T = 15\ \text{℃}`$（NVIDIA 称 MGX 液冷母线排与分液器在 1400 A 负载下可把冷却液温差控制在 15 ℃ 以内 [[18]](https://developer.nvidia.com/blog/building-the-modular-foundation-for-ai-factories-with-nvidia-mgx/)），流量系数降至 0.96 与 1.00 L/(min·kW)，管网流量削减三分之一。代入 100 kW 与 120 kW 机柜（`calc/07.py` 可完整复算）：

- **100 kW 机柜（液风比 80:20，液侧 80 kW + 风侧 20 kW）**：$`\Delta T = 10\ \text{℃}`$ 时纯水与 PG25 流量为 115.8 与 120.4 L/min；$`\Delta T = 15\ \text{℃}`$ 时降至 77.2 与 80.3 L/min。剩余 20 kW 风冷尾热按 15 ℃ 空气温升计仍需 4,030 m³/h（2,372 CFM）风量，盲目撤除冷热通道隔离会导致后部光模块与电源过热。
- **120 kW 机柜（液风比 85:15，液侧 102 kW + 风侧 18 kW；及 120 kW 全液冷包络）**：85:15 工况在 $`\Delta T = 10\ \text{℃}`$ 下需纯水 147.6 L/min、PG25 153.5 L/min，在 $`\Delta T = 15\ \text{℃}`$ 下需纯水 98.4 L/min、PG25 102.3 L/min，18 kW 风侧尾热需 3,627 m³/h（2,135 CFM）风量；若按整柜 120 kW 全额液冷校核管网上限，$`\Delta T = 10\ \text{℃}`$ 下纯水与 PG25 分别为 173.6 与 180.6 L/min，$`\Delta T = 15\ \text{℃}`$ 下分别为 115.8 与 120.4 L/min。

![温差扩至 15 ℃，机柜冷却液流量降三分之一](assets/07-liquid-cooling/fig-03.svg)

同温差下 PG25 体积流量虽仅比纯水高 4.0%，但 40 ℃ 下 PG25 动力黏度约 1.45 mPa·s，超过纯水（0.65 mPa·s）两倍（20 ℃ 冷态下更达 2.86 对 1.00 mPa·s）。在 50–200 μm 微通道层流/过渡流区，沿程压降随黏度显著抬升；若直接套用纯水标定的快插与冷板压降曲线选泵，远端机柜便会欠流。工程上仍普遍选用浓度 ≥25% 的 PG25，核心目的是兼顾运输防冻（PG25 冰点约 -13 至 -10 ℃）与抑菌——OCP 指南提醒丙二醇浓度需维持在约 25% 及以上，否则可能出现微生物滋生 [[10]](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/)。

---

## 第 2 章 · CDU 与双回路耦合：一次侧 FWS、二次侧 TCS、板换端差与 ASHRAE W 等级

冷却分配单元（CDU）卡在建筑一次侧设施水系统（FWS）与机柜二次侧技术冷却水系统（TCS）之间，既保护 50 μm 微通道免受冷却塔泥沙与腐蚀离子侵害，也把单次破管的最大漏液量限制在封闭小环路内 [[8]](https://www.opencompute.org/documents/ocp-wp-l-lcdu-test-methodology-performance-rating-r1-pdf/)。

### 2.1 CDU 的五项职能、安装形态与水力故障域

一台标准 CDU 同时承担五项控制职能 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)：① 通过不锈钢板式换热器（液-液）或盘管（液-风）实现两侧零混水换热；② 采集环境温湿度算出露点 $`T_{\text{dp}}`$，调节一次侧比例阀使 TCS 供液温度恒定维持在 $`T_{\text{dp}} + 2\ \text{℃}`$ 以上（ASHRAE 推荐环境露点上限 15 ℃ 对应供液 ≥17 ℃，A1 与 A2 允许上限露点 17 ℃、21 ℃ 对应无保温管路供液 ≥19 ℃、23 ℃ [[3]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)）；③ 靠 N+1 变频泵维持供回水恒定压差（constant $`\Delta P`$），在单托盘拔出快插自封时自动降速防超压；④ 借助膨胀水箱定压排气（WP210 示例中 TCS 侧循环泵机外静压为 206 kPa [[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)）或通过真空泵维持亚大气压防漏；⑤ 集成微米级在线过滤与水质监测加药口。

现场部署主要在三类形态间权衡故障域与改造成本 [[15]](https://download.se.com/files?p_Doc_Ref=SPD_WP133_EN&p_enDocType=White+Paper)：

- **液-风（L-A）CDU**：免接大楼上下水管，把冷板热量经风扇排回机房空气再由精密空调带走，柜内式容量 20–40 kW、独立落地式上限约 60 kW，适合存量风冷机房小规模试水，但受限于机房原有总风冷冷量。
- **机柜式液-液（Rack L-L）CDU**：装在机柜内，单台 40–80 kW，直接接大楼 FWS 支管。优势是水力故障域锁定在单机柜内且支持整柜预制交付；代价是占用机架 U 位且百柜级一次侧阀门接口繁多。
- **整排落地式液-液（Row L-L）CDU**：立于列头或列间，单台容量从 300 kW 到 1 MW 以上，为多台机柜提供 TCS 环路（例如一台 300 kW CDU 可带 3 台 100 kW 柜或 10 台 30 kW 柜 [[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)）。例如 ORNL Frontier 超算用 25 台 1.6 MW CDU 带 74 台 400 kW 计算柜 [[24]](https://www.osti.gov/servlets/purl/3013860)；Google 则在一个 CDU 柜内并联 6 台模块化 mCDU 组成 5+1 冗余，支持在线热插拔更换故障模块 [[20]](https://hc2025.hotchips.org/assets/program/tutorials/HC2025.T1DCRacks.S3.Padilla.pdf)。落地式摊薄了单位千瓦造价，但将二次侧污染、主干管破裂与控制死锁的爆炸半径放大到了整排数兆瓦算力。

### 2.2 板换端差（ATD）算术与 ASHRAE W17–W+ / S30–S50 等级倒推

OCP L-L CDU 测试规范将逼近温差（Approach Temperature Differential, ATD，即板换端差）定义为二次侧供液温度减去一次侧进水温度 [[8]](https://www.opencompute.org/documents/ocp-wp-l-lcdu-test-methodology-performance-rating-r1-pdf/)：

$$\text{ATD} = T_{\text{TCS,sup}} - T_{\text{FWS,in}}$$

紧凑型板换的设计端差通常为 2–6 ℃（主流取 4 ℃ 基准 [[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)）。这条等式直接打通了 ASHRAE 两套水温分级：一次侧设施供水在 2011 年定义为 W1–W5 [[5]](https://datacenters.lbl.gov/sites/default/files/dc_compressorguide.pdf)，2021 年第 5 版按最高摄氏水温重命名并增设 W40，依次为 W17（2–17 ℃）、W27（2–27 ℃）、W32（2–32 ℃）、W40（2–40 ℃）、W45（2–45 ℃）与 W+（>45 ℃ 热回收），且规定正常工况下 IT 设备须在该等级最高水温上限保持 100% 满性能不降频 [[3]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)；二次侧进柜供液则划分为 S30（≤30 ℃）、S35、S40、S45、S50 五档 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)。

顺着温度链倒推（`calc/07.py` 第 3 节）：当高密加速卡与同封装 HBM 壳温上限收紧至 70 ℃，若按示意假设扣除 TIM、冷板热阻与节点内温升共 40 ℃，机柜入口要求满足 S30（$`T_{\text{TCS,sup}} \le 30\ \text{℃}`$）；再扣除 CDU 板换 4 ℃ 端差，一次侧最高进水温度即被压到 $`30 - 4 = 26\ \text{℃}`$，跌破 W32 门槛而落入 W27（≤27 ℃）。在夏季湿球温度偏高的地区，单靠冷却塔难以稳定直供 26 ℃ 冷水，机房只得保留冷机，或只在高密专区采用更低的 S 等级供液 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)。若运行期一次侧结垢使端差从 4 ℃ 恶化至 7 ℃，冷站就得把进水进一步压低到 23 ℃ 才能守住二次侧 30 ℃ 红线。这也解释了为何早期百瓦级超算（如德国 SuperMUC-NG 以 40–45 ℃ 进水实现制冷分项 PUE < 0.07 [[2]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Emergence-and-Expansion-of-Liquid-Cooling-in-Mainstream-Data-Centers_WP.pdf)）能以 W45 温水直冷为主、用余热驱动吸附式冷机并大幅减少机械制冷，而千瓦级 GPU 集群反而把一次侧水温拉回了 W32 与 W27。

![板换端差吃掉余量，S30 倒逼退回 W27](assets/07-liquid-cooling/fig-04.svg)

---

## 第 3 章 · 二次侧流体网络与水质工程：Manifold、UQD 快插、25–50 μm 过滤与电化学腐蚀

进入二次侧 TCS 后，冷却液流经列间干管、机柜垂直分液器（Manifold）、快插接头与微通道冷板。这里的失效很少源于单次过载，大多来自水力失衡、机械侧向力与电化学腐蚀的缓慢累积。

### 3.1 机柜分液器（Manifold）水力均衡与 UQD / UQDB 快插力学

机柜分液器竖直安装在机柜后部，向 18–42 个托盘分配冷却液。为防止近端托盘抢水、远端缺水，干管需放大截面积降流速或采用同程 Z 型布置；同一 TCS 环路内若混插不同流阻机型或留有空槽位而未加装定阻假负载旁通，低流阻支路会分流抽干高功率节点的流量 [[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)。

分液器与托盘之间通过无滴漏快插连接。OCP《Universal Quick Disconnect (UQD) Design Specification v2.0.0》定义了手动 UQD 与盲插自对齐 UQDB 两类接口及 UQD02–UQD08 四档规格 [[7]](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)：最大工作压力统一为 6.89 bar(g)（100 psi），最小爆破压力为 20.68 bar(g)（300 psi），插拔寿命 ≥5,000 次（存放 5 年后服役 10 年）；纯水额定流量依次为 2.27、6.44、11.36、17.79 L/min，单次断开残液滴漏上限为 0.02、0.03、0.04、0.07 mL。现场运维需重点防范三类机械失效：

- **盲插累计啮合力与半锁紧节流**：UQDB 插头须内置自对齐（SA），径向容差为 1.00 mm，规范同时建议把插合进入角度控制到最小；插合力随管内水压线性增长——单只 UQD08 零压最大插合力为 135 N，在 2.76 bar 带压下升至 201.2 N，6.89 bar 满压下达 300.4 N [[7]](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)。GB200 NVL72 全柜盲插累计啮合力高达 6,000 磅（约 26.7 kN），机架为此增焊逾 100 磅钢材加固导轨 [[17]](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)；若推入托盘时锁扣未压到底，快插可能处于“外圈已密封不漏液、内阀芯仅半开”的隐蔽节流状态。
- **带压热插拔冲脱密封圈（Seal Washout）**：带流插拔瞬间，阀芯微缝高速射流易将沟槽内 O 型圈吹出咬断，需确认接头通过 2 倍额定流量带压插拔测试 [[7]](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)。
- **充液软管悬垂侧向力（Sideload）**：手动 UQD 尾部的 EPDM 软管若无垂直理线架承托，自重弯矩会把正圆密封圈长期挤成椭圆引发慢渗 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)。

### 3.2 水质双轨边界、PG25 缓蚀化学与异种金属电偶腐蚀

ASHRAE TC 9.9 指出，TCS 回路水质的一个重要问题来源是误用水质建议，例如把一次侧 FWS 水质标准套到二次侧 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)。合并 ASHRAE TC 9.9（2019 勘误与 2024 公报）及 OCP CDU/PG25 规范 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)[[9]](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)，两侧关键控制门槛均相差一个数量级：颗粒过滤精度上，一次侧为 300–500 μm（CDU 入口 ≤200 μm），二次侧收紧至 ≤50 μm（优选 ≤25 μm）；pH 控制范围上，一次侧为 7.0–9.0，二次侧抑制水为 8.0–9.5（PG25 出厂为 7.5–10.5）；总硬度（CaCO3）从 <200 ppm 压至 <20 ppm；氯离子 / 硫酸根从 <50 / <100 ppm 压至 <5 / <10 ppm；硫化物从 <10 ppm 压至 <1 ppm；细菌总数从 <1,000 CFU/mL 压至 <100 CFU/mL；蒸发残渣从 <500 ppm 压至 <50 ppm。

![二次侧水质与过滤门槛比一次侧严格一个数量级](assets/07-liquid-cooling/fig-05.svg)

围绕水化学管理，现场有三条高频踩坑路径：

1. **直接加注或补加纯去离子水（DI Water）**：高纯去离子水缺缓冲碱度，溶入空气中二氧化碳后迅速酸化并主动溶出铜、铁离子剥蚀钝化层；日常液位下降若反复补纯水，更会把 PG25（含 25%–28% 医药级丙二醇及由供应商自定配方的缓蚀剂，禁用易结凝胶垢的硅酸盐 [[9]](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)）稀释到临界缓蚀浓度以下，加速局部点蚀 [[10]](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/)。
2. **铜铝混装电偶腐蚀与焊缝贫铬点蚀**：二次侧合格湿润金属限于紫铜、低锌黄铜与 304/316L 不锈钢。铜的阳极指数为 0.35 V，铝合金高达 0.75–0.95 V（镀锌钢 1.20 V），铜铝阳极指数差至少 0.4 V，Schneider WP210 据此建议 TCS 回路避免使用铝与镀锌钢[[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)；微量溶解 $`\text{Cu}^{2+}`$ 随水迁移沉积在铝表面即构成微原电池蚀穿铝壁，生成的氢氧化铝絮体直接糊死 50 μm 微通道。不锈钢件经焊接等高温加工后需按 ASTM A380/A967 做钝化以恢复保护层 [[8]](https://www.opencompute.org/documents/ocp-wp-l-lcdu-test-methodology-performance-rating-r1-pdf/)，否则焊缝更易点蚀。
3. **冲洗药剂残留与橡胶老化**：投运前碱洗除油后若未用高纯水彻底顶替排净，残留表面活性剂会在叶轮剪切下起泡气蚀，残留氧化性杀菌剂则会破坏 PG25 缓蚀剂 [[10]](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/)。

### 3.3 微米级主旁路过滤与 `Flow / ΔP` 堵塞预警

针对 50–100 μm 微通道，滤芯除满足孔径（取最小通道尺寸的 1/2 至 1/10）外，还需满足 ISO 16889 过滤比 $`\beta_x \ge 75`$（单次捕获率 $`\eta = (1 - 1/\beta_x) = 98.67\%`$）乃至 $`\beta_x \ge 200`$（99.50%）[[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)。为兼顾低压降与高洁净度，OCP 指南 Rev 2.0 建议持续分出 5%–15% 循环流量走旁路过滤，全流量在线过滤则用可不停机换芯的双联滤器，并指出 CDU 内常另配 25 或 50 μm 在线滤芯 [[10]](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/)；2022 年的 Rev 1.0 曾把旁路精度目标定为 <5 μm。由于定压差水泵会在滤芯渐进脏堵时自动提速掩盖流量下滑，监控侧需跟踪归一化流导 $`\text{Flow} / \Delta P`$ 或滤芯前后压差 `DeltaLiquidPressurekPa`，在比值较基线衰减 15%–20% 时提前在线切芯。

![二次侧失流与微渗漏集中发生在四类物理薄弱点](assets/07-liquid-cooling/fig-06.svg)

---

## 第 4 章 · 漏液检测、负压防漏与秒级失流时间常数

液冷系统的实时保护围绕漏液与失流两类快变事件展开：前者要在止漏速度与误杀算力之间找平衡，后者则直接对抗秒级热力学极限。

### 4.1 直接检漏、间接检漏与负压防漏系统

OCP 漏液检测与干预白皮书梳理了互补传感体系 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)：

- **直接检漏（接触导电传感）**：在接水盘、分液器底部与地板沟槽铺设 2 线（非定位）或 4 线（电阻分压米级定位）检漏绳。其盲区有三：对绝缘浸没油/氟化液无效；气流吹偏滴落轨迹时漏检；更隐蔽的是慢速微渗蒸发盲区——热管面使渗液中水分迅速蒸发，仅留不导电的黏稠丙二醇膜与荧光染色剂结晶（OCP PG25 为此要求添加高对比度检漏染料供目视巡检 [[9]](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)），检漏绳不会报警，只能靠补液量与液位趋势发现（OCP 白皮书同时指出这类慢渗多半也不会损坏 IT 设备）。
- **间接检漏（系统参量监测）**：监测 CDU 膨胀水箱液位缓降、自动补液计数、回路压差突变及光电全反射折射率探头（兼容绝缘油），可在检漏绳因水分蒸发而漏报的慢渗场景下补盲 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)。
- **负压防漏系统（LPS）**：利用真空泵把机柜侧回路维持在略低于大气压的亚大气压区间；管路开裂时外部空气向内倒吸并由气液分离器排出，避免液体外喷短路主板 [[15]](https://download.se.com/files?p_Doc_Ref=SPD_WP133_EN&p_enDocType=White+Paper)，但驱动压差上限受大气压制约，大破口进气过多仍会引发气阻失流。

### 4.2 漏液联动分级与快关电磁阀的水锤（Water Hammer）陷阱

检漏告警触发后的自动干预需严格限定爆炸半径与阀门动作时间 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)：托盘内漏液优先由节点 BMC 执行单机断电去激励（爆炸半径 1 台节点）；机柜支路水隔离则切忌采用毫秒级瞬时闭合的先导式电磁阀。按儒可夫斯基水锤方程 $`\Delta P = \rho \cdot a \cdot \Delta v`$ 复算（`calc/07.py` 第 5 节）：40 ℃ PG25（$`\rho = 1,012\ \text{kg/m}^3`$）在刚性干管内以 $`v = 2.0\ \text{m/s}`$ 流动、压力波速取 $`a = 1,200\ \text{m/s}`$ 时，瞬时截流激起的压力跃升达 $`\Delta P \approx 24.3\ \text{bar}`$，远超 UQD 快插 6.89 bar 最大工作压力并越过 20.68 bar 最小爆破压力 [[7]](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)，足以冲爆同排健康机柜的密封圈。若单探头凝露误报直接联锁停运整排列头 CDU，不仅会导致 10+ 台正常机柜集体掉线，未先下电的满载芯片更会瞬间煮沸冷板内滞留液引发蒸汽超压。正确联锁次序是：先切流并关断故障域服务器电源，再以秒级摆动时间缓慢关闭电动球阀或蝶阀。

![自动干预要在止漏速度与水锤掉柜风险间取平衡](assets/07-liquid-cooling/fig-07.svg)

### 4.3 失流后的秒级温升时间常数：实测 23 秒与千瓦芯片 3.1 秒算例

液冷芯片卸掉了沉重的风冷翅片塔，一旦循环泵掉电或阀门卡死造成零流量断流，热量只能由硅片、薄铜底板与十几毫升滞留液就地吸收。Alkharabsheh 等人在《ASME Journal of Electronic Packaging》（2018）发表了 160 W TDP 服务器 CPU（15% 丙二醇冷却，液侧带走 75.1% 功耗，降频线 87.0 ℃）的双泵全停实测基准 [[21]](https://doi.org/10.1115/1.4039137)：

- **45 ℃ 供液满载断流**：初始结温 61.1 ℃，断流后仅 23 s 即触及 87.0 ℃ 强制降频，平均升温 1.13 ℃/s，且高温漏电流使降频前芯片总功耗额外上涨 6%（25% 负载下上涨 10%，56 s 降频）。
- **20 ℃ 供液满载与单泵部分失流**：20 ℃ 供液初始结温 46.0 ℃，于 34 s 触及 87.0 ℃ 降频；而仅停单泵使流量降至 68%（1.1 降至 0.75 L/min）时，稳态结温仅微升 0.7 ℃ 至 61.8 ℃，印证真正致命的是零流量断流而非温和减流 [[21]](https://doi.org/10.1115/1.4039137)。

外推至当代高密加速卡（取硅裸片与 HBM 15 g、受热铜冷板核心 250 g、滞留 PG25 12 mL，合计局部等效热容 $`C_{\text{th}} = 154.7\ \text{J/K}`$ 示意参数，复算见 `calc/07.py` 第 4 节）：700 W GPU 断流绝热温升速率为 4.52 ℃/s，从 65.0 ℃ 出发经 2 s 74.0 ℃、4 s 83.1 ℃，4.4 s 即撞上 85 ℃ 降频线（6 s 85.2 ℃、10 s 85.7 ℃、15 s 86.4 ℃、23 s 87.4 ℃、34 s 88.8 ℃，无降频下 6.6 s 达 95 ℃ 热关断）；1,000 W GPU 温升速率达 6.46 ℃/s，2 s 升至 77.9 ℃，仅 3.1 s 即触发 85 ℃ 降频（4 s 85.1 ℃、6 s 85.5 ℃、10 s 86.1 ℃、15 s 86.9 ℃、23 s 88.2 ℃、34 s 90.0 ℃，无降频 4.6 s 达 95 ℃ 热关断，芯片热节流回路见 [CTL-18](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)）。

![冷板断流按秒升温，千瓦芯片 3.1 秒触及降频](assets/07-liquid-cooling/fig-08.svg)

这 3.1–4.4 秒窗口远短于柴发 10–30 秒并网时间（见 [FAC-02](./02-ups-generator.md)），直接要求：① CDU 与关键水泵双路接入 UPS；② 循环泵采用并联均担的主动热备（Active Redundancy），避开冷备起泵曾实测到的 27 ℃ 水温跳变 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)；③ 监控平台打通 DMTF Redfish 液冷标准（DSP2064 v1.2.0），实时轮询 `/redfish/v1/ThermalEquipment/CDUs` 下的供回水温、泵速、`Reservoirs`、`Filters`（`DeltaLiquidPressurekPa`）及 `/redfish/v1/Chassis/{id}/LeakDetectors`（`CriticalReactionType`）[[22]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2064_1.2.0.pdf)。

---

## 第 5 章 · 典型故障与公开事故：软管裂纹跨柜停机、超算冷却退化与百亿亿次水路控制滞后

### 5.1 【公开事故】OVHcloud 巴黎 P19 数据中心，2017-06-29：水冷软管开裂波及邻柜风冷存储，中断近 29 小时

OVHcloud 巴黎 P19 机房采用“70% 水冷 + 30% 空调”架构。据官方复盘报告，一套承载虚拟主机数据库、含双活控制器与 96 块 SSD 的纯风冷存储柜，2012 年因风冷专房未完工被临时混放在 3 号水冷机房，紧挨水冷服务器运行了五年 [[23]](https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/)。2017 年 6 月 29 日 18:48（06-29 18:48），水冷回路一根柔性塑料软管开裂，冷却液喷入邻侧风冷存储柜引发短路停机；恰逢内部语音告警系统 MARCEL 当日刚做多语言版本升级，软件缺陷导致现场未响起语音播报，首名技术员在检测到漏液 11 分钟后才进入 3 号机房，06-29 18:59 到场后召集现场团队处置，尝试重启阵列失败。21:25 团队决定双线并行：A 线联系厂商继续抢救阵列，22:45 从 Roubaix 调一台同型号阵列，次日 04:30 运抵巴黎、06:00 换完盘、07:00 开机后磁盘可识别但数据仍不可访问；B 线连夜把每日备份的恢复流程脚本化，06-30 03:00 开始从模板克隆虚拟机、先以只读方式恢复数据库，09:00 恢复 20% 实例，15:00 因抢救阵列希望渺茫改回读写，23:40 第 99 个实例恢复完成，距漏液约 28 小时 52 分钟（OVH 自述客户服务中断“近一天”），影响虚拟主机总流量的 4.3%（5 万余个站点）[[23]](https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/)。

![OVH 水冷管裂波及风冷存储，中断近 29 小时](assets/07-liquid-cooling/fig-09.svg)

### 5.2 【公开事故】美国国家大气研究中心（NCAR）Cheyenne 超算，2023：交换机失冷引发 IB 丢包与 CDU 掉柜

水冷系统进入服役末期后，水路故障会直接跨层表现为高速网络异常与整柜离线。2023 年 6 月，NCAR 5.34 PFLOPS 水冷超算 Cheyenne 因冷却系统问题损坏两台 InfiniBand 交换机，大规模作业失败率上升，报出 `Transport retry count exceeded on mlx5_0:1/IB` 等错误或无输出挂起；NCAR 表示更换需要全系统停机、由厂商维修，预计 3–5 天、最早三周后进行，期间建议用户推迟大节点数作业，250 节点以内的作业可用 `#PBS -l place=group=rack` 落在同一机柜以减轻影响 [[25]](https://arc.ucar.edu/articles/479)。同年 11 月感恩节假期，Cheyenne 一台冷却分配单元（CDU）发生故障，两个机柜的计算节点随之离线等待维修；NCAR 预计最早 12 月第一周恢复满容量，此时距该机退役已不到一个月 [[26]](https://arc.ucar.edu/articles/572)。

### 5.3 【公开事件·审计报告】慢渗盲区与 18 MW 功率摆动：白皮书中的匿名实验室经验与 ORNL Frontier 的冷却控制设计

这一节的两段材料都不是事故复盘：前一段出自 OCP 的行业白皮书，实验室没有具名；后一段出自 Frontier 的设计论文，讲的是控制设计，不是故障。

OCP 冷板漏液检测白皮书记述，美国某国家实验室早期液冷系统从未触发地板检漏绳告警，却持续出现非计划补液；对设施做深入排查后才定位到分液器使用的廉价 O 型圈持续渗漏，渗漏量不足以触发设施检漏系统；整改是换用另一种材质的 O 型圈、把检漏绳移到更靠近潜在漏点的位置并由 2 线改为 4 线定位绳，在地板下分液器处加装 LED 灯带以便目视发现小渗漏；另一套因软管悬垂侧向力引起的快插渗漏则在加装理线托架消除弯矩后自行回弹止漏 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)。在百兆瓦尺度上，ORNL Frontier 超算（74 台 400 kW 液冷柜共 29.6 MW、25 台 1.6 MW CDU，对接无冷机 W32 高温水环路与 20 台冷却塔）要求任意 5 分钟内 CDU 一次侧进水波动不超过 ±3 ℃；但单个应用可扩展到整机运行，瞬时功率摆动可超过 18 MW，连 LINPACK 启动时都会引起功率骤变，叠加春秋季辅助柜 RDHx 在 19.4 ℃ 阈值切流抽走 20%–30% 流量，与厂房管网 3–5 分钟输运延迟发生时间尺度冲撞 [[24]](https://www.osti.gov/servlets/purl/3013860)。Frontier 的控制逻辑用 15 分钟滚动均值决定冷却塔投切，按供水温度偏差分步重置冷却塔水泵的压力设定点，并在地板下 HTWS 环路末端设旁通阀，压力在数秒内快速上升时打开以防水锤；论文同时说明，RDHx 切换带来的流量波动至今未观察到对 Frontier 性能有负面影响。

### 5.4 【示意】盲插快插半锁紧叠加主滤芯渐进脏堵，诱发单托盘秒级过热降频

以下为按机制构造的示意场景，数字为算例。

某 120 kW 整柜液冷训练机柜（18 台计算托盘，单盘液冷负荷 5.5 kW，40 ℃ PG25，列头 CDU 定压差 150 kPa，主路 25 μm 滤芯）运行半年后，补液带入的微量施工胶屑使主滤芯压差从 18 kPa 爬升至 62 kPa；因看板未监控滤芯后净压差与 `Flow / ΔP`，各托盘流量暗中从 5.5 L/min 退化至 3.9 L/min，满载稳态 GPU 结温从 63 ℃ 抬高到 74 ℃。夜间换光模块回插第 7 槽位托盘时，导轨锁扣未压到底，尾部 UQDB 停在“外圈密封不漏、内阀芯仅开 35%”的高阻状态，叠加低压差后流量跌破 0.6 L/min，AllReduce 满载拉起瞬间单卡 700 W 以 4.52 ℃/s 升温，2.4 s 内撞上 85 ℃ 降频墙拖慢整组 512 卡同步训练（见 [SYS-18](https://zyaochen.github.io/sre-system/18-ai-node-architecture/)）。因无外部漏液，`LeakDetector` 全程正常；值班 SRE 对比同柜 18 盘冷板出液温度离群值与 CDU `DeltaLiquidPressurekPa` 后，在线切至备用洁净滤芯并重新锁死第 7 槽位导轨，流量与结温随即恢复基线。

---

## 第 6 章 · Runbook：液冷回路投运验收、日常巡检与漏液失流应急处置

- [ ] **分段保压与无泡沫置换冲洗验收**：核对冷板 IEC 62368-1 倍压记录及现场二次侧管路 ASME B31.3 的 1.5 倍设计压力保压零压降报告；高纯水循环冲洗至电导率、浊度达标且摇瓶无清洗剂泡沫后，直接用正式 PG25 或抑制水顶替排空，不留纯水死水段（见 [FAC-14](./14-burn-in-acceptance.md)）[[10]](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/)。
- [ ] **湿润材料清单（Wetted BOM）电化学审查**：逐项核查 TCS 回路接触流体的金属与密封件，确认无裸铝与铜混装（消除 >0.4 V 阳极指数差），不锈钢现场焊缝具备酸洗钝化记录，O 型圈与软管具备选定冷却液浸泡相容报告 [[16]](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)（OCP 弹性体浸泡试验的典型条件为 65–85 ℃、6 周 [[10]](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/)）。
- [ ] **UPS 双路供电与泵组主动热备实测**：确认 CDU 及关键一次侧水泵全部接入 UPS 母线；验证 N+1 循环泵运行于并联均担主动热备（Active Redundancy）状态，模拟拔除单泵电源时 TCS 供液温升波动 <2 ℃（建议验收值），规避冷备自投 27 ℃ 温跃 [[4]](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)。
- [ ] **机房露点追踪与防凝露裕度校核**：实测机房最潮湿点露点 $`T_{\text{dp}}`$，确认 CDU 二次侧供液温度恒满足 $`T_{\text{TCS,sup}} \ge T_{\text{dp}} + 2\ \text{℃}`$（A1 满湿无保温管段 ≥19 ℃），并验证除湿故障露点抬升时一次侧比例阀能自动关小抬高供液温度 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)。
- [ ] **UQD / UQDB 锁止到位与软管零侧向力检查**：托盘维护回插后确认手动 UQD 锁套回拉无位移、盲插导轨锁扣压紧到底；核查后部软管大于最小弯曲半径且由垂直理线架承托重量，接头根部无荧光染料结晶残迹 [[7]](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)。
- [ ] **10%–40% 风冷尾热风量复核**：按冷板机柜剩余风侧热负荷（如 100–120 kW 柜残留 18–20 kW 尾热需 3,627–4,030 m³/h 冷风）复核精密空调或 RDHx 供风与盲板完整性，防止光模块与电源局部过热 [[15]](https://download.se.com/files?p_Doc_Ref=SPD_WP133_EN&p_enDocType=White+Paper)。
- [ ] **Redfish 液冷遥测、板换端差与滤芯压差监控**：分钟级轮询 DMTF DSP2064 接口（见 [FAC-16](./16-firmware-bmc-fleet.md)）采集端差 ATD、液位及滤芯压差：
  ```bash
  curl -sk -u "$BMC_USER:$BMC_PASS" \
    https://<cdu-bmc>/redfish/v1/ThermalEquipment/CDUs/1/Filters/1
  curl -sk -u "$BMC_USER:$BMC_PASS" \
    https://<node-bmc>/redfish/v1/Chassis/1/LeakDetectors
  ```
  当端差较设计值（如 4 ℃）恶化超 +2 ℃，或 25–50 μm 主滤芯压差上升致 `Flow / ΔP` 下滑超 15% 时（两个阈值为建议值，DSP2064 只定义遥测字段），在线切换备用滤芯并检查 <5 μm 旁路滤芯 [[22]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2064_1.2.0.pdf)。
- [ ] **储液罐液位周趋势预警与季度水样化验**：将膨胀水箱液位连续 7 天缓降设为慢渗二级告警；每季度取样检测折光率（PG 浓度 ≥25%）、pH（8.0–9.5 或 PG25 7.5–10.5）、氯离子（<5 ppm）、硬度（<20 ppm）与细菌（<100 CFU/mL），补液统一采用同型预稀释原液 [[9]](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)。
- [ ] **异构设备物理分房与告警升级端到端拨测**：排查确认正压液冷机柜邻侧及下方未混放核心风冷存储阵列或配电柜；每次监控或语音电话网关变更后，用试片实测触发检漏探头，验证告警在约定时限内（建议 60 秒）声光与值班电话双通道响铃 [[23]](https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/)。
- [ ] **万卡作业启停斜率与一次侧水温包络协同**：对十兆瓦级集群，校核任意 5 分钟内 CDU 一次侧进水波动 ≤±3 ℃，冷站按 10–15 分钟滚动均值投切冷塔，配合调度器分批启停大作业以平滑功率跳变 [[24]](https://www.osti.gov/servlets/purl/3013860)。
- [ ] **单点漏液“先电后水、慢关防锤”处置**：收到机箱或机柜漏液告警后，先摘除该故障域算力并经 BMC 断电，再以数秒以上慢速行程关闭分支电动球阀（避开快关电磁阀 24.3 bar 水锤），保持同排健康机柜 CDU 持续供液 [[11]](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)。
- [ ] **突发零流量失流秒级止损**：监测到流量归零且芯片结温以 >2 ℃/s 爬升时，前 3 秒靠硬件热节流与功率封顶压制温升，10 秒内备泵仍未恢复流量则带外批量挂起任务并紧急下电，防止残余满载把冷板滞留液烧沸超压 [[21]](https://doi.org/10.1115/1.4039137)。

---

## 延伸阅读

- 📎 [FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、旁通与回流、热点是怎么长出来的](./05-air-cooling-airflow.md)：冷板机柜留下的 10%–40% 风冷尾热仍受冷热通道压差与回流支配。
- 📎 [FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)：一次侧 W17–W45 水温上限如何映射到室外设计湿球温度与自然冷却切换。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：从本篇芯片冷板的秒级热容延伸至机房空气与蓄冷罐（TES）的分钟级缓冲。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：列头 CDU 共用环路及水冷柜与风冷存储同房混放构成的共因故障域。
- 📎 [FAC-14｜硬件机群｜烧机、负载箱与投运验收（IST）：把早期失效留在上线前](./14-burn-in-acceptance.md)：液冷管网冲洗洁净度验收、假负载热测试（TTV）与整排联调。
- 📎 [FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)：百千瓦机柜另一半的 1,400 A 母线排、Power Shelf 与电网冲击改造。
- 📎 [FAC-20｜AI 设施｜能效与水效：PUE、WUE、余热回收与算力碳足迹算术](./20-efficiency-sustainability.md)：温水液冷削减风扇功耗与冷却塔蒸发耗水、对接区域供暖的全站核算。
- 📎 [CTL-17｜功率封顶控制环](https://zyaochen.github.io/sre-control/17-power-capping-control/) 与 [CTL-18｜GPU 功率与热节流](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)：软件功率封顶与硬件毫秒级热节流在失流或水温漂移时的协同。
- 📎 [SYS-20｜GPU 集群 SRE](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/) 与 [OBS-18｜GPU 与 RDMA 硬件遥测](https://zyaochen.github.io/sre-observability/18-gpu-rdma-hardware-telemetry/)：冷却退化诱发 IB 重传与整柜掉线时的作业容错及带外遥测关联。

---

## 参考文献

[1] ASHRAE TC 9.9. Water-Cooled Servers: Common Designs, Components, and Processes (White Paper, 2019, incl. Oct 2019 Errata) [https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/WhitePaper_TC099-WaterCooledServers.pdf)

[2] ASHRAE TC 9.9. Emergence and Expansion of Liquid Cooling in Mainstream Data Centers (White Paper, 2021) [https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Emergence-and-Expansion-of-Liquid-Cooling-in-Mainstream-Data-Centers_WP.pdf](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Emergence-and-Expansion-of-Liquid-Cooling-in-Mainstream-Data-Centers_WP.pdf)

[3] ASHRAE TC 9.9. 2021 Equipment Thermal Guidelines for Data Processing Environments — Reference Card, Fifth Edition Revised and Expanded (2021/2024) [https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)

[4] Tom Davidson, David Quirk, Justin Seter, Dustin Demetriou. Liquid Cooling: Resiliency Guidance for Cold Plate Deployments (ASHRAE Journal Summary of TC 9.9 Technical Bulletin, Dec 2024) [https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf](https://dlbassociates.com/publications/2024-12-liquid-cooling-resiliency-cold-plate-deployments-a4fb5a13b968.pdf)

[5] William Tschudi. Guide to Minimizing Compressor-based Cooling in Data Centers (Lawrence Berkeley National Laboratory / U.S. DOE FEMP, 2013) [https://datacenters.lbl.gov/sites/default/files/dc_compressorguide.pdf](https://datacenters.lbl.gov/sites/default/files/dc_compressorguide.pdf)

[6] Open Compute Project. Cold Plate Cooling Loop Requirements, Revision 2 (2021) [https://www.opencompute.org/documents/cold-plate-cooling-loop-requirements-rev-2-pdf/](https://www.opencompute.org/documents/cold-plate-cooling-loop-requirements-rev-2-pdf/)

[7] Open Compute Project. Cooling Environments: Cold Plate Sub-Project Design Specification — Universal Quick Disconnect (UQD), Version 2.0.0 (2026) [https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)

[8] Open Compute Project. Liquid to Liquid CDU Test Methodology and Performance Rating, Revision 1.0 (2024) [https://www.opencompute.org/documents/ocp-wp-l-lcdu-test-methodology-performance-rating-r1-pdf/](https://www.opencompute.org/documents/ocp-wp-l-lcdu-test-methodology-performance-rating-r1-pdf/)

[9] Open Compute Project. Base Specification for Single-Phase Propylene Glycol-Based Cold Plate Coolants (PG 25), Version 1.0.0 (2026) [https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)

[10] Open Compute Project. Guidelines for Using Propylene Glycol-Based Heat Transfer Fluids in Liquid Cooled Racks, Revision 2.0, Version 1.0.0 (Sep 2026) [https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-liquid-cooling-racks/)

[11] Open Compute Project ACS Cold Plate Sub-Project. Leak Detection and Intervention White Paper, Revision 1.0 (2021) [https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf](https://www.vertiv.com/globalassets/documents/white-papers/acs_cold_plate__leak_detection_and_intervention_white_paper_329948_0.pdf)

[12] Open Compute Project. Base Specification for Immersion Fluids, Revision 1.0 (2022) [https://www.opencompute.org/documents/ocp-base-specification-for-immersion-fluids-20221201-pdf/](https://www.opencompute.org/documents/ocp-base-specification-for-immersion-fluids-20221201-pdf/)

[13] 3M Company. 3M to Exit PFAS Manufacturing by the End of 2025 (Official Press Release, Dec 20, 2022) [https://news.3m.com/2022-12-20-3M-to-Exit-PFAS-Manufacturing-by-the-End-of-2025](https://news.3m.com/2022-12-20-3M-to-Exit-PFAS-Manufacturing-by-the-End-of-2025)

[14] Tony Day, Paul Lin, Robert Bunger. Liquid Cooling Technologies for Data Centers and Edge Applications, White Paper 265 (Schneider Electric, 2019) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-AQKM3N_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-AQKM3N_EN)

[15] Paul Lin, Robert Bunger, Victor Avelar. Navigating Liquid Cooling Architectures for Data Centers with AI Workloads, White Paper 133 Version 2.1 (Schneider Electric, 2025) [https://download.se.com/files?p_Doc_Ref=SPD_WP133_EN&p_enDocType=White+Paper](https://download.se.com/files?p_Doc_Ref=SPD_WP133_EN&p_enDocType=White+Paper)

[16] Maria A. Torres Arango, Victor Avelar, Stefano Lena, David McGlocklin. Direct Liquid Cooling System Challenges in Data Centers, White Paper 210 Version 1 (Schneider Electric, 2025) [https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf](https://media.datacenterdynamics.com/media/documents/WP210_V1_EN.pdf)

[17] Amr Elmeleegy. NVIDIA Contributes NVIDIA GB200 NVL72 Designs to Open Compute Project (NVIDIA Technical Blog, Oct 15, 2024) [https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)

[18] Ivan Goldwasser, Martin Hsu, Harry Petty. Building the Modular Foundation for AI Factories with NVIDIA MGX (NVIDIA Technical Blog, May 16, 2025) [https://developer.nvidia.com/blog/building-the-modular-foundation-for-ai-factories-with-nvidia-mgx/](https://developer.nvidia.com/blog/building-the-modular-foundation-for-ai-factories-with-nvidia-mgx/)

[19] Norman P. Jouppi et al. Ten Lessons From Three Generations Shaped Google's TPUv4i: Industrial Product (ISCA 2021) [https://markgottscho.com/cv/papers/2021_NJouppi_ISCA.pdf](https://markgottscho.com/cv/papers/2021_NJouppi_ISCA.pdf)

[20] Jorge Padilla, Madhu Iyengar. Evolution of Google's IT Liquid Cooling: From Prototype to 1GW Scale and Beyond (Hot Chips 2025 Tutorial, Aug 24, 2025) [https://hc2025.hotchips.org/assets/program/tutorials/HC2025.T1DCRacks.S3.Padilla.pdf](https://hc2025.hotchips.org/assets/program/tutorials/HC2025.T1DCRacks.S3.Padilla.pdf)

[21] Sami A. Alkharabsheh, Udaya L. N. Puvvadi, Bharath Ramakrishnan, Kanad Ghose, Bahgat G. Sammakia. Failure Analysis of Direct Liquid Cooling System in Data Centers (ASME Journal of Electronic Packaging 140(2):020902, 2018) [https://doi.org/10.1115/1.4039137](https://doi.org/10.1115/1.4039137)

[22] Distributed Management Task Force. Redfish for Liquid Cooling Equipment, DSP2064 Version 1.2.0 (2026) [https://www.dmtf.org/sites/default/files/standards/documents/DSP2064_1.2.0.pdf](https://www.dmtf.org/sites/default/files/standards/documents/DSP2064_1.2.0.pdf)

[23] OVHcloud. Hébergements web : retour sur l'incident du 29 juin 2017 (Official Postmortem, Jul 2017) [https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/](https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/)

[24] David Grant, Chris DePrater, Natalie Bates, David J. Martinez, Luca Bortot, Ryan E. Grant. Providing Thermal Stability for an Exascale Supercomputer: A Case Study of Frontier's Cooling System (U.S. DOE OSTI Technical Report 3013860, 2026) [https://www.osti.gov/servlets/purl/3013860](https://www.osti.gov/servlets/purl/3013860)

[25] NSF NCAR ARC Daily Bulletin. Degraded Cheyenne network performance requiring near-term maintenance (Jun 5, 2023) [https://arc.ucar.edu/articles/479](https://arc.ucar.edu/articles/479)

[26] NSF NCAR ARC Daily Bulletin. As Cheyenne limps to the finish line, move to Derecho now! (Nov 29, 2023) [https://arc.ucar.edu/articles/572](https://arc.ucar.edu/articles/572)

---

上一篇：[FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md) · [目录](./README.md) · 下一篇：[FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)
