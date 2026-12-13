# FAC-22｜索引｜设施工程算术速查：七组公式、适用条件与复算脚本

> **一句话**：前 20 篇正文里用到的设施算式收成七组、33 个子命令，都在 `tools/arith.py` 里；每条公式写明出处、成立的前提、正文里哪个案例让它失效，以及一行可以复跑的命令。
>
> 🎯 **这篇文档解决什么问题**：容量评审时常见四个反直觉现象。2N 两路各自独立时年停机 0.43 分钟，共因只占单路故障的 1% 就升到 5.15 分钟；三路分布式冗余每路带到 70%，失去一路后幸存者是 105%；10 kW 机柜漏掉一半冷风，空调风机功耗是原来的 8 倍；年负载增长 30%、交付周期 5 年时，利用率到 26.9% 就要启动下一期。
>
> 使用方式：第 1–7 章按组列公式、适用条件、真实终端输出和对应正文篇；第 8 章是脚本约定与常见误用；容量与参数评审时直接翻到第 9 章的核对清单。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **冗余的上限由共因决定**：单路年停机 472.9 分钟的供电路径，两路独立并联是 0.43 分钟；按 NUREG/CR-5485 的 β 因子模型[[1]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)，β = 5% 时 2N 是 24.03 分钟，加第三路做成三取一也只降到 23.65 分钟，冗余增益停在 $`1/\beta`$ 附近。
- **负载率按失去一路以后算**：$`k`$ 套系统均分负载，失去一套后幸存者是常态的 $`k/(k-1)`$ 倍；同一个式子用在热浪里的 5+1 冷机组，40 ℃ 时六台全开 81.4%，跳一台变成 97.7%。
- **风量和流量是线性的，风机功耗是三次方的**：旁通占比 $`\beta`$ 时送风要放大 $`1/(1-\beta)`$ 倍，风机功耗放大它的三次方[[2]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)；液冷侧 80 kW 在 10 ℃ 温差下要 115.8 L/min 纯水，温差放宽到 15 ℃ 降到 77.2 L/min。
- **热容决定失冷窗口的量级**：同一个 $`P/C`$，百柜大厅 10 kW/柜是每分钟 2.19 ℃[[3]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)，700 W 加速卡冷板断流是每秒 4.52 ℃。
- **小样本的故障率只能看区间**：1 万盘日坏 1 块，AFR 点估计 3.65%，95% 区间 0.09%–20.34%[[4]](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)；备件按均值备，有将近一半的补货周期会缺货。

对应全书四个维度：电力连续性是第 1、2 章的冗余负载率、可用性与接力时间；热余量是第 3、4 章的风量、流量、升温速率与蓄冷；物理故障域是第 5 章的重现期、光纤时延与共因；硬件可靠性是第 6 章的 AFR 区间、加速因子、抽检与备件。第 7 章的容量提前量和水耗横跨电力与热两个维度。

![七组 33 个子命令，每组回答一类设施问题](assets/22-facility-arithmetic/fig-01.svg)

| 章 | 公式组 | 子命令 | 回答的线上问题 | 对应正文篇 |
|---|---|---|---|---|
| 1 | 供电冗余与可用性 | `nplus` `afterloss` `chain` `series` `parallel` `downtime` `betakoon` | 每路能带多满、失去一路后多满、冗余能换来多少分钟 | [FAC-01](./01-power-chain.md)、[FAC-04](./04-tier-availability-math.md) |
| 2 | UPS、柴发与配电 | `relay` `gensets` `battlife` `kva3` `neutral` `rms` | 接力要几秒、柴发装几台、回路能带多少 kVA、摆动铜耗放大多少 | [FAC-02](./02-ups-generator.md)、[FAC-03](./03-rack-power-budget.md)、[FAC-17](./17-gpu-rack-power-density.md) |
| 3 | 风冷 | `airflow` `bypass` `fan` | 一个机柜要多少风、漏风和提温的代价多大 | [FAC-05](./05-air-cooling-airflow.md) |
| 4 | 液冷与失冷 | `liquid` `hammer` `rise` `tes` | 要多少流量、关阀会不会冲爆接头、失冷后几分钟到线 | [FAC-07](./07-liquid-cooling.md)、[FAC-08](./08-thermal-ride-through.md) |
| 5 | 灾害与故障域 | `returnperiod` `rtt` `maxdist` `commoncause` | 寿命期里遇上几次、两个站点能隔多远、共因占多少 | [FAC-10](./10-natural-hazards-siting.md)、[FAC-11](./11-physical-fault-domains.md) |
| 6 | 硬件机群 | `afr` `mtbf` `arrhenius` `sample` `spares` `jobmtbf` `segspares` | 故障率可信吗、老化加速多少、备几件、万卡作业多久断一次 | [FAC-13](./13-hardware-failure-rates.md)、[FAC-14](./14-burn-in-acceptance.md)、[FAC-15](./15-repair-rma-spares.md)、[FAC-18](./18-gpu-fleet-hardware-failures.md) |
| 7 | 容量规划与能效 | `trigger` `wue` | 什么利用率启动下一期、省下的水算不算数 | [FAC-19](./19-power-capacity-supply-chain.md)、[FAC-20](./20-efficiency-sustainability.md) |

## 第 1 章 · 供电冗余与可用性：独立假设决定了冗余值多少分钟

供电冗余的算术只有乘法和除法，难点在每个式子默认的前提：负载均分、故障独立、切换总能成功。

### 1.1 N+1 并联的模块负载上限（`nplus`）

$$\rho_{\max} = \frac{N}{N+r}$$

出处：Schneider WP 75 对并联冗余的定义与 240 kW 负载的模块表[[5]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)；正文见 [FAC-01](./01-power-chain.md) 第 2.2 节，[FAC-04](./04-tier-availability-math.md) 第 3.2 节在它上面叠加 90% 红线。

适用条件：同容量模块并到一条母线上均分负载，坏一个后其余 $`N`$ 个瞬时接住。块冗余（catcher）的备用模块平时空载，要按「能否接住最大的一块」核对；并联母线本身是单点；检修切出一台时 $`r`$ 临时为 0，FAC-04 第 3.2 节的 4 × 500 kW 在检修中再坏一台就到 135.0%。

```text
$ python3 tools/arith.py nplus 1 1
max load per module 50.0%
$ python3 tools/arith.py nplus 2 1
max load per module 66.7%
$ python3 tools/arith.py nplus 3 1
max load per module 75.0%
$ python3 tools/arith.py nplus 4 1
max load per module 80.0%
$ python3 tools/arith.py nplus 3 2
max load per module 60.0%
```

前四行对应 WP 75 表里的 2 × 240 到 5 × 60 kW。N = 3 时 75.0%，乘 90% 红线是 FAC-04 的 67.5%。

### 1.2 失去一套后的幸存者负载（`afterloss`）

$$\rho_{\text{after}} = \rho \cdot \frac{k}{k-1}$$

出处：WP 75 对 2N 与分布式冗余的负载上限推导[[5]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)；正文见 FAC-01 第 2.3、2.4 和 4.1 节。[FAC-06](./06-chillers-heatwave.md) 第 3.2 节把同一个式子用在 5+1 冷机组上，冷机降额取 YORK YCAL 的环温修正曲线。

适用条件：失去的负载均匀分到幸存者上，接线不均时某一路分得更多。用在冷机上，$`\rho`$ 按该环温下的降额冷量算，35 ℃ 选型的冷机在 45 ℃ 单机只剩 877.2 kW。FAC-03 第 5.1 节的 Monnit 事故显示了幸存者接不住的后果：一路断路器过载跳开，负载转到备用路后同一位置也跳了。

```text
$ python3 tools/arith.py afterloss 0.6 2
load after one loss 120.0%
$ python3 tools/arith.py afterloss 0.667 3
load after one loss 100.1%
$ python3 tools/arith.py afterloss 0.7 3
load after one loss 105.0%
$ python3 tools/arith.py afterloss 0.767 6
load after one loss 92.0%
$ python3 tools/arith.py afterloss 0.814 6
load after one loss 97.7%
$ python3 tools/arith.py afterloss 0.874 6
load after one loss 104.9%
```

0.667 输出 100.1% 是舍入的结果。后三行是 FAC-06 的冷机组：35 ℃ 时 76.7%，跳一台 92.0%；40 ℃ 是 81.4% 和 97.7%；45 ℃ 是 87.4% 和 104.9%，水温正常，N+1 已经没有了。

### 1.3 效率链（`chain`）

$$\eta_{\text{chain}} = \prod_i \eta_i, \qquad P_{\text{in}} = \frac{P_{\text{out}}}{\eta_{\text{chain}}}$$

出处：LBNL 2008 年直流供电报告里的典型交流链[[6]](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)，Barroso 等 2019 年的四级功率链[[7]](https://doi.org/10.1007/978-3-031-01761-2_4)；正文见 FAC-01 第 4.2 节。

适用条件：各级效率只对某个负载率成立，冗余拓扑让 UPS 常态只带 25%–80%，双路 PSU 常在 25% 附近。LBNL 的三级不含板上 VR，Barroso 的四级含 VR，两者不能直接比。

```text
$ python3 tools/arith.py chain 0.85 0.98 0.73
overall efficiency 60.81%
$ python3 tools/arith.py chain 0.97 0.97 0.94 0.96
overall efficiency 84.91%
$ python3 tools/arith.py chain 0.99 0.97 0.94 0.96
overall efficiency 86.66%
```

84.91% 的链路送 1,000 kW 要取 1,178 kW。第三行 UPS 换成 ECO 模式的 99%，代价见 [FAC-20](./20-efficiency-sustainability.md) 第 4.2 节。

### 1.4 串联可用性（`series`）

$$A_{\text{series}} = \prod_i A_i, \qquad U_{\text{series}} \approx \sum_i U_i$$

出处：IEEE 3006.7-2013 对 7×24 连续供电系统的概率可靠性方法[[8]](https://standards.ieee.org/ieee/3006.7/4446/)；正文见 FAC-01 第 4.3 节、FAC-04 第 4.1 和 4.3 节。

适用条件：各环节独立，维修时间已折进可用性。FAC-04 第 5.2 节的 europe-west3-c 事故里，一台 PDU 电弧同时损伤供电和制冷，两个因子被同一事件清零。

```text
$ python3 tools/arith.py series 0.9999 0.9995 0.9999 0.9998
availability 0.999100 (7.88 h, 472.9 min per year)
$ python3 tools/arith.py series 0.9999992 0.99995
availability 0.999949 (0.45 h, 26.7 min per year)
$ python3 tools/arith.py series 0.99995428 0.9995
availability 0.999454 (4.78 h, 286.8 min per year)
```

第一行是 FAC-01 的示意单路，472.9 分钟。第二行是独立 2N 串上一台共用开关柜，停机几乎全部来自开关柜。第三行是 FAC-04 的整站：β = 5% 的 2N 供电串单路径冷冻水干管，286.8 分钟里制冷占九成以上。

### 1.5 并联可用性（`parallel`）

$$A_{\text{parallel}} = 1 - \prod_i (1 - A_i)$$

出处：同 1.4 节[[8]](https://standards.ieee.org/ieee/3006.7/4446/)；正文见 FAC-01 第 4.3 节。

适用条件：路径完全独立、转移总能成功。FAC-01 第 5.1 节的 AWS 2012 年事故里每台发电机投入时都没能输出稳定电压；第 5.3 节的 Cloudflare PDX-04 按复盘推测是一次接地保护同时断开了两路市电和全部发电机。结果只能当下限。

```text
$ python3 tools/arith.py parallel 0.9991002 0.9991002
availability 0.99999919 (0.43 min per year)
```

FAC-04 第 5.3 节的设计报告把这个 0.43 分钟写成「六个九」，补回共因、检修暴露和制冷后整站是 286.82 分钟。

### 1.6 可用性换算停机时长（`downtime`）

$$D = (1 - A) \times 8760\ \text{h}$$

出处：Uptime Institute 白皮书 TUI3026F 表 2 的现场统计口径[[9]](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)；正文见 FAC-04 第 2.1、2.2 节。

适用条件：时间口径、按年平均。Tier 百分比来自 16 座机房的停机统计，每次中断按 4 小时 IT 恢复计，不是预测。服务停机比设施停机长：FAC-04 第 5.1 节的 AWS 悉尼事故 81 分钟恢复供电，实例基本恢复用了 575 分钟。

```text
$ python3 tools/arith.py downtime 0.99671
28.82 h = 1729.2 min per year
$ python3 tools/arith.py downtime 0.99995
0.44 h = 26.3 min per year
$ python3 tools/arith.py downtime 0.999
8.76 h = 525.6 min per year
```

Tier I 反推 28.82 小时，与统计的 28.8 小时一致；Tier IV 流传值是 26.3 分钟。最后一行是 FAC-11 的可用区示意值 $`u = 0.1\%`$。

### 1.7 β 因子下的 k-of-n 不可用度（`betakoon`）

$$q_1 = (1-\beta)\,q, \qquad U = \sum_{m=n-k+1}^{n} \binom{n}{m} q_1^{m}(1-q_1)^{n-m} + \beta q$$

出处：NUREG/CR-5485 附录 A 的 β 因子模型[[1]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)；β 的经验范围按 IEC 61508-6 附录 D：PLC 类可编程设备 0.005–0.05，断路器、阀门类现场设备 0.01–0.1[[10]](https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems)。正文见 FAC-04 第 4.1 节，[FAC-11](./11-physical-fault-domains.md) 第 4.2 节把它用在三楼多数派上。

适用条件：各通道 $`q`$ 相同，共因发生时全组同时失效，不含部分共因。$`q \sim 10^{-3}`$、$`\beta \ge 1\%`$ 时冗余增益收敛到 $`1/\beta`$。FAC-02 第 5.1 节的 europe-west2 是 β 接近 1 的例子：主备 PLC 同一套逻辑、共用上游传感器，一起判断市电还在。

```text
$ python3 tools/arith.py betakoon 8.9975e-4 0 1 2
group unavailability 8.096e-07 (0.43 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.01 1 2
group unavailability 9.791e-06 (5.15 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.05 1 2
group unavailability 4.572e-05 (24.03 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.05 2 3
group unavailability 4.718e-05 (24.80 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.05 1 3
group unavailability 4.499e-05 (23.65 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.1 1 2
group unavailability 9.063e-05 (47.64 min per year)
$ python3 tools/arith.py betakoon 0.001 0 2 3
group unavailability 2.998e-06 (1.58 min per year)
$ python3 tools/arith.py betakoon 0.001 0.01 2 3
group unavailability 1.294e-05 (6.80 min per year)
```

参数依次是单路不可用度、β、至少要好几路、共几路。β = 5% 时二取一、三取二、三取一是 24.03、24.80、23.65 分钟，第三路几乎没用；NUREG/CR-5485 的非错开测试筛查值 10% 对应 47.64 分钟。最后两行是 FAC-11 的三楼多数派，1.58 分钟加 1% 共因到 6.80 分钟。

![2N 的年停机由共因和共用件决定](assets/22-facility-arithmetic/fig-02.svg)

## 第 2 章 · UPS、柴发与配电：铭牌数字要先换算成可以长期用的那一部分

本章的式子都在把铭牌值折成现场值：电池按温度折寿命，柴发按额定类型折出力，断路器按持续负载和环境折电流。

### 2.1 失电到柴发满载的接力时间（`relay`）

$$T_{\text{relay}} = t_{\text{detect}} + t_{\text{start}} + t_{\text{sync}} + n_{\text{step}} \cdot t_{\text{step}}$$

出处：Rehlko 对 NFPA 110 的解读给出 1–3 s 的失电确认延时和 Type 10 的启动时限[[11]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)，Cummins 的瞬态性能白皮书给出 G2、G3 等级 3–6 s 的恢复时间[[12]](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)；正文见 [FAC-02](./02-ups-generator.md) 第 3.1、3.2 和 4.2 节。

适用条件：各步串行、一次成功、没有重试。它只估计自动序列正常时电池要撑多久；FAC-02 第 5.1 节的 europe-west2 事故里，PLC 认为另一路市电还在，序列根本没有启动，失电 7 分钟后负载掉电。

```text
$ python3 tools/arith.py relay 3 10 5 4 5
38 s from utility loss to full load
$ python3 tools/arith.py relay 3 10 5 0 0
18 s from utility loss to full load
```

自动接力 38 s，只用掉 5 分钟（300 s）电池的 12.7%；一次性加载省下 20 s，代价是柴发要扛整站的阶跃负载。电池多留的几分钟是给人工处置的，FAC-02 汇总的四份公开复盘里，失电到掉电只有 4–7 分钟（240–420 s）。

![自动接力 38 秒，人工处置的窗口只有几分钟](assets/22-facility-arithmetic/fig-03.svg)

### 2.2 柴发台数与额定类型（`gensets`）

$$N = \left\lceil \frac{P_{\text{site}}}{P_{\text{unit}} \cdot f} \right\rceil, \qquad N_{\text{install}} = N + r$$

出处：Uptime Tier Standard: Topology 第 2.5、3.3 节引用 ISO 8528-1 的三种额定[[13]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)；正文见 FAC-02 第 3.4、4.4 节。

适用条件：$`f`$ 是可无限时长运行的出力比例，持续额定 1.0，基本额定按 ISO 8528-1 取 0.7，备用额定没有厂商认证时不能计入；不含分步加载、海拔和环温降额。台数挡不住共用的保护逻辑：FAC-01 第 5.3 节 Cloudflare PDX-04 按复盘推测 10 台发电机被同一次接地保护一起停掉。

```text
$ python3 tools/arith.py gensets 10000 1600 1.0
N = 7, install 8
$ python3 tools/arith.py gensets 10000 1600 0.7
N = 9, install 10
$ python3 tools/arith.py gensets 10000 1600 0.7 2
N = 9, install 11
```

10 MW 负载、1,600 kW 机组：持续额定 7 + 1 台，基本额定 9 + 1 台，多 2 台。$`f`$ 取错时，要等一次持续几十小时的市电中断才会暴露。

### 2.3 电池寿命的温度折减（`battlife`）

$$L' = L \cdot 0.5^{\Delta T / h}$$

出处：Schneider WP 229 的经验规则，VRLA 与锂电的平均环境温度每升高 8–10 ℃ 寿命减半[[14]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)；正文见 FAC-02 第 2.3 节。

适用条件：$`\Delta T`$ 是长期平均环境温度相对 25 ℃ 的升高，$`h`$ 取 8 和 10 给出区间；不覆盖单体失效、连接不良和循环次数。FAC-02 第 5.3 节的 Azure South Central US 事故里，一个大厅在转柴发途中电池故障掉电，这类单点温度规则解释不了。

```text
$ python3 tools/arith.py battlife 4 10 8
life 1.7 years
$ python3 tools/arith.py battlife 4 10 10
life 2.0 years
$ python3 tools/arith.py battlife 12 10 8
life 5.0 years
$ python3 tools/arith.py battlife 12 10 10
life 6.0 years
```

25 ℃ 下 4 年的 VRLA 在 35 ℃ 只剩 1.7–2.0 年，12 年的锂电剩 5.0–6.0 年。

### 2.4 三相回路容量（`kva3`）

$$S_{3\phi} = \sqrt{3}\, V_{LL}\, I, \qquad S_{\text{cont}} = S_{3\phi} \cdot f$$

出处：Legrand《The iPDU Handbook》的回路容量公式[[15]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)；北美持续负载 80% 规则见 IAEI 对 NEC 210.20(A) 的解读[[16]](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/)，IEC 地区的温度与并排降额见 ABB 小型断路器目录[[17]](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)。正文见 [FAC-03](./03-rack-power-budget.md) 第 1.1、2.1、2.2 节。

适用条件：$`V_{LL}`$ 是线电压，功率因数取 1；$`f = 0.8`$ 只用于北美持续负载，IEC 地区取 1 再按环温折减（ABB S200 32 A 在 50 ℃ 长期 30.1 A）。输出是三相合计，默认平衡；FAC-03 第 5.4 节的示意场景里总负载只占单侧 74.4%，L1 相却到 32.5 A（101.5%）。

```text
$ python3 tools/arith.py kva3 415 30 0.8
21.6 kVA at rating, 17.3 kVA continuous
$ python3 tools/arith.py kva3 400 32 1
22.2 kVA at rating, 22.2 kVA continuous
$ python3 tools/arith.py kva3 208 30 0.8
10.8 kVA at rating, 8.6 kVA continuous
$ python3 tools/arith.py kva3 230 32 1
12.7 kVA at rating, 12.7 kVA continuous
```

输出保留一位小数，FAC-03 的 21.56、17.25、22.17 kVA 在这里显示为 21.6、17.3、22.2。最后一行是常见误用：把 230 V 相电压当线电压代入，400/230 V 回路被算成 12.7 kVA，少了 $`\sqrt{3}`$ 倍。

### 2.5 wye 接法的中性线电流（`neutral`）

$$I_N = \left| I_a + I_b \angle{-120^\circ} + I_c \angle{120^\circ} \right|$$

出处：正文 FAC-03 第 1.4 节的推导；谐波上界见 Schneider WP 26，符合 IEC 谐波标准的设备满载时中性线电流理论上最多是相电流的 1.7 倍[[18]](https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN)。

适用条件：四线 wye、线性负载、功率因数 1；非线性负载的三次谐波在中性线上相加，输出偏低，但带功率因数校正的电源让它不再显著。FAC-03 第 5.3 节的 Wikimedia eqiad 事故是失相的公开记录，一侧 PDU 失去至少一相。

```text
$ python3 tools/arith.py neutral 24 24 24
neutral 0.0 A
$ python3 tools/arith.py neutral 24 16 8
neutral 13.9 A
$ python3 tools/arith.py neutral 0 24 24
neutral 24.0 A
$ python3 tools/arith.py neutral 32.5 21.7 17.3
neutral 13.5 A
```

平衡时为 0，失去一相时 24.0 A，与相电流相同。最后一行是 FAC-03 第 5.4 节 B 路检修时 A 侧的三相电流，中性线 13.5 A。

### 2.6 周期阶跃负载的有效值与铜耗放大（`rms`）

$$P_{\text{mean}} = d\,P_{\text{high}} + (1-d)\,P_{\text{low}}, \qquad P_{\text{rms}} = \sqrt{d\,P_{\text{high}}^{2} + (1-d)\,P_{\text{low}}^{2}}, \qquad \frac{I_{\text{rms}}^{2}R}{\bar{I}^{2}R} = \left(\frac{P_{\text{rms}}}{P_{\text{mean}}}\right)^{2}$$

出处：Schneider WP 126 对 AI 同步阶跃负载、断路器热记忆与配电选型的讨论[[36]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)（有效值与铜耗比由电工基本定义推导）；正文见 [FAC-17](./17-gpu-rack-power-density.md) 第 4.1、4.2、5.3 节。

适用条件：线电压与功率因数在高低功率段近似恒定，周期短于母排与电子脱扣器的热时间常数（分钟级）。15 分钟有功均值只反映 $`P_{\text{mean}}`$，而母线槽温升与脱扣器热记忆积分正比于 $`I_{\text{rms}}^{2}`$。FAC-17 第 5.3 节的示意场景里，8 台机柜在峰值与谷值间对半摆动，有功均值只占额定 80%，热记忆积分却按 1.25 倍铜耗推过脱扣线。

```text
$ python3 tools/arith.py rms 120 40 0.5
mean 80.0, RMS 89.4, I2R heating x1.25
$ python3 tools/arith.py rms 120 20 0.5
mean 70.0, RMS 86.0, I2R heating x1.51
$ python3 tools/arith.py rms 120 20 0.7
mean 90.0, RMS 101.0, I2R heating x1.26
```

单柜在 120 kW 与 40 kW 间对半摆动时，均值 80.0 kW、有效值 89.4 kW，导体发热是同均值稳态负载的 1.25 倍；谷值深跌到 20 kW 时放大到 1.51 倍。

## 第 3 章 · 风冷：风量按线性涨，风机功耗按三次方涨

风冷的三个式子共用一个前提：穿过服务器的净风量才带走热量，漏掉和绕回的风只增加风机功耗。

### 3.1 显热风量（`airflow`）

$$Q = \frac{P}{\rho(h) \cdot c_p \cdot \Delta T}, \qquad \rho(h) = 1.20\,(1 - 2.25577\times10^{-5} h)^{4.25588}$$

出处：Schneider WP 156 采用 125 CFM/kW（按海平面空气物性折合温升约 14 ℃）[[19]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN)，海拔修正按标准大气；正文见 [FAC-05](./05-air-cooling-airflow.md) 第 2.3、3.1 节。

适用条件：热量全部由空气显热带走，$`\Delta T`$ 是服务器进出风温差，$`Q`$ 是穿过服务器的净风量，不含旁通和回流。FAC-05 第 5.4 节的示意场景里，漏装 9U 盲板让热风倒灌，进风从 23 ℃ 升到 27.7 ℃，风量够也压不住热点。

```text
$ python3 tools/arith.py airflow 10 12
2,488 m3/h = 1,464 CFM
$ python3 tools/arith.py airflow 40 15
7,960 m3/h = 4,685 CFM
$ python3 tools/arith.py airflow 10 12 1500
2,880 m3/h = 1,695 CFM
$ python3 tools/arith.py airflow 10 12 2400
3,152 m3/h = 1,855 CFM
```

10 kW 机柜温升 12 ℃ 要 2,488 m³/h；40 kW 按 15 ℃ 要 7,960 m³/h，远超一两块穿孔地板的供风能力。海拔 1,500 m 和 2,400 m 时要 2,880 和 3,152 m³/h。

### 3.2 旁通放大（`bypass`）

$$Q_{\text{supply}} = \frac{Q_{\text{IT}}}{1-\beta}, \qquad \frac{P_{\text{fan}}}{P_{\text{fan},0}} = \frac{1}{(1-\beta)^3}$$

出处：Herrlin 为 PG&E 编制的气流管理研究报告 #0912[[2]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)；正文见 FAC-05 第 3.2 节。

适用条件：固定阻力风道、没有回流，风机功耗按三次方估，实际有变频下限和效率曲线，三次方是上界。PG&E 实测的 75% 风机节电对应约 37% 的风量削减，与 2.72 倍压回 1.20 倍的估算不是同一组数据。

```text
$ python3 tools/arith.py bypass 2487.6 0
supply 2,488 (x1.00), fan power x1.00
$ python3 tools/arith.py bypass 2487.6 0.05
supply 2,619 (x1.05), fan power x1.17
$ python3 tools/arith.py bypass 2488 0.25
supply 3,317 (x1.33), fan power x2.37
$ python3 tools/arith.py bypass 2488 0.4
supply 4,147 (x1.67), fan power x4.63
$ python3 tools/arith.py bypass 2488 0.5
supply 4,976 (x2.00), fan power x8.00
$ python3 tools/arith.py bypass 2487.6 0.632
supply 6,760 (x2.72), fan power x20.07
```

$`Q_{\text{IT}}`$ 取 3.1 节未取整的 2,487.6 m³/h。5% 旁通这里输出 2,619，FAC-05 写作 2,618，差在取整。25% 旁通是 2.37 倍风机功，未封闭的 40% 是 4.63 倍，漏掉一半是 8.00 倍，PG&E 改造前的 63.2%（送风 2.72 倍）是 20.07 倍。

![旁通占一半，空调风机功耗升到 8 倍](assets/22-facility-arithmetic/fig-04.svg)

### 3.3 风机相似定律（`fan`）

$$\frac{Q_2}{Q_1} = \frac{N_2}{N_1}, \qquad \frac{\Delta P_2}{\Delta P_1} = \left(\frac{N_2}{N_1}\right)^2, \qquad \frac{P_2}{P_1} = \left(\frac{N_2}{N_1}\right)^3$$

出处：NREL 与 DOE FEMP 的数据中心设计最佳实践指南[[20]](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)；正文见 FAC-05 第 3.4 节。

适用条件：同一台风机、同一条阻力曲线、密度不变；低转速下驱动效率下降，实际节电小于三次方。容易错的是读数：FAC-05 第 3.4 节的示意机房，进风从 25 ℃ 提到 32 ℃，总输入从 679.8 kW 升到 812.5 kW，PUE 却从 1.348 降到 1.305，因为服务器风扇算在分母里。

```text
$ python3 tools/arith.py fan 1.3
flow x1.30, pressure x1.69, power x2.197
$ python3 tools/arith.py fan 0.8
flow x0.80, pressure x0.64, power x0.512
```

转速提高 30%，功耗是 2.197 倍；降到 80%，剩 0.512 倍。

## 第 4 章 · 液冷与失冷：同一个 P/C，从每分钟几度到每秒几度

液冷把热容从机房尺度缩到冷板尺度，算术形式不变，时间单位从分钟变成秒。

### 4.1 冷却液流量（`liquid`）

$$Q_{\text{liq}} = \frac{60 \cdot P_{\text{liq}}}{\rho c_p \cdot \Delta T}$$

出处：正文 [FAC-07](./07-liquid-cooling.md) 第 1.3 节；OCP PG25 规范只规定组分与杂质限值、不给热物性[[21]](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)。

适用条件：$`\rho c_p`$ 取 40 ℃ 体积热容，`water40` 4.146、`pg25` 3.987、`oil` 1.754 kJ/(L·K)（FAC-07 第 1.2 节的合成碳氢油）；$`P_{\text{liq}}`$ 只算液冷捕获的部分。它给需求流量，不含黏度压降：40 ℃ 下 PG25 黏度 1.45 mPa·s，是纯水的两倍多。FAC-07 第 5.4 节的示意场景里，滤芯脏堵让单盘流量从 5.5 降到 3.9 L/min。

```text
$ python3 tools/arith.py liquid 80 10 water40
115.8 L/min (water40)
$ python3 tools/arith.py liquid 80 10 pg25
120.4 L/min (pg25)
$ python3 tools/arith.py liquid 80 15 water40
77.2 L/min (water40)
$ python3 tools/arith.py liquid 80 15 pg25
80.3 L/min (pg25)
$ python3 tools/arith.py liquid 80 10 oil
273.7 L/min (oil)
$ python3 tools/arith.py liquid 80 10 water
error: could not convert string to float: 'water'
```

100 kW 机柜液侧 80 kW：10 ℃ 温差下纯水 115.8、PG25 120.4 L/min，15 ℃ 降到 77.2 和 80.3 L/min；用油要 273.7 L/min。介质名拼错会报错。

### 4.2 水锤压力（`hammer`）

$$\Delta P = \rho \cdot a \cdot \Delta v$$

出处：儒可夫斯基方程，FAC-07 第 4.2 节按它复算；快插接头的压力限值取 OCP UQD 规范：最大工作压力 6.89 bar，最小爆破压力 20.68 bar[[22]](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)。

适用条件：瞬时关闭（短于压力波往返一次的时间）、刚性管道，波速 1,200 m/s 是示意值。关阀越慢峰值越低，所以支路隔离用秒级动作的电动阀。FAC-07 第 5.3 节的 Frontier 在环路末端设旁通阀，压力数秒内快速上升时打开。

```text
$ python3 tools/arith.py hammer 1012 1200 2
surge 24.3 bar
$ python3 tools/arith.py hammer 1012 1200 0.5
surge 6.1 bar
```

PG25 以 2 m/s 瞬间截流，跃升 24.3 bar，越过爆破压力；只截掉 0.5 m/s（示意）是 6.1 bar，在工作压力以内。

### 4.3 绝热升温速率（`rise`）

$$\frac{dT}{dt} = \frac{60 \cdot P}{C}\quad(\text{℃/min，}P\ \text{取 kW，}C\ \text{取 kJ/℃})$$

出处：Schneider WP 179 的机房失冷升温模型与 100 柜大厅几何[[3]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)；正文见 [FAC-08](./08-thermal-ride-through.md) 第 1.2 和 4.1 节。冷板尺度的实测基准与外推见 FAC-07 第 4.3 节。

适用条件：制冷为零、不向外散热，$`C`$ 是参与吸热的有效热容，并随时间变化：最初 30–60 秒只有空气和服务器表层（单柜 88.6 kJ/℃），之后气固耦合到 274.3 kJ/℃。不含高温漏电增加的功耗和降频带来的负载下降。FAC-08 第 5.1 节的 europe-west4-a 事故里大厅 125 分钟才到 44 ℃，斜率远低于绝热值，复盘没给热容和剩余排热，本篇不反推。

```text
$ python3 tools/arith.py rise 1000 27430
2.19 C/min
$ python3 tools/arith.py rise 10 274.3
2.19 C/min
$ python3 tools/arith.py rise 10 88.6
6.77 C/min
$ python3 tools/arith.py rise 40 274.3
8.75 C/min
$ python3 tools/arith.py rise 80 274.3
17.50 C/min
$ python3 tools/arith.py rise 80 481.2
9.98 C/min
$ python3 tools/arith.py rise 0.7 0.1547
271.49 C/min
$ python3 tools/arith.py rise 1 0.1547
387.85 C/min
```

全厅和单柜都是 2.19 ℃/min，快变段 6.77（FAC-08 写作 6.8）。80 kW 同热容 17.50 ℃/min，1 吨重柜 9.98（FAC-08 写作 10.0）。最后两行的 $`C`$ 是 FAC-07 的冷板局部热容 154.7 J/K；271.49 和 387.85 ℃/min 除以 60，是 700 W 和 1,000 W 加速卡的 4.52 和 6.46 ℃/s。

![热容决定升温速率，从分钟级到秒级](assets/22-facility-arithmetic/fig-05.svg)

### 4.4 分层蓄冷罐容积（`tes`）

$$V_{\text{TES}} = \frac{60 \cdot P_{\text{cool}} \cdot t_{\text{ride}}}{\rho_w c_{p,w} \cdot \Delta T_w \cdot \text{FOM}}$$

出处：CED 的蓄冷课程给出分层罐 FOM 85%–95%[[23]](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf)，对比值取 WP 179 Table 2[[3]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)；正文见 FAC-08 第 2.3 和 4.2 节。

适用条件：零温漂（室温不动）、斜温层保持、负载恒定，水泵和末端风机在失电期间仍在运行。WP 179 允许进风漂到 32 ℃，低密度时它给的体积小近一半。水泵停了罐也没用：europe-west4-a 事故起于 3 ms 电压暂降后冷冻水泵停转，进 UPS 的边界见 FAC-08 第 2.2 节。

```text
$ python3 tools/arith.py tes 2000 15 6 0.85
84.4 m3
$ python3 tools/arith.py tes 2000 15 8.3 0.9
57.6 m3
$ python3 tools/arith.py tes 2000 5 8.3 0.9
19.2 m3
$ python3 tools/arith.py tes 400 12 8.3 0.9
9.2 m3
$ python3 tools/arith.py tes 800 12 8.3 0.9
18.4 m3
```

2,000 kW 从 84.4 m³ 降到 19.2 m³，靠拉大温差和 5 分钟快启冷机。最后两行零温漂是 9.2 和 18.4 m³，WP 179 Table 2 写的是 4.9 和 14.4 m³，审图先问按哪种口径。

## 第 5 章 · 灾害与故障域：概率小的事件乘上寿命期和站点数就不小了

本章的式子都假设独立：年与年之间独立、站点与站点之间独立、共因与独立部分之间独立。公开事故显示，现场的独立性比假设差。

### 5.1 重现期与寿命期概率（`returnperiod`）

$$P = 1 - \left(1 - \frac{1}{T}\right)^{N \cdot S}$$

出处：USGS 2024 年路易斯安那洪水频率报告用的就是这个式子，并给出 30 年 26% 的例子[[24]](https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf)；正文见 [FAC-10](./10-natural-hazards-siting.md) 第 1.1、1.2 节。

适用条件：各年独立、气候平稳、站点互不相干。FAC-10 记了两个反例：Sandy 路径上有约 150 个数据中心，站点并不独立；Sandy 在曼哈顿 Battery 站的潮位比前纪录高 1.33 m，是超高上限 0.6 m 的 2.2 倍。

```text
$ python3 tools/arith.py returnperiod 100 30
P(at least one) = 26.0%
$ python3 tools/arith.py returnperiod 500 30
P(at least one) = 5.8%
$ python3 tools/arith.py returnperiod 585 30
P(at least one) = 5.0%
$ python3 tools/arith.py returnperiod 500 20 10
P(at least one) = 33.0%
$ python3 tools/arith.py returnperiod 100 20 10
P(at least one) = 86.6%
```

30 年里 100 年一遇是 26.0%，500 年一遇 5.8%。脚本不做反解，代入 FAC-10 倒推的 585 年验算得 5.0%。10 个站点各站在 500 年线上，20 年里至少一个遇上是 33.0%，100 年线是 86.6%。

### 5.2 光纤往返时延（`rtt`）

$$\text{RTT} = 2\,k\,d\,\frac{n}{c} + 0.2\ \text{ms}$$

出处：Corning SMF-28e 产品手册，有效群折射率 1310 nm 为 1.4677、1550 nm 为 1.4682，脚本取 1.468[[25]](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)；正文见 FAC-11 第 3.1 节。

适用条件：路由系数 $`k`$ 和 0.2 ms 设备开销都是示意值，不含排队。正文没有让它失效的公开案例，偏差来自参数，$`k`$ 以光缆路由图和实测 RTT 为准。

```text
$ python3 tools/arith.py rtt 100 1.0
RTT 1.18 ms
$ python3 tools/arith.py rtt 100 1.5
RTT 1.67 ms
$ python3 tools/arith.py rtt 100 2.0
RTT 2.16 ms
```

同步复制在这个时延下的尾延迟见 [NET-12](https://zyaochen.github.io/sre-network/12-multi-dc-ha/)。

### 5.3 时延预算下的最大距离（`maxdist`）

$$d_{\max} = \frac{(\text{RTT} - 0.2\ \text{ms}) \cdot c}{2\,k\,n}$$

出处：同 5.2 节[[25]](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)；正文见 FAC-11 第 3.1 节，约 2 ms 的往返预算来自第 2.2 节引用的 Azure 可用区说明。

适用条件：同 5.2 节。它给的是光速上限，距离的下限来自灾害足迹（FAC-11 第 3.2 节），两者之间的区间才是可选的。

```text
$ python3 tools/arith.py maxdist 2 1.0
max 184 km straight-line
$ python3 tools/arith.py maxdist 2 1.5
max 123 km straight-line
$ python3 tools/arith.py maxdist 2 2.0
max 92 km straight-line
$ python3 tools/arith.py maxdist 1 1.5
max 54 km straight-line
```

输出取整到公里，FAC-11 的 183.8、122.5、91.9、54.5 km 在这里是 184、123、92、54。云厂商「100 km 以内」的说法给绕路和设备开销留了余量。

### 5.4 两区共因（`commoncause`）

$$U_{\text{both}} = \beta u + (1 - \beta u)\,\big((1-\beta)u\big)^2$$

出处：β 拆分沿用 NUREG/CR-5485 的思路[[1]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)；正文见 FAC-11 第 4.1 节，按副本数展开的同类算例见 [SRE-03](https://zyaochen.github.io/sre-runbook/03-failure-domains/) 第 2.2 节。

适用条件：两区 $`u`$ 相同，共因与独立部分相互独立；β 是示意值，实际从事件记录和共享件清单里估。FAC-11 第 5.1 节的 europe-west9 一栋楼进水起火让多个 zone 停机，第 5.2 节的蒙特利尔两个边缘可用域只剩一条共用光缆。

```text
$ python3 tools/arith.py commoncause 0.001 0
both down 1.000e-06 (x1 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.005
both down 5.990e-06 (x6 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.01
both down 1.098e-05 (x11 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.05
both down 5.090e-05 (x51 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.1
both down 1.008e-04 (x101 vs independent)
```

输出是概率和相对完全独立的倍数。β 取 0、0.5%、1%、5%、10% 时乘 525,600 换成分钟是 0.53、3.15、5.77、26.75、52.99 分钟/年，与 FAC-11 第 4.1 节的表一致。β 超过 0.90% 时两区同时停机就越过五个九的 5.26 分钟。

![共因 1% 时两区同时停机是独立的 11 倍](assets/22-facility-arithmetic/fig-06.svg)

## 第 6 章 · 硬件机群：先看分母和区间，再看点估计

机群统计的式子大多假设失效率恒定、各件独立。浴缸曲线、批次和固件缺陷会同时打破这两条。

### 6.1 年化失效率与置信区间（`afr`）

$$\text{AFR} = \frac{F}{D / 365}, \qquad \text{区间：}\ \frac{\chi^2_{\alpha/2,\,2F}}{2D/365}\ \text{到}\ \frac{\chi^2_{1-\alpha/2,\,2(F+1)}}{2D/365}$$

出处：Backblaze 2016 年第三季度报告的 AFR 公式[[26]](https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/)，2026 年第二季度的汇总数据[[27]](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)，NIST/SEMATECH 手册 8.4.5.1 的卡方区间[[4]](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)；正文见 [FAC-13](./13-hardware-failure-rates.md) 第 1.1、1.3 节。

适用条件：失效率恒定、相互独立（泊松），分母是盘日而不是季末盘数。FAC-13 第 5.1 节的 ST3000DM001 在 2012、2013 年的年失效率为 2.7%、5.4%，2014 年按盘数计当年失效比例升至 47.2%；前两年的全年汇总率尚未显出后期暴涨（尽管 2013 年 5 月已出现月度失效抬头的首个信号）。脚本给双侧 95% 区间，零失效时上界相当于 97.5% 单侧；FAC-13 用 95% 单侧，所以 1 万盘日零失效这里是 13.46%，FAC-13 是 10.93%，5 万盘日是 2.69% 对 2.19%。

```text
$ python3 tools/arith.py afr 1498 31553350
AFR 1.73%, 95% CI [1.65%, 1.82%]
$ python3 tools/arith.py afr 1 10000
AFR 3.65%, 95% CI [0.09%, 20.34%]
$ python3 tools/arith.py afr 3 10920
AFR 10.03%, 95% CI [2.07%, 29.30%]
$ python3 tools/arith.py afr 100 1000000
AFR 3.65%, 95% CI [2.97%, 4.44%]
$ python3 tools/arith.py afr 22 86092
AFR 9.33%, 95% CI [5.85%, 14.12%]
$ python3 tools/arith.py afr 0 10000
AFR 0.00%, 95% CI [0.00%, 13.46%]
$ python3 tools/arith.py afr 0 50000
AFR 0.00%, 95% CI [0.00%, 2.69%]
```

全机群一个季度区间只有 1.65%–1.82%；1 万盘日坏 1 块是 0.09%–20.34%，同一个 3.65% 积累到 100 万盘日收窄到 2.97%–4.44%。第五行是 Backblaze Q2 2026 原表列出 86,092 盘日的 ST10000NM0086，下界 5.85% 仍是全机群的 3 倍多。

![小样本的 AFR 只能看区间，不能排序](assets/22-facility-arithmetic/fig-07.svg)

### 6.2 MTBF 换算 AFR（`mtbf`）

$$\text{AFR} = 1 - e^{-8760/\text{MTBF}} \approx \frac{8760}{\text{MTBF}}$$

出处：Western Digital Ultrastar DC HC550 数据手册（MTBF 250 万小时、AFR 0.35%，均为预测值）[[28]](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)；现场对照取 Schroeder 与 Gibson 的 FAST 2007 论文[[29]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。正文见 FAC-13 第 2.1、2.2 节。

适用条件：失效率恒定、工况等于手册约定（HC550 是每年 220 TB、40 ℃），MTBF 是总体参数。FAST 2007 的约 10 万块盘加权年更换率 3.01%，是手册值 0.88% 的 3.4 倍；FAC-13 第 5.2 节的 SSD 固件缺陷在通电满 32,768 小时同时失效，到点前不出现在 AFR 里。

```text
$ python3 tools/arith.py mtbf 1000000
AFR 0.876% (exponential 0.872%)
$ python3 tools/arith.py mtbf 2500000
AFR 0.350% (exponential 0.350%)
$ python3 tools/arith.py mtbf 621277
AFR 1.410% (exponential 1.400%)
```

100 万小时对应 0.876%（FAC-13 取整为 0.88%）。最后一行反过来验证 Backblaze 终身 1.41% 对应的等效 MTBF 约 62.1 万小时。

### 6.3 Arrhenius 加速因子（`arrhenius`）

$$AF = \exp\left[\Delta H \cdot 11605 \cdot \left(\frac{1}{T_1 + 273.16} - \frac{1}{T_2 + 273.16}\right)\right]$$

出处：NIST/SEMATECH 手册 8.1.5.1[[30]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)；正文见 [FAC-14](./14-burn-in-acceptance.md) 第 1.3 节。

适用条件：只适用于化学反应、扩散或迁移驱动的失效，$`\Delta H`$ 随机理在 0.3 到 1.5 eV 以上变化。通电小时类固件缺陷（FAC-14 第 3.3 节）和数据相关的 CPU 算错不受温度加速。

```text
$ python3 tools/arith.py arrhenius 25 125 0.5
acceleration factor 132.7
$ python3 tools/arith.py arrhenius 25 125 1.0
acceleration factor 17597.0
$ python3 tools/arith.py arrhenius 25 35 0.3
acceleration factor 1.5
$ python3 tools/arith.py arrhenius 25 35 1.0
acceleration factor 3.5
```

前两行核对 NIST 的例子（手册写作 133 和 17,597）。进风从 25 ℃ 提到 35 ℃，加速因子只有 1.5–3.5（FAC-14 写作 1.46–3.54）。

### 6.4 抽检样本量（`sample`）

$$n = \left\lceil \frac{\ln(1 - c)}{\ln(1 - p)} \right\rceil$$

出处：NIST/SEMATECH 手册 6.2.1 对抽样验收的定义[[31]](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm)；正文见 FAC-14 第 3.1 节。

适用条件：随机抽样、单件缺陷独立、批次足够大、测试能触发缺陷，出现一个坏件就拒收。整批共有的缺陷抽一台就够；通电小时类固件缺陷入场时触发不了，只能核对固件版本。

```text
$ python3 tools/arith.py sample 0.05 0.95
n = 59
$ python3 tools/arith.py sample 0.01 0.95
n = 299
$ python3 tools/arith.py sample 0.001 0.95
n = 2995
$ python3 tools/arith.py sample 0.01 0.99
n = 459
```

缺陷率 1% 要 299 台，0.1% 要 2,995 台；把握提到 99% 要 459 台。千分之一量级的单件缺陷只能每台都测。

### 6.5 备件池（`spares`）

$$\lambda = \frac{N \cdot \text{AFR} \cdot L}{365}, \qquad S = \min\Big\{S : \sum_{k=0}^{S} \frac{e^{-\lambda}\lambda^{k}}{k!} \ge \text{目标}\Big\}$$

出处：NIST/SEMATECH 手册的泊松分布[[32]](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)；正文见 [FAC-15](./15-repair-rma-spares.md) 第 3.1–3.5 节。

适用条件：失效独立、速率恒定、需求按拉下件数计，$`L`$ 用实测补货周期。FAC-15 第 3.5 节列了三种失效：NFF 抬高拉下率；批次失效让需求到常态的 7.1 倍，池子 2.6 天见底；Cloudflare PDX-04 恢复送电时坏掉的断路器比现场备件还多。

```text
$ python3 tools/arith.py spares 100000 0.015 14
mean demand 57.53, spares 76
$ python3 tools/arith.py spares 100000 0.015 14 0.999
mean demand 57.53, spares 82
$ python3 tools/arith.py spares 100000 0.015 3
mean demand 12.33, spares 21
$ python3 tools/arith.py spares 100000 0.015 60
mean demand 246.58, spares 284
$ python3 tools/arith.py spares 500 0.015 14
mean demand 0.29, spares 2
$ python3 tools/arith.py spares 100000 0.015 17
mean demand 69.86, spares 90
$ python3 tools/arith.py spares 100000 0.026316 14
mean demand 100.94, spares 125
```

10 万块盘、AFR 1.5%、补货 14 天，平均需求 57.53，99% 要 76 块，99.9% 要 82 块；补货 3 天 21 块，60 天 284 块。500 块盘要 2 块（0.40%），比例不能按机群线性缩放。合成一个池、补货变 17 天时 90 块，比 50 站各备 4 块共 200 块少 55%。最后一行是 NFF 43% 时的拉下率 $`1.5\%/(1-0.43)`$。

### 6.6 紧耦合训练作业串联 MTBF 与无中断存活率（`jobmtbf`）

$$\lambda_{\text{job}} = \frac{N_{\text{node}}}{1000}\cdot\frac{r}{24}, \qquad \text{MTBF}_{\text{job}} = \frac{1}{\lambda_{\text{job}}}, \qquad S(t) = e^{-\lambda_{\text{job}}\,t}$$

出处：Meta RSC 集群可靠性研究（提出串联 MTTF 缩放式并给出 RSC-2 轻载集群归因故障率 $`r_f = 2.34`$ 次/千节点天）[[38]](https://arxiv.org/abs/2410.21680)，以及 Llama 3 训练集群报告（16,384 张 H100、54 天 419 次意外中断，折合 3.79 次/千节点天）[[37]](https://arxiv.org/abs/2407.21783)；正文见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 第 1.2、1.3、3.1 节。

适用条件：全作业 $`N_{\text{node}}`$ 台节点串联耦合、单节点失效速率恒定为每千节点天 $`r`$ 次且彼此独立。共因掉电、交换机重启或坏节点反复重入（柠檬节点）会让实际中断偏离指数分布；软件检查点间隔寻优交由姊妹书 CTL-19 处理。

```text
$ python3 tools/arith.py jobmtbf 2048 2.34 24
job MTBF 5.01 h, 24h survival 0.83%
$ python3 tools/arith.py jobmtbf 2048 2.34 3
job MTBF 5.01 h, 3h survival 54.93%
$ python3 tools/arith.py jobmtbf 4096 2.34 24
job MTBF 2.50 h, 24h survival 0.01%
```

按 Meta RSC-2 轻载集群每千节点天 2.34 次归因节点故障计算，2,048 台 8 卡节点全作业串联 MTBF 只有 5.01 小时，连续跑满 24 小时不中断的概率仅 0.83%；规模翻倍到 4,096 台节点时串联 MTBF 再减半到 2.50 小时（若按 Llama 3 405B 折算的 3.79 次/千节点天代入，2,048 节点 MTBF 约为 3.09 小时）。

### 6.7 轨优化拓扑的分域备机池（`segspares`）

$$\lambda_{\text{seg}} = \frac{N_{\text{seg}}}{1000}\cdot r \cdot L, \qquad S_{\text{seg}} = \min\Big\{S : \sum_{m=0}^{S}\frac{e^{-\lambda_{\text{seg}}}\lambda_{\text{seg}}^{m}}{m!} \ge p_{\text{seg}}\Big\}, \qquad p_{\text{seg}} = p_{\text{all}}^{1/K}$$

出处：泊松分位数同 6.5 节[[32]](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)，轨优化组网下的分域约束见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 第 4.1、4.2、5.3 节。

适用条件：集群切成 $`K`$ 个不可跨借的热备域（如 SU / Rail 交换段），每域 $`N_{\text{seg}}`$ 台活跃节点，要求补货/维修周转 $`L`$ 天内全集群 $`K`$ 个域同时不断粮的联合概率达到 $`p_{\text{all}}`$。FAC-18 第 5.3 节的示意场景里，按全集群合池只备 48 台（每域 3 台），16 个域同时满配的联合概率跌到 6.1%。

```text
$ python3 tools/arith.py segspares 2048 1 2.34 7 0.99
lambda/seg 33.55, 48/seg x 1 = 48 spares (2.34%)
$ python3 tools/arith.py segspares 128 16 2.34 7 0.99
lambda/seg 2.10, 8/seg x 16 = 128 spares (6.25%)
```

同样 2,048 台节点、7 天维修周转、99% 全集群不断粮：全域合池（$`K=1`$）只需 48 台备机（2.34%）；切成 16 个不可跨借的 128 节点段后，每段要备 8 台、合计 128 台（6.25%），备机开销涨到 2.67 倍。

## 第 7 章 · 容量规划与能效：提前量按增长率的指数算

这两个式子都把一个看起来是常数的东西变成了变量：交付周期决定立项时点，电网决定冷却方式的真实耗水。

### 7.1 容量触发利用率（`trigger`）

$$u^* = \frac{1}{(1+g)^{L}}$$

出处：正文 [FAC-19](./19-power-capacity-supply-chain.md) 第 4.1–4.3 节；区域增长率对照取 PJM 2026 年负荷预测的夏季峰值 10 年年均增长 3.6%[[33]](https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf)，大型变压器交期取 NIAC 报告的约 120 周、范围 80–210 周[[34]](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)。

适用条件：固定增长率、通电一次给足，$`L`$ 取并行链里最长的一条。增长率误差随提前量放大，缓冲算法见 [CTL-10](https://zyaochen.github.io/sre-control/10-predictive-scaling-headroom/)；$`L`$ 也会变，FAC-19 第 5.3 节记录了 2022 年 Dominion 暂停劳登县新增数据中心负载。

```text
$ python3 tools/arith.py trigger 0.036 5
start the next block at 83.8% of current capacity
$ python3 tools/arith.py trigger 0.3 5
start the next block at 26.9% of current capacity
$ python3 tools/arith.py trigger 0.3 3.0833
start the next block at 44.5% of current capacity
$ python3 tools/arith.py trigger 0.3 4.5833
start the next block at 30.0% of current capacity
$ python3 tools/arith.py trigger 0.3 5.5833
start the next block at 23.1% of current capacity
$ python3 tools/arith.py trigger 0.3 7.25
start the next block at 14.9% of current capacity
```

区域增长 3.6% 时 83.8% 立项来得及，单园区年增长 30% 要在 26.9% 立项。后四行是 FAC-19 的方案（月数除以 12 代入）：先订变压器 37 个月 44.5%，研究后再订 55 个月 30.0%，预留 12 个月延误 23.1%，新建输电线路 87 个月 14.9%。

![增长 30% 时，交付 5 年要在 26.9% 立项](assets/22-facility-arithmetic/fig-08.svg)

### 7.2 源头水耗（`wue`）

$$\text{WUE}_{\text{source}} = \text{EWIF} \times \text{PUE} + \text{WUE}$$

出处：The Green Grid WP#35，EWIF 推荐值光伏与风电 0、燃气 0.8、燃煤 2.2、核电 3.3、美国火电总体 1.8 L/kWh[[35]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)；正文见 FAC-20 第 1.1–1.3 节。

适用条件：EWIF 取电网年平均，WUE 分子是现场加湿与冷却用水，分母是 IT 能耗。FAC-20 第 1.2 节的反例：拿年报总耗水除以数据中心总用电得到的约 1.00 L/kWh，分子含办公室用水、分母不是 IT 用电，不是 WUE。

```text
$ python3 tools/arith.py wue 0.3 1.15 1.8
WUE_source 2.37 L/kWh
$ python3 tools/arith.py wue 0 1.35 1.8
WUE_source 2.43 L/kWh
$ python3 tools/arith.py wue 0.3 1.15 0
WUE_source 0.30 L/kWh
$ python3 tools/arith.py wue 0 1.35 0
WUE_source 0.00 L/kWh
```

火电电网下，零蒸发风冷（PUE 1.35）源头耗水 2.43 L/kWh，比蒸发冷却（PUE 1.15、WUE 0.30）的 2.37 还多；电网换成风光，风冷才真正节水。

## 第 8 章 · 复算脚本 `tools/arith.py`：约定与常见误用

### 8.1 约定与参数签名

脚本只用标准库。参数按浮点读入，个数类参数取整，比例一律写小数（5% 写 0.05）；参数不合法时向标准错误打印 `error: ...` 并以退出码 2 结束，不带参数时打印用法。

| 章 | 子命令与参数（方括号内为默认值） |
|---|---|
| 1 | `nplus <N> [r=1]`、`afterloss <ρ> <k>`、`chain <η...>`、`series <A...>`、`parallel <A...>`、`downtime <A>`、`betakoon <q> <β> <k> <n>` |
| 2 | `relay <确认s> <启动s> <并机s> <步数> <每步s>`、`gensets <站点kW> <单机kW> <f> [冗余=1]`、`battlife <寿命> <ΔT> <减半步长>`、`kva3 <V_LL> <A> [f=0.8]`、`neutral <Ia> <Ib> <Ic>`、`rms <P_high> <P_low> [占空比=0.5]` |
| 3 | `airflow <kW> <ΔT> [海拔m=0]`、`bypass <Q_IT> <β>`、`fan <转速比>` |
| 4 | `liquid <kW> <ΔT> [介质=water40]`（另可写 `pg25`、`oil`）、`hammer <ρ> <a> <Δv>`、`rise <kW> <C kJ/℃>`、`tes <kW> <分钟> <ΔT_w> <FOM>` |
| 5 | `returnperiod <T> <年数> [站点数=1]`、`rtt <km> <k>`、`maxdist <ms> <k>`、`commoncause <u> <β>` |
| 6 | `afr <失效数> <盘日>`、`mtbf <小时>`、`arrhenius <T_使用> <T_应力> <eV>`、`sample <p> [c=0.95]`、`spares <N> <AFR> <补货天数> [目标=0.99]`、`jobmtbf <节点数> <千节点天率> [小时=24]`、`segspares <每域节点数> <域数> <千节点天率> <周转天数> [目标=0.99]` |
| 7 | `trigger <g> <L年>`、`wue <现场WUE> <PUE> <EWIF>` |

在仓库根目录跑单测和几个错误输入：

```text
$ python3 -m unittest discover -s tools -p 'test_arith.py'
........
----------------------------------------------------------------------
Ran 8 tests in 0.003s

OK
```

```text
$ python3 tools/arith.py bypass 2488 1.0
error: bypass share must be in [0, 1)
$ python3 tools/arith.py afterloss 0.5 1
error: need at least 2 systems
$ python3 tools/arith.py nosuch 1
error: unknown command nosuch
```

单测把各组代表算例钉在正文数字上；改脚本后先跑单测，再对照本篇的终端输出。

### 8.2 评审中的六种误用

![算式和现场对不上时，先查哪条前提没成立](assets/22-facility-arithmetic/fig-09.svg)

- **把独立当成默认**：`parallel` 和 `returnperiod` 的站点数都默认独立。并联路径之间有共用开关柜、共用接地保护，站点之间有同一场风暴时，改用 `betakoon` 或 `commoncause`，β 从事件记录里估。
- **用常态负载率判断冗余**：每路 60% 看着有余量，要用 `afterloss` 算失去一路以后的值；冷机还要先按环温降额。
- **电压和电流口径混用**：`kva3` 要线电压，三相合计容量也掩盖不了单相过载，按相再算一遍 `neutral`。
- **把需求当成送达**：`airflow` 和 `liquid` 算的是需要多少，旁通、回流、滤芯脏堵决定送到多少。
- **小样本排序**：`afr` 的区间上下界相差几倍时不参与排序；`mtbf` 换算出的 AFR 只是工况内的总体平均。
- **把变量当成常数**：`trigger` 的 $`L`$ 和 `wue` 的 EWIF 都随电网变化，评审时写明取值日期和来源。

算式和现场对不上时，先问哪条前提在现场不成立，再决定换模型还是换参数。

## 第 9 章 · Runbook：容量与设施参数评审核对清单

- [ ] **UPS 模块负载率**：按模块数跑 `python3 tools/arith.py nplus <N> <r>`，再乘 0.9 红线。实测单模块负载高于结果时，补模块或把负载迁出（1.1 节）。
- [ ] **失去一路后的负载**：按每路当前峰值跑 `python3 tools/arith.py afterloss <ρ> <k>`。输出超过 100% 时不放行单路检修，先调平或减载（1.2 节）。
- [ ] **冷机组的 N+1**：用当季设计环温下的降额冷量算 $`\rho`$，跑 `python3 tools/arith.py afterloss <ρ> <台数>`。超过 100% 时，在热浪预警前准备分级卸载（1.2 节）。
- [ ] **共因进可用性评估**：设计报告里的冗余可用性按 `python3 tools/arith.py betakoon <q> 0.05 <k> <n>` 重算。报告值比 β = 5% 的结果好一个数量级以上时，要求补共因分析（1.7 节）。
- [ ] **人工接力时长**：用自动序列参数跑 `python3 tools/arith.py relay <...>`，并实测一次人工接力。人工时长超过老化后电池时长的 80% 时，改规程或加电池（2.1 节）。
- [ ] **柴发额定类型**：按铭牌额定类型取 $`f`$，跑 `python3 tools/arith.py gensets <站点kW> <单机kW> <f>`。装机台数少于输出时，容量评估不通过（2.2 节）。
- [ ] **电池室温度**：用年均温度与 25 ℃ 的差跑 `python3 tools/arith.py battlife <寿命> <ΔT> 8`。结果短于剩余服役计划时提前排更换（2.3 节）。
- [ ] **回路与相电流**：跑 `python3 tools/arith.py kva3 <V_LL> <A> <f>` 与 `neutral <Ia> <Ib> <Ic>`，电流取对侧检修时本侧的值。任一相超过断路器在当地环温下的长期电流时，先调相再检修（2.4、2.5 节）。
- [ ] **液冷流量余量**：跑 `python3 tools/arith.py liquid <kW> <ΔT> pg25`。各托盘实测流量低于输出的 90% 时，查滤芯压差和快插锁紧（4.1 节）。
- [ ] **隔离阀动作时间**：跑 `python3 tools/arith.py hammer <ρ> <a> <v>`。输出高于快插最大工作压力时，确认支路隔离用秒级动作的阀门（4.2 节）。
- [ ] **失冷窗口与降载阈值**：跑 `python3 tools/arith.py rise <kW> <C>`，算到第一级告警温度的分钟数。分钟数短于人工响应时间时，降载改为自动触发（4.3 节）。
- [ ] **备件池**：用实测补货周期跑 `python3 tools/arith.py spares <N> <AFR> <天数>`。现有库存低于输出，或按型号、批次统计的拉下率超过基线 2 倍时，按新的 λ 重算并补货（6.5 节）。
- [ ] **容量立项时点**：用实测年增长率和最长链交付周期跑 `python3 tools/arith.py trigger <g> <L>`。当前利用率已高于输出时启动下一期（7.1 节）。

## 延伸阅读

- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：第 4 章 β 因子与整站串联的完整推导
- 📎 [FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)：备件池的满足率曲线与合池取舍
- 📎 [SRE-28｜索引｜可靠性算术速查：七组公式、适用条件与复算脚本](https://zyaochen.github.io/sre-runbook/28-reliability-arithmetic/)：错误预算、串并联与尾延迟算术
- 📎 [CTL-22｜索引｜控制工程算术速查：七组公式、适用条件与复算脚本](https://zyaochen.github.io/sre-control/22-control-arithmetic/)：排队、回路增益与功率封顶的算术

## 参考文献

[1] A. Mosleh, D. M. Rasmuson, F. M. Marshall. Guidelines on Modeling Common-Cause Failures in Probabilistic Risk Assessment, NUREG/CR-5485 (U.S. Nuclear Regulatory Commission, 1998) [https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)

[2] Magnus K. Herrlin. Data Center Air Management Research, Application Assessment Report #0912 (Pacific Gas and Electric Company Emerging Technologies Program / ANCIS Incorporated, 2010) [https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)

[3] Paul Lin, Simon Zhang, Jim VanGilder. Data Center Temperature Rise During a Cooling System Outage, White Paper 179 Rev 1 (Schneider Electric, 2014) [https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)

[4] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.4.5.1 Constant repair rate (HPP/exponential) model [https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)

[5] Kevin McCarthy, Victor Avelar. Comparing UPS System Design Configurations, White Paper 75 Rev 4 (Schneider Electric, 2016) [https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)

[6] My Ton, Brian Fortenbery, William Tschudi. DC Power for Improved Data Center Efficiency (Lawrence Berkeley National Laboratory, 2008) [https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)

[7] Luiz André Barroso, Urs Hölzle, Parthasarathy Ranganathan. The Datacenter as a Computer: Designing Warehouse-Scale Machines, Third Edition, Chapter 4: Data Center Basics: Building, Power, and Cooling (Springer, Synthesis Lectures on Computer Architecture, 2019) [https://doi.org/10.1007/978-3-031-01761-2_4](https://doi.org/10.1007/978-3-031-01761-2_4)

[8] IEEE. IEEE 3006.7-2013 Recommended Practice for Determining the Reliability of 7x24 Continuous Power Systems in Industrial and Commercial Facilities (2013) [https://standards.ieee.org/ieee/3006.7/4446/](https://standards.ieee.org/ieee/3006.7/4446/)

[9] W. Pitt Turner IV, John H. Seader, Vince Renaud, Kenneth G. Brill. Tier Classifications Define Site Infrastructure Performance, White Paper TUI3026F (Uptime Institute, 2008) [https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)

[10] Steve Gandy. The Importance Of Considering Common Cause with Redundant Systems (exida, 2023) [https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems](https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems)

[11] Brady Eifrid. Understanding NFPA 110, White Paper G26-27 (Rehlko, 2025) [https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)

[12] Pedro Ponte. Transient Performance of Generating Sets, White Paper 5544386 (Cummins, 2025) [https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)

[13] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[14] Victor Avelar, Martin Zacho. Battery Technology for Data Centers: VRLA vs. Li-ion, White Paper 229 Rev 1 (Schneider Electric, 2018) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)

[15] Legrand (Server Technology, Raritan). The iPDU Handbook: A Definitive Guide to Intelligent Rack Power Distribution, Third Edition (n.d.) [https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)

[16] Thomas A. Domitrovich. 100% vs 80%: Choosing the right OCPD solution (IAEI Magazine, 2016) [https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/)

[17] ABB. Electrical installation solutions for buildings, technical details: Miniature circuit breakers (2019) [https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)

[18] Neil Rasmussen. Hazards of Harmonics and Neutral Overloads, White Paper 26 Rev 1 (Schneider Electric, n.d.) [https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN](https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN)

[19] Kevin Brown, Wendy Torell, Victor Avelar. Choosing the Optimal Data Center Power Density, White Paper 156 Rev 0 (Schneider Electric, 2014) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN)

[20] Otto Van Geet, David Sickinger (NREL) & U.S. DOE FEMP. Best Practices Guide for Energy-Efficient Data Center Design, Revised July 2024 (2024) [https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)

[21] Open Compute Project. Base Specification for Single-Phase Propylene Glycol-Based Cold Plate Coolants (PG 25), Version 1.0.0 (2026) [https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)

[22] Open Compute Project. Cooling Environments: Cold Plate Sub-Project Design Specification — Universal Quick Disconnect (UQD), Version 2.0.0 (2026) [https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)

[23] A. Bhatia. Air Conditioning with Thermal Energy Storage, Course No. M04-028 (CED Engineering, n.d.) [https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf)

[24] Paul A. Ensminger, Daniel M. Wagner, Amanda Whaling. Magnitude and Frequency of Floods in the Coastal Plain Region of Louisiana, 2016, USGS Scientific Investigations Report 2024–5031 (2024) [https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf](https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf)

[25] Corning. Corning SMF-28e Optical Fiber Product Information, PI1344 (2005) [https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)

[26] Andy Klein. Backblaze Drive Stats for Q3 2016: Hard Drive Failure Rates (Backblaze Blog, 2016) [https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/](https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/)

[27] Backblaze. Backblaze Drive Stats for Q2 2026 (Backblaze Blog, 2026) [https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)

[28] Western Digital. Ultrastar DC HC550 Data Sheet [https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)

[29] Bianca Schroeder, Garth A. Gibson. Disk Failures in the Real World: What Does an MTTF of 1,000,000 Hours Mean to You? (USENIX FAST, 2007) [https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)

[30] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.1.5.1 Arrhenius [https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)

[31] NIST/SEMATECH. e-Handbook of Statistical Methods, 6.2.1 What is Acceptance Sampling? [https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm)

[32] NIST/SEMATECH. e-Handbook of Statistical Methods, 1.3.6.6.19 Poisson Distribution [https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)

[33] PJM Interconnection. 2026 PJM Load Forecast Report, Wayback Machine snapshot (2026) [https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf](https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf)

[34] President's National Infrastructure Advisory Council. Addressing the Critical Shortage of Power Transformers to Ensure Reliability of the U.S. Grid (2024) [https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)

[35] The Green Grid. Water Usage Effectiveness (WUE): A Green Grid Data Center Sustainability Metric, White Paper #35 (2011，Internet Archive 存档) [https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)

[36] Stuart Sheehan, Allegia (Gia) Wiryawan. Retrofitting Existing Power Systems for AI Clusters, White Paper 126 Version 1 (Schneider Electric, 2025) [https://download.schneider-electric.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)

[37] Aaron Grattafiori et al. The Llama 3 Herd of Models (arXiv:2407.21783, 2024) [https://arxiv.org/abs/2407.21783](https://arxiv.org/abs/2407.21783)

[38] Apostolos Kokolis, Michael Kuchnik, John Hoffman et al. Revisiting Reliability in Large-Scale Machine Learning Research Clusters (IEEE HPCA 2025 / arXiv:2410.21680) [https://arxiv.org/abs/2410.21680](https://arxiv.org/abs/2410.21680)

---

上一篇：[FAC-21｜索引｜设施排障 Runbook 总表与公开设施事故案例库](./21-facility-runbook-index.md) · [目录](./README.md)
