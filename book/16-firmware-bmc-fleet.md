# FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全

> **一句话**：一台服务器上有多份可更新的固件（BMC、BIOS、CPU 微码、网卡、磁盘），机群里同一型号的机器跑着同一份固件，这让管理变得简单，也让同一个缺陷同时落在成千上万台机器上。固件机群管理回答三件事：每台机器实际在跑哪个版本，新版本怎样分批推进、坏了能不能退回去，以及承载这一切的带外通道自己会不会成为单点和入口。
>
> 🎯 **这篇文档解决什么问题**：线上常见四个反直觉现象。第一，升级任务报告成功，版本号也变了，机器上实际运行的仍是旧固件：OpenBMC 的新镜像要等 BMC 重启才生效，iLOBleed 植入会伪造整个升级过程和版本号。第二，固件回滚不像软件回滚：NIST SP 800-193 要求认证更新机制能阻止未经授权地回到有已知漏洞的旧版本，Redfish 用 `LowestSupportedVersion` 标出厂商建议的下限。第三，机柜级分散挡不住同一版固件：GitHub 2016 年一次短暂的供电扰动后，超过 25% 的服务器重启，其中同一硬件类别的机器因一个已知固件问题认不到自己的盘，受影响的 Redis 集群成员分布在不同机柜，仍然全部离线。第四，IPMI 2.0 的 RAKP 认证在规范层面就会把口令哈希交给请求方，没有简单的修复办法，主要靠网络隔离和强口令缓解；2019 年仍有 47,339 个 Supermicro BMC 的虚拟介质服务直接暴露在互联网上。
>
> 使用方式：第 1 章讲 BMC、IPMI 与 Redfish；第 2 章讲版本漂移的读取、成因与机群规模的采集；第 3 章讲分批升级的生效条件、节奏算术、不可降级与带外依赖；第 4 章讲补丁节奏、网络隔离和固件完整性核对；第 5 章复盘 GitHub 2016 年的固件故障与 2018 年微码的叫停与回退，另有一个 BMC 补丁战役的示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月，算例由 `calc/16.py` 复算。

## 导读 · 先给结论

- **IPMI 已经停止演进，Redfish 是它的继任者**：IPMI 的四家发起方 2020 年 6 月联合声明不再计划更新 IPMI 规范，并以 DMTF 的 Redfish 为更现代接口的例子 [[1]](https://www.intel.com/content/www/us/en/products/docs/servers/ipmi/ipmi-home.html)；Redfish 规范 1.25.0 版（2026-08-07）把自己定位为可互操作、多厂商、具备带外能力的管理接口，首要面向大型与超大规模环境 [[2]](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)。OCP 已把 Redfish 定为其平台的带外管理接口 [[3]](https://github.com/opencomputeproject/HWMgmt-OCP-Profiles)。
- **版本号有三种，只有一种算数**：Redfish 的软件清单区分 `Staged`（已排队等待激活）与 `Active`（正在运行）[[4]](https://redfish.dmtf.org/schemas/v1/SoftwareInventory.v1_15_0.json)；固件更新白皮书把安装和激活列为两个阶段，中间可能隔着一次复位 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。按本篇示意参数，2 万台机群每周进来 150 台新机和 40 个返修件，若全部等 90 天一次的升级战役，战役前离基线的机器达 2,442.9 台（12.2%）；入场时就升级，降到 54.3 台。
- **分批升级的节奏由排空上限和重启窗口决定**：示意参数下，2 万台、同时排空不超过 5%、每台 75 分钟、每天 8 小时窗口，四批（含三段浸泡期）要 14 天。随机抽 20 台做金丝雀，碰到只占机群 0.5% 的那类机器的概率是 9.5%；稀有组合要按组合分层抽。
- **回滚要提前设计**：NIST SP 800-193 要求认证更新机制能阻止未经授权地回到有已知弱点的旧版本，并允许回滚流程要求操作者物理在场 [[6]](https://doi.org/10.6028/NIST.SP.800-193)。2018 年 1 月，Red Hat 把 Spectre 变种 2 的微码更新回退到 1 月 3 日之前最后一个已知良好的版本 [[7]](https://access.redhat.com/errata/RHSA-2018:0093)，6 天后 Intel 建议停止部署当时的微码 [[8]](https://support.microsoft.com/help/4078130)。
- **BMC 漏洞已进入在野利用名录**：AMI MegaRAC 的 CVE-2024-54085 是 Redfish 主机接口上的认证绕过，2025 年 6 月 25 日被 CISA 列入已知被利用漏洞（KEV）目录，联邦机构的修复期限是 21 天后 [[9]](https://www.cisa.gov/known-exploited-vulnerabilities-catalog?field_cve=CVE-2024-54085)；从 AMI 发布公告到列入 KEV 用了 106 天，补丁要从 AMI 经服务器厂商再到用户，打补丁要停机 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)。

本篇是硬件可靠性维度的第四篇。[FAC-13](./13-hardware-failure-rates.md) 讲部件按什么速率坏，[FAC-14](./14-burn-in-acceptance.md) 讲上线前按厂商版本号核对固件基线，[FAC-15](./15-repair-rma-spares.md) 讲维修闭环。本篇回答成千上万份固件怎样保持在已知版本、怎样安全地换成新版本。在物理故障域维度上，同一版固件和同一批次、同一天上电一样，是一种跨机柜、跨机房的共享；在电力连续性和热余量维度上，BMC 是读取 PSU 输入状态（[FAC-01](./01-power-chain.md)）、进风温度（[FAC-05](./05-air-cooling-airflow.md)）和执行有序关机（[FAC-08](./08-thermal-ride-through.md)）的那条通道。

![BMC 在主机之下，固件升级与遥测都走它](assets/16-firmware-bmc-fleet/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 带外管理 | BMC 是什么，IPMI 与 Redfish 差在哪 | 常开的嵌入式计算机、RMCP+/RAKP、Redfish 资源模型 | `ipmitool`、Redfish |
| 第 2 章 · 版本漂移 | 机群里每台机器实际跑哪个版本 | `Staged` 与 `Active`、Little 定律、轮询与事件 | `FirmwareInventory`、`nvme fw-log` |
| 第 3 章 · 分批升级 | 怎样分批，坏了能不能退 | 生效条件、排空上限、金丝雀覆盖、防回滚 | `UpdateService`、`calc/16.py` |
| 第 4 章 · 带外安全 | 漏洞出来以后多快补完，补之前靠什么挡 | KEV 时限、管理网隔离、主机侧通道、完整性度量 | KEV、资产清单、SP 800-193 |
| 第 5 章 · 公开事故 | 固件缺陷和固件回退在现场是什么样 | 同一硬件类别认不到盘、微码叫停与回退 | GitHub 与 Red Hat、Microsoft 的公开文件 |
| 第 6 章 · Runbook | 日常与补丁战役时逐项查什么 | 12 项可量化检查 | Redfish、`ipmitool`、`calc/16.py` |

## 第 1 章 · 带外管理：BMC、IPMI 与 Redfish

BMC 是插上电源线就开始运行的另一台计算机，它能做到的事等同于站在机器旁边的人能做到的事。

### 1.1 BMC：主机之下的另一台计算机

Redfish 规范把 BMC 定义为一种嵌入式设备或服务，通常是计算机系统里一颗独立的微处理器或片上系统，带有自己的固件，负责带外的系统监控与管理任务 [[2]](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)。Facebook 在 2015 年开源 OpenBMC 时描述过它的硬件：BMC 通常是一颗片上系统，有自己的 CPU、内存、存储和大量 I/O，连接传感器读取环境温度、驱动风扇，还提供远程电源控制、串口重定向（serial over LAN）以及主机 CPU 和内存的监控与错误日志；慢速 CPU、不到 32 MB 的闪存和不到 256 MB 的内存是常见配置 [[11]](https://engineering.fb.com/2015/03/10/core-infra/introducing-openbmc-an-open-software-framework-for-next-generation-system-management/)。

两个性质决定了它在机群运维里的位置。第一，它常开。Amnpardaz 对 HPE iLO 的分析写道，iLO 在电源线接上的那一刻就启动，加载一个完整的专有操作系统，即使主机关机，它的服务也照常可用；iLO 固件以二进制文件形式存放在 SPI 闪存里，容量常见为 16 MB [[12]](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)。第二，它的权限在操作系统之上。HD Moore 2013 年的文章总结为：能访问 BMC，实际上就等于能物理接触这台主机，可以监控、重启、重装主机，多数系统还提供交互式 KVM 和虚拟介质 [[13]](https://www.rapid7.com/blog/post/2013/07/02/a-penetration-testers-guide-to-ipmi/)。

这两个性质是一体两面。内核崩溃、网络配置推错、操作系统起不来时，BMC 往往是唯一还能远程摸到机器的通道（第 5.1 节 GitHub 靠远程控制台截图判断出服务器认不到盘）；落到攻击者手里，操作系统层的控制都被绕过。

### 1.2 IPMI：一个已经停止演进的协议

IPMI 是一组规范，定义了本地总线和网络上与 BMC 通信的协议，有 1.5 和 2.0 两个版本，网络协议使用 UDP 623 端口 [[13]](https://www.rapid7.com/blog/post/2013/07/02/a-penetration-testers-guide-to-ipmi/)。`ipmitool` 的 `lanplus` 接口对应 IPMI 2.0 的 RMCP+ 会话，会话建立使用一种叫 RAKP 的对称挑战应答协议；`mc info` 子命令显示 BMC 的设备版本、固件版本、支持的 IPMI 版本和厂商 ID [[14]](https://manpages.debian.org/bookworm/ipmitool/ipmitool.1.en.html)；`ipmitool` 里的固件升级靠 `hpm` 子命令（按 PICMG HPM.1 文件升级组件）和 `fwum`、`ime` 这类厂商子命令 [[14]](https://manpages.debian.org/bookworm/ipmitool/ipmitool.1.en.html)。

```text
$ export IPMI_PASSWORD=...          # -E 从环境变量读口令，不把口令留在进程列表里
$ ipmitool -I lanplus -H "$BMC" -U "$BMC_USER" -E mc info
$ ipmitool -I lanplus -H "$BMC" -U "$BMC_USER" -E sdr type Temperature
```

IPMI 2.0 有一个规范层面的问题：RAKP 认证允许远程攻击者从 BMC 的 RAKP 消息 2 响应里拿到 HMAC，进而离线猜测口令，NVD 把它登记为 CVE-2013-4786 [[15]](https://nvd.nist.gov/vuln/detail/CVE-2013-4786)。HD Moore 的说明是，这一问题是 IPMI 规范的关键部分，没有简单的修复办法，除了把所有 BMC 隔离到单独的网络 [[13]](https://www.rapid7.com/blog/post/2013/07/02/a-penetration-testers-guide-to-ipmi/)。同年，美国 US-CERT 发布 TA13-207A 告警，建议把 IPMI 流量（通常是 UDP 623）限制在管理 VLAN 内、设置强且唯一的口令、关闭允许绕过认证的 cipher 0 和匿名登录，并指出几乎没有工具能发现 BMC 是否已被入侵 [[16]](https://www.cisa.gov/news-events/alerts/2013/07/26/risks-using-intelligent-platform-management-interface-ipmi)。

协议本身也停了。IPMI 的发起方 Dell、HPE、NEC 与 Intel 2020 年 6 月发布联合声明：不计划、也不应期待 IPMI 规范的后续更新，鼓励设备厂商和 IT 管理者考虑更现代的系统管理接口，并以 DMTF 的 Redfish 为例；声明还提到 Redfish 使用 IPMI 的 Group ID 值 0x52（ASCII 的 R）[[1]](https://www.intel.com/content/www/us/en/products/docs/servers/ipmi/ipmi-home.html)。存量机型仍会长期提供 IPMI，它在机群里的合理角色是兼容读取，新的自动化写在 Redfish 上。

### 1.3 Redfish：资源模型里的固件

Redfish 规范定义了一个可互操作、多厂商、远程且具备带外能力的接口所需的协议、数据模型和行为，规范写明首要面向大型与超大规模环境，同时也能用于单台系统管理；它的规范性引用包括 HTTP、TLS、JSON 和 OData 4.0 [[2]](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)。客户端用 HTTPS 上的 GET、PATCH、POST 操作资源，认证可以用 HTTP 基本认证，也可以建立会话后带 `X-Auth-Token` 令牌；服务根是 `/redfish/v1/`，其余资源从这里按链接逐级导航 [[2]](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)。

与固件有关的资源集中在 `UpdateService` 下 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)：

- `FirmwareInventory` 指向一组软件清单资源，收录一般称为平台固件、不在主机操作系统里运行的组件；`SoftwareInventory` 收录在主机操作系统上下文里运行的软件，如驱动 [[17]](https://redfish.dmtf.org/schemas/v1/UpdateService.v1_17_1.json)。
- `SimpleUpdate` 动作是拉取式更新：客户端给出镜像的 `ImageURI`，由服务去下载并安装 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。
- `MultipartHttpPushUri` 是推送式更新：客户端按 RFC 7578 的多部分表单 POST 更新参数和镜像本身；早期厂商自定义的 `HttpPushUri` 方式已被弃用 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。

OCP 的硬件管理项目把 Redfish 定为 OCP 平台的带外管理接口，并以互操作配置文件（profile）规定实现要支持哪些资源和属性，配置文件可以交给 Redfish Interop Validator 做一致性测试 [[3]](https://github.com/opencomputeproject/HWMgmt-OCP-Profiles)。采购时把配置文件写进验收条件，免得上线后才发现某个机型缺 `FirmwareInventory`。

![IPMI 已停止演进，Redfish 承接带外管理](assets/16-firmware-bmc-fleet/fig-02.svg)

### 1.4 一台服务器上有哪些固件

DMTF 的固件更新白皮书开篇就写明，一个计算系统可能包含多份固件镜像，安装者可以是 BMC、执行固件的设备自己，或者独立运行、运行在操作系统里的软件 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。OCP S.A.F.E. 项目对数据中心设备的描述更具体：CPU、GPU、FPGA 这类处理器件，以及网卡、加速器、存储设备这类外设，都运行可更新的固件和微码，它们的来源和供应链完整性需要严格的安全保证 [[18]](https://www.opencompute.org/projects/ocp-safe-program)。

一台服务器上至少有五类：BMC 固件；BIOS/UEFI 和 CPU 微码；网卡固件；磁盘与 SSD 固件；GPU、电源、RAID 卡这类部件固件。它们的升级通道、生效条件和能否退回各不相同（第 3.1 节），第一步是都列进清单。

## 第 2 章 · 版本漂移：先知道每台机器实际跑的是什么

版本漂移的根源不在升级失败，而在机群一直在进新东西：新机、返修件和备件，大多带着出厂时的旧固件进门。

### 2.1 版本从哪里读

Redfish 的 `FirmwareInventory` 是第一选择。每个成员是一个 `SoftwareInventory` 资源，常用属性有 `Version`、`Updateable`（更新服务能否更新它，为 `false` 时只供报告）、`ReleaseDate`、`LowestSupportedVersion`、`WriteProtected`，以及较新版本里的 `Active`、`Staged`；早期版本里的 `Measurement`（DSP0274 定义的度量块）自 v1.6.0 起已弃用，改由 `ComponentIntegrity` 资源承载[[4]](https://redfish.dmtf.org/schemas/v1/SoftwareInventory.v1_15_0.json)。DMTF 的 Redfish-Tacklebox 提供了现成的读取工具，示例输出逐项列出 BMC、存储与 BIOS 固件的版本、厂商和发布日期 [[19]](https://github.com/DMTF/Redfish-Tacklebox/blob/main/docs/rf_firmware_inventory.md)：

```text
$ rf_firmware_inventory.py -u "$BMC_USER" -p "$BMC_PASS" -r "https://$BMC" -details
```

带内可以交叉核对：`ipmitool mc info` 读 BMC 固件版本 [[14]](https://manpages.debian.org/bookworm/ipmitool/ipmitool.1.en.html)；NVMe 盘的 `nvme fw-log` 列出各固件槽位里的版本；SAS 与 SATA 盘的固件版本用 `smartctl -i` 读，FAC-14 第 3.3 节给过按型号与固件对照厂商公告的做法。带外与带内的版本不一致，本身就是一条线索：要么清单缓存过期，要么第 2.2 节的暂存状态没有处理完，要么第 4.4 节的情形。

### 2.2 已安装不等于正在运行

DMTF 白皮书把一次固件更新分成六个阶段：把镜像传到系统、在系统上校验、传到目标设备、在设备上校验、安装、激活；安装与激活之间可能有一个需要人或流程介入的状态，比如复位 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。任务的消息里会出现 `Update.1.0.AwaitToActivate`（等待某个动作以继续激活）和 `Base.1.10.ResetRequired`（需要复位某个组件才能完成）[[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。

不同实现把这段间隙暴露成不同的样子。OpenBMC 的代码更新文档写明，运行中的 BMC 镜像在 BMC 重启前不会改变，主机固件镜像要等主机上电或重启才更新 [[20]](https://github.com/openbmc/docs/blob/master/architecture/code-update/code-update.md)。NVMe 的 Firmware Commit 命令有多种提交动作：动作 1 替换槽位镜像并在下次复位时激活，动作 3 请求不复位立即激活；手册写明，命令本身不会自动复位设备，而复位通常是完成激活所必需的 [[21]](https://manpages.debian.org/bookworm/nvme-cli/nvme-fw-commit.1.en.html)。

![版本号变了，不等于新固件已经在跑](assets/16-firmware-bmc-fleet/fig-03.svg)

所以一台机器的固件版本其实有三个值：变更系统里登记的目标版本，设备上已经写入、排队等待激活的版本，正在运行的版本。Redfish 的 `Staged` 与 `Active` 属性正是为区分后两者而设：`Active` 表示这份镜像正在一个或多个目标上运行，`Staged` 表示它已排队，等下一次激活请求 [[4]](https://redfish.dmtf.org/schemas/v1/SoftwareInventory.v1_15_0.json)。漂移检测按运行中的版本统计；只看任务状态或只看 `Version`，会把成百上千台待重启的机器算成已完成。

### 2.3 漂移从哪里来：Little 定律

离开基线的机器数是一个排队量。按 Little 定律，平均在队里的数量等于到达速率乘以平均停留时间 $`L = \lambda W`$。到达的来源有三类：新机，Eclypsium 的说法是新设备几乎总是带着旧固件出厂 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)；返修和备件，主板、盘、网卡换上去时带着库存时的版本；以及升级失败或漏掉的机器。

示意参数：机群 2 万台，每周到货 150 台新机、换上 40 个返修件，二者都带着低于基线的固件，每 90 天做一次全机群升级战役。运行 `calc/16.py` 第 1 节：

```text
== 1. Firmware drift, Little's law (illustrative)
  inflow: new 21.43/day, RMA parts 5.71/day, total 27.14/day
  A campaign every 90 d: peak 2,442.9 (12.2%), mean 1,221.4 (6.1%)
  B intake gate 2 d for new servers: peak 557.1 (2.8%), mean 300.0 (1.5%)
  C gate new servers and RMA parts within 2 d: 54.3 (0.27%)
```

![入场不升级，战役前离基线的机器到 2,442.9 台](assets/16-firmware-bmc-fleet/fig-04.svg)

只靠季度战役（策略 A），每天进来 27.14 台，战役前一刻有 2,442.9 台（12.2%）不在基线上，平均 1,221.4 台。新机在入场验收时 2 天内升到基线（策略 B），峰值降到 557.1 台，剩下的几乎全是返修件；换件时同步升级（策略 C），稳态只有 54.3 台（0.27%）。到达速率不变，降的是停留时间 $`W`$：漂移治理的主要杠杆在入口；只把战役间隔从 90 天减半到 45 天，峰值也只降到 1,221.4 台，仍是策略 B 的两倍多。

漂移还有一个维度：组合数。5 个机型、3 个 BIOS 版本、3 个 BMC 版本、2 个网卡固件版本、4 个 SSD 固件版本，可能的组合有 360 种。故障往往只在某个组合上出现，例如某版 BIOS 配某版网卡固件；第 3.2 节的金丝雀覆盖按组合计算。

### 2.4 机群规模的采集与批量操作

FAC-05、FAC-07 与 FAC-08 都用 Redfish 读进风温度、风扇转速、液冷 CDU 状态，并在失冷时批量下发关机。放到整个机群，有两个量要先算清楚：采集端和每台 BMC 的请求率，以及一次批量动作要多久。

Redfish 规范定义了两种事件方式：推送式，服务在检测到事件时向客户端订阅的地址 POST 消息；以及 SSE 式，客户端对 `ServerSentEventUri` 做一次 GET，服务保持连接并持续推送 [[2]](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)。SSE 断线后，服务应接受客户端带上的 `Last-Event-ID` 头以便续传 [[2]](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)。SSE 流可以按 `MetricReportDefinition` 过滤，只接收遥测服务生成的度量报告 [[2]](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)。告警走事件，周期性温度曲线轮询或订阅度量报告，看 BMC 实现支持到哪一步。

```text
== 2. Redfish polling and batched out-of-band actions (illustrative)
  20,000 BMCs x 8 GET every 60 s: collector 2,666.7 req/s, per BMC 0.13 req/s
  20,000 BMCs x 8 GET every 10 s: collector 16,000.0 req/s, per BMC 0.80 req/s
  daily firmware inventory 16 GET/server: 320,000 GET/day = 3.7 req/s
  batch action on 20,000 hosts, 3 s each, concurrency 50: 1,200 s = 20.0 min
  batch action on 20,000 hosts, 3 s each, concurrency 200: 300 s = 5.0 min
  batch action on 20,000 hosts, 3 s each, concurrency 1000: 60 s = 1.0 min
```

示意参数下，每台 BMC 每轮 8 个 GET、60 秒一轮，采集端要承受每秒 2,666.7 个请求；把间隔缩到 10 秒，采集端到每秒 16,000 个，每台 BMC 每秒 0.80 个。BMC 的 CPU 和内存都很小（第 1.1 节），轮询间隔缩短时先在少量机器上观察 BMC 的响应时间。固件清单变化慢，每天一轮 16 个 GET 只合每秒 3.7 个请求。

批量动作按 Little 定律算：并发 $`C`$、单台耗时 $`d`$，完成 $`N`$ 台要 $`N d / C`$。单台 3 秒时，2 万台在并发 50 下要 20.0 分钟，并发 200 下 5.0 分钟。FAC-08 的有序卸载以分钟计，并发度要按那里的时间预算倒推，同时受管理网交换机和采集端的承载约束。

## 第 3 章 · 固件分批升级：重启窗口、不可降级与带外依赖

固件升级和应用发布共享同一套分批纪律，区别在三个约束：多数固件要重启才生效，有些固件退不回去，升级本身依赖带外通道。

### 3.1 各类固件的生效条件不同

Redfish 用 `ApplyTime` 描述更新何时生效，取值有 `Immediate`、`OnReset`、`AtMaintenanceWindowStart`、`InMaintenanceWindowOnReset`、`OnStartUpdateRequest` 和 `OnTargetReset` [[17]](https://redfish.dmtf.org/schemas/v1/UpdateService.v1_17_1.json)。维护窗口用 `MaintenanceWindowStartTime` 和 `MaintenanceWindowDurationInSeconds` 表示。更新请求返回 HTTP 202 和一个任务监视地址，客户端轮询任务直到完成，再逐条解析消息判断哪些设备成功、哪些失败、哪些还要额外的步骤 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。

![各类固件生效条件不同，回退路径也不同](assets/16-firmware-bmc-fleet/fig-05.svg)

按组件看：

- **BMC**：新镜像写入后，要 BMC 重启才运行（OpenBMC 文档）；UBI 布局下，OpenBMC 可以配置成同时使用主闪存和备用闪存保存多份镜像，默认只用主闪存 [[20]](https://github.com/openbmc/docs/blob/master/architecture/code-update/code-update.md)。
- **BIOS/UEFI 与微码**：BIOS 更新要主机复位才生效：OpenBMC 文档写明，主机固件镜像要等主机上电或重启才更新 [[20]](https://github.com/openbmc/docs/blob/master/architecture/code-update/code-update.md)；白皮书示例里，一个网卡固件包的 `ResetRequired` 指向的也是计算机系统的复位动作 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。CPU 微码多数随 BIOS 或操作系统在启动早期加载；Linux 内核文档写明，运行时晚加载（late loading）存在风险，5.19 起默认不再启用 [[22]](https://docs.kernel.org/arch/x86/microcode.html)。
- **NVMe SSD**：固件放在槽位 1–7 中的某一个，可以选择下次复位激活或请求立即激活 [[21]](https://manpages.debian.org/bookworm/nvme-cli/nvme-fw-commit.1.en.html)。旧版本若留在另一个槽位，回退就是再提交一次那个槽位。
- **经 BMC 升级的部件固件**：网卡、电源、RAID 卡这类，常见的是 `AwaitToActivate` 加 `ResetRequired`，要一次主机或部件复位 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。

这张表决定了排期：凡是要主机复位的，都要先排空负载，耗时和应用发布不在一个量级。

### 3.2 分批节奏的算术

分批的控制回路（何时推进、按什么信号自动回滚）和应用发布相同，见 [CTL-13](https://zyaochen.github.io/sre-control/13-config-push-poison-pill/) 与 [CTL-14](https://zyaochen.github.io/sre-control/14-progressive-delivery-controllers/)。固件特有的是两个硬约束：同时排空的机器数受容量余量限制，复位只能在维护窗口里做。

示意参数：2 万台，同时排空不超过 5%（1,000 台），每台排空、刷写、重启、核对共 75 分钟，每天 8 小时窗口；四批分别是 20 台、200 台、2,000 台和其余 17,780 台，前三批之后各浸泡 2、3、3 天。

```text
== 3. Staged rollout (illustrative)
  waves [20, 200, 2000, 17780]; drain cap 5% = 1000 hosts/batch; 75 min cycle, 8 h window -> 6 batches/day = 6,000 hosts/day
  exec days [1, 1, 1, 3], soak 2+3+3 -> total 14 days
  drain cap 3% = 600 hosts/batch -> 3,600 hosts/day, exec days [1, 1, 1, 5], total 16 days
  urgent: soak 1+1+1 -> total 9 days
  random canary n=   20: P(touch a 0.5% sub-fleet) = 9.539%
  random canary n=  200: P(touch a 0.5% sub-fleet) = 63.304%
  random canary n= 2000: P(touch a 0.5% sub-fleet) = 99.996%
  stratified canary: 120 active combinations x 2 hosts = 240 hosts
```

![5% 排空上限下，两万台分四批要 14 天](assets/16-firmware-bmc-fleet/fig-06.svg)

每天能做 6 批、6,000 台，全量那一批要 3 天；加上 8 天浸泡，总计 14 天。排空上限降到 3%，全量批要 5 天，总计 16 天；紧急情况下把三段浸泡都压到 1 天，总计 9 天。日历时间的大头是浸泡期，浸泡期要多长取决于缺陷多久才会暴露，这与 [FAC-14](./14-burn-in-acceptance.md) 第 1 章老化时长的道理相同。

金丝雀能看见什么，取决于它覆盖了哪些机器。某个缺陷只出现在占机群 0.5% 的一类机器上（一个少见的机型或固件组合），随机抽 20 台碰到它的概率只有 9.5%，200 台是 63.3%，到 2,000 台才接近必然。按第 2.3 节的组合分层抽样更省：在用的组合若有 120 种（示意），每种抽 2 台，金丝雀只要 240 台。金丝雀判定的统计方法见 [CTL-15](https://zyaochen.github.io/sre-control/15-canary-sequential-testing/)，抽样检出概率的同一公式在 FAC-14 第 3.1 节。

有到点时间的缺陷会压缩这份日程。HPE 2020 年的公告写明，固件早于 HPD7 的部分 SAS SSD 在通电满 40,000 小时时失效，盘和数据都不可恢复 [[23]](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)；公告与验收核对见 [FAC-13](./13-hardware-failure-rates.md) 第 5.2 节和 [FAC-14](./14-burn-in-acceptance.md) 第 3.3 节。按 FAC-14 的剩余天数公式，最老的盘在 38,500 小时时还有 62.5 天，14 天的节奏有余量；若在 39,700 小时才发现，只剩 12.5 天，连 9 天的紧急节奏都要从最老的那批盘开始排，而且要先找全受影响的盘：同一型号可能分布在多个机型、多个机房和备件库里，这一步靠的是第 2.1 节的清单。

### 3.3 回滚：有些固件退不回去

软件发布的最后一道保险是回滚到上一版，固件这条路可能是封住的，而且是有意封住的。NIST SP 800-193《平台固件韧性指南》（2018 年 5 月）把平台固件的安全机制分成保护、检测、恢复三类 [[6]](https://doi.org/10.6028/NIST.SP.800-193)。关于回滚，它写道：在应用前认证更新的实现，可能同时在更新过程中检查版本号，这时回到旧版本要走专门的流程，例如要求用户物理在场，用来防止攻击者装回有已知漏洞的旧固件；指南还要求认证更新机制能够阻止未经授权地更新到有安全弱点的较早版本 [[6]](https://doi.org/10.6028/NIST.SP.800-193)。

Redfish 在数据模型里留了对应的位置。白皮书对 `LowestSupportedVersion` 的解释是：厂商建议客户端不要降级到最低支持版本以下 [[5]](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)。

反过来，允许降级的固件是攻击面。HD Moore 指出，拿到管理权限的攻击者，无论从网络还是从主机上的 root shell，都可以把 Supermicro BMC 的固件降到有漏洞的版本再加以利用 [[13]](https://www.rapid7.com/blog/post/2013/07/02/a-penetration-testers-guide-to-ipmi/)。iLOBleed 的报告写道，即使 iLO 已升到没有已知漏洞的最新版本，仍可以降级；G10 系列只有在启用一项非默认设置后才能阻止，更早的机型无法阻止 [[12]](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)。

对分批升级的含义有三条：

- 每次升级前查目标固件的 `LowestSupportedVersion` 和厂商说明，确认这一步是不是单向的；单向的升级不能靠回退兜底，主要靠金丝雀、浸泡期和小批次控制影响面，回滚预案改成向前修复。
- 有双镜像或多槽位的设备（BMC 备用闪存、NVMe 多槽位），把上一个已知良好版本留在备用位置，回退就变成一次激活。
- 微码这类既可以随 BIOS 也可以随操作系统加载的固件，回退可以在另一层做：2018 年 Red Hat 的做法就是发布一个把微码包回退到已知良好版本的更新（第 5.2 节）[[7]](https://access.redhat.com/errata/RHSA-2018:0093)。

### 3.4 升级通道本身是依赖

固件升级的命令、镜像和状态都走带外通道，这让升级有两个特有的失败方式。一是升级 BMC 本身：新 BMC 镜像有问题，坏掉的恰好是用来修它的那条通道，恢复要靠 BMC 的备用镜像、厂商的恢复流程或现场人员。NIST SP 800-193 描述的自动恢复正是为此：一些系统能检测到固件镜像损坏，并从存放在别处的备份镜像（例如第二颗闪存芯片）恢复 [[6]](https://doi.org/10.6028/NIST.SP.800-193)。二是升级其他部件：BMC 不可达的机器既升不了，也读不到版本，在统计里是一个灰色地带，第 5.3 节的示意场景里这类机器占到 2%。

推论：带外网络和 BMC 先稳定，再拿它升级别的部件；BMC 自己的升级用更小的批次和更长的浸泡；每批开始前确认机器都能经 BMC 拿到远程控制台，现场有人兜底。

## 第 4 章 · 带外管理安全：补丁节奏、网络隔离与资产盘点

BMC 的安全问题不在于漏洞比别的软件多，而在于补丁要停机、链条长，补上之前只能靠网络隔离和资产清单撑着。本章只讲机群运维面的含义，访问审计见 [SEC-13](https://zyaochen.github.io/sre-security/13-bastion-ssh-audit/)。

### 4.1 暴露面：互联网上能找到多少 BMC

Eclypsium 2019 年 9 月披露的 USBAnywhere 是一组 Supermicro BMC 虚拟介质服务的漏洞，涉及 X9、X10、X11 平台；对 TCP 623 端口的互联网扫描发现 47,339 个 BMC 的这项服务可以从公网访问，分布在 90 多个国家；作者另写道，简单的 Shodan 搜索能找到至少 92,000 个 BMC [[24]](https://eclypsium.com/2019/09/03/usbanywhere-bmc-vulnerability-opens-servers-to-remote-attack/)。文章还说，软件和操作系统补丁通常打得勤，服务器固件往往不是 [[24]](https://eclypsium.com/2019/09/03/usbanywhere-bmc-vulnerability-opens-servers-to-remote-attack/)。

2025 年 Eclypsium 披露 CVE-2024-54085 时，用 Shodan 搜到约 1,000 个暴露在公网上的实例 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)。公网暴露只是可见的部分，同样的问题在攻击者进入企业网络之后一样可以利用 [[24]](https://eclypsium.com/2019/09/03/usbanywhere-bmc-vulnerability-opens-servers-to-remote-attack/)。

### 4.2 补丁节奏：从厂商公告到机群补完

CVE-2024-54085 的经过适合用来对照机群自己的补丁节奏。

- 2023 年 7 月 18 日，NVD 登记 AMI MegaRAC 的 CVE-2023-34329：通过伪造 HTTP 头绕过认证 [[25]](https://nvd.nist.gov/vuln/detail/CVE-2023-34329)。
- Eclypsium 后来发现，修补那个问题之后又出现了一个效果相近的认证绕过，位置在 Redfish 主机接口，编号 CVE-2024-54085 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)。
- 2025 年 3 月 11 日，AMI 发布安全公告 AMI-SA-2025003，CVSS 4.0 评分 10.0，修复版本为 SPx_12.7 及以上与 SPx_13.5 [[26]](https://go.ami.com/hubfs/Security%20Advisories/2025/AMI-SA-2025003.pdf)；NVD 同日登记，NIST 的 CVSS 3.1 评分为 9.8 [[27]](https://nvd.nist.gov/vuln/detail/CVE-2024-54085)。
- 2025 年 6 月 25 日，CISA 把它加入 KEV 目录，到期日为 7 月 16 日 [[9]](https://www.cisa.gov/known-exploited-vulnerabilities-catalog?field_cve=CVE-2024-54085)。Eclypsium 称这是 CISA 第一次把 BMC 漏洞列入 KEV [[28]](https://eclypsium.com/blog/bmc-vulnerability-cve-2024-05485-cisa-known-exploited-vulnerabilities/)。

```text
== 4. Public timelines
  CVE-2023-34329 published 2023-07-18 -> CVE-2024-54085 published 2025-03-11: 602 days
  AMI-SA-2025003 2025-03-11 -> KEV added 2025-06-25: 106 days
  Eclypsium disclosure 2025-03-18 -> KEV added: 99 days
  KEV added 2025-06-25 -> due 2025-07-16: 21 days
```

![从厂商公告到列入 KEV 用了 106 天](assets/16-firmware-bmc-fleet/fig-07.svg)

几个数字对机群运维有直接含义。第一，链条长：AMI 把补丁发给服务器厂商，厂商要把修复并入自己的固件再通知客户，Eclypsium 估计下游影响十几家制造商，并写明打这类补丁要停机 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)。第二，修过之后同类问题还会再出现：两个认证绕过相隔 602 天登记，后一个是在前一个修复之后发现的；Eclypsium 写明，尚不能确定它源于修复不完整还是别处的改动 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)。第三，时限短：KEV 加入时适用的 BOD 22-01 规定，2021 年及以后的 CVE 默认两周内修复 [[29]](https://www.cisa.gov/news-events/directives/bod-22-01-reducing-significant-risk-known-exploited-vulnerabilities)，这一条目给了 21 天；同一指令的问答里引用的统计是，公开被利用的 CVE 不到全部的 4%，其中 42% 在披露当天就被利用，75% 在 28 天内 [[29]](https://www.cisa.gov/news-events/directives/bod-22-01-reducing-significant-risk-known-exploited-vulnerabilities)。BOD 22-01 已于 2026 年 6 月 10 日被 BOD 26-04 取代，修复时限改由是否在 KEV、资产是否公网暴露、能否自动化利用和技术影响四个变量决定 [[30]](https://www.cisa.gov/news-events/directives/bod-26-04-prioritizing-security-updates-based-risk)。

对照第 3.2 节：14 天的常规节奏落在 21 天之内，前提是厂商固件已发布、清单完整、第一批不卡在审批上。BMC 升级时主机能否继续承载业务看厂商说明；更新包若同时带了 BIOS，就回到要主机复位的那一档。

固件更新通道自身也会出漏洞。NVD 2025 年 9 月登记的 CVE-2025-7937 是 Supermicro BMC 固件校验逻辑的问题，攻击者可以用特制的镜像更新系统固件 [[31]](https://nvd.nist.gov/vuln/detail/CVE-2025-7937)。签名校验是升级流程的一部分，也要随补丁一起跟踪。

### 4.3 带外网隔离，以及它挡不住的那条路

网络隔离是所有来源都给出的第一条建议：US-CERT 2013 年建议把 IPMI 流量限制在管理 VLAN [[16]](https://www.cisa.gov/news-events/alerts/2013/07/26/risks-using-intelligent-platform-management-interface-ipmi)；Eclypsium 2019 年写道，BMC 不应直接暴露在互联网上 [[24]](https://eclypsium.com/2019/09/03/usbanywhere-bmc-vulnerability-opens-servers-to-remote-attack/)；2025 年建议确保 Redfish、IPMI 等远程管理接口不对外暴露，内部访问用 ACL 或防火墙限制到管理员 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)。

隔离挡的是网络路径，主机侧还有一条。iLOBleed 的报告写道，感染 iLO 既可以通过 iLO 网口，也可以通过主机操作系统的管理员或 root 权限：主机上的 root 用户无需进一步认证就能直接与 iLO 通信，iLO 有漏洞时就能感染它；所以即使完全拔掉 iLO 的网线，仍有被感染的可能 [[12]](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)。CVE-2024-54085 所在的 Redfish 主机接口也是主机到 BMC 的通道，Eclypsium 写明本地或远程攻击者都可以利用 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)。主机一旦被拿下，BMC 就在攻击者够得着的范围里，反过来 BMC 被拿下，主机的操作系统控制全部失效。

![带外网隔离挡住网络路径，挡不住主机侧通道](assets/16-firmware-bmc-fleet/fig-08.svg)

带外网还要可用。FAC-08 的有序关机和第 3 章的升级都依赖它，而它常被当成次要网络来建：[FAC-03](./03-rack-power-budget.md) 第 5.3 节记录的 Wikimedia 2019 年 1 月 eqiad A3 机柜事件里，PDU 一侧失去一相时，最先掉线的是不冗余的带外管理交换机。带外网的设计要点：

- 与生产网物理或逻辑分开，只接受跳板和自动化系统的来源地址；跳板访问的审计与短期凭证见 [SEC-13](https://zyaochen.github.io/sre-security/13-bastion-ssh-audit/)。
- 交换机按机柜双路供电，或至少和它所管理的机器不在同一路电上，否则单路检修时管理网和机器一起掉。
- 管理网自己的监控不经过生产网，带外逃生通道的设计见 [OBS-05](https://zyaochen.github.io/sre-observability/05-meta-monitoring-plane/)。

### 4.4 版本号不可信时：固件完整性与资产盘点

iLOBleed 改变了"查版本号"这件事的前提。Amnpardaz 报告称，其团队自 2020 年起发现一个在野使用的 rootkit，把恶意模块加进 iLO 固件并改动多个原有模块；它静默阻止固件更新，同时假装更新完成，还会在 Web 控制台等位置显示伪造的升级后版本号；植入基于 iLO 4 的 2.30 版，攻击者用它反复擦除服务器磁盘 [[12]](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)。报告给出的识别线索是界面：两张都声称是 2.55 版的 iLO 4 截图，其中一张用的是 2.30 版的旧界面 [[12]](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)。报告的受害方未具名，本篇只作为机制证据使用。

所以 BMC 自报的版本只是线索。更强的核对方式：

- 已知良好哈希白名单：iLOBleed 报告认为，正版固件的集合很小，比对固件哈希与已知良好哈希的白名单比传统特征码更合适 [[12]](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)。
- 度量与证明：Redfish 的 `SoftwareInventory` 曾用 `Measurement` 属性承载 DSP0274 定义的度量块，该属性自 v1.6.0 起已弃用，改由 `ComponentIntegrity` 资源提供 [[4]](https://redfish.dmtf.org/schemas/v1/SoftwareInventory.v1_15_0.json)；Caliptra 是一个开源的硬件信任根，集成进 SoC 后提供身份、度量启动和证明能力 [[32]](https://github.com/chipsalliance/Caliptra)。
- 采购侧：OCP S.A.F.E. 由认证的第三方按公开框架审查设备固件，通过的产品公开列出 [[18]](https://www.opencompute.org/projects/ocp-safe-program)。
- 防降级：G10 一类支持的机型，打开禁止降级的设置，这是 iLOBleed 报告列出的五条建议之一，其余几条是隔离 iLO 网络、定期更新到官方最新版、纵深防御，以及定期用 iLO Scanner 检查固件 [[12]](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)。

资产盘点要按 BMC 的底层软件栈记录。AMI 处在 BIOS 供应链的上游，CVE-2024-54085 影响十几家制造商的产品，HPE、联想等厂商各自发布了公告，Eclypsium 确认受影响的设备里有 HPE、华硕和 ASRock Rack 的产品 [[10]](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)；清单只记"某品牌某型号"的机群，这时要先花时间弄清哪些机器用的是同一套 BMC 软件。安全侧的软件供应链方法见 [SEC-16](https://zyaochen.github.io/sre-security/16-supply-chain-slsa-sigstore/)，主机启动链的 Secure Boot 见 [SYS-09](https://zyaochen.github.io/sre-system/09-boot-kpatch-kdump/)。

## 第 5 章 · 典型故障与公开事故：认不到盘的同类机器、叫停的微码与 BMC 补丁战役

5.1、5.2 对应第 2 章的版本治理与第 3 章的回退，5.3 是第 4 章补丁节奏的示意场景。

### 5.1 【公开事故】GitHub，2016-01-28：一个已知固件问题让同类服务器认不到自己的盘

GitHub 在 2016 年 2 月 3 日发布的事故报告里记录了这次 2 小时 6 分钟的不可用 [[33]](https://github.blog/news-insights/the-library/january-28th-incident-report/)。

经过：协调世界时 1 月 28 日 00:23，主数据中心向服务器和设备供电的系统出现短暂扰动，略超过 25% 的服务器和若干网络设备重启。负载均衡设备和大量前端应用服务器没受影响，但它们依赖的系统不可用，开始返回 HTTP 503。不少聊天运维（ChatOps）系统恰好在重启的服务器上；状态页到 00:32 才置红，早期告警指向网络，团队一度先启用 DDoS 防护 [[33]](https://github.blog/news-insights/the-library/january-28th-incident-report/)。

定位：几个 Redis 集群的成员全部连不上，团队查看全机房设备的运行时间，发现离线的服务器都属于同一个硬件类别，重启后正常回来的是另一个硬件类别；受影响的服务器分布在很多机柜和机排，几个集群的成员虽然分散在不同机柜，仍然全部重启。应用进程起不来，是因为启动路径里有一个对 Redis 的硬依赖。远程访问控制台的截图显示，故障硬件启动失败是因为物理盘不再被识别；一组工程师和现场设施技术人员一起泄放残余电荷（flea power），让服务器从冷态启动后看到磁盘，另一组在备用硬件上重建 Redis 集群 [[33]](https://github.blog/news-insights/the-library/january-28th-incident-report/)。

整改里与本篇直接相关的是一句话：断电重启后服务器看不到自己的盘，是一个已知的固件问题，GitHub 正在全机群升级；同时改工具，让新固件发布时自动开工单，迫使团队对照自己的环境审阅变更日志 [[33]](https://github.blog/news-insights/the-library/january-28th-incident-report/)。

![同一版固件让跨机柜的 Redis 集群一起离线](assets/16-firmware-bmc-fleet/fig-09.svg)

这起事故有三点和本篇对应。第一，故障域按机柜划分，固件版本按硬件类别共享，后者跨过了前者，与 [FAC-14](./14-burn-in-acceptance.md) 第 3.4 节的同批次、同一天上电是同一类共享。第二，这是一个已知问题，修复版本已经存在，缺的是第 2 章那条链路：知道厂商出了什么、对照机群里有什么、在有限时间内升完。第三，恢复同时用到了带外和现场：远程控制台确认现象，现场人员冷启动。跑在同一批硬件上的内部系统拖慢了恢复，也被列为整改项。

### 5.2 【厂商公告】Spectre 变种 2 微码，2018 年 1 月：发布、叫停与回退

本节来源是 Red Hat 与 Microsoft 的官方公告；Intel 当时的新闻稿原链接已失效，这里只写这两份公告里转述和记录的内容。

2018 年 1 月 16 日，Red Hat 发布 RHSA-2018:0093，说明进一步测试发现，随 Spectre 缓解措施一起提供的微码可能导致系统不稳定，因此提供一个微码更新，把微码回退到 2018 年 1 月 3 日之前最后一个已知良好的版本；同时强烈建议客户向硬件厂商获取最新微码，并写明 Spectre 缓解需要 Red Hat 更新的内核和硬件厂商更新的微码两者同时具备，Skylake、Broadwell、Haswell 平台的客户要从硬件厂商处获取并安装更新的微码 [[7]](https://access.redhat.com/errata/RHSA-2018:0093)。

Microsoft 随后发布 KB4078130，写明 Intel 报告这批微码会导致高于预期的重启和其他不可预测的系统行为，这类情形可能造成数据丢失或损坏；1 月 22 日，Intel 建议客户在受影响的处理器上停止部署当前版本的微码，等待对更新方案的进一步测试。Microsoft 为此提供一个带外更新，只关闭针对 CVE-2017-5715（分支目标注入）的缓解；截至 1 月 25 日，没有已知报告表明这一漏洞被用来攻击客户 [[8]](https://support.microsoft.com/help/4078130)。

这起事件提供了三个参照。第一，安全补丁也会有稳定性问题：Red Hat 1 月 16 日先回退了微码包，6 天后 Intel 才建议停止部署当时的微码。第二，回退发生在另一层：Red Hat 回退的是操作系统加载的微码包，Microsoft 关掉的是操作系统里的缓解开关，硬件厂商的 BIOS 是另一条线。微码版本因此有两个来源，清单要同时记录 BIOS 版本和操作系统微码包版本。第三，安全与稳定之间的取舍是显式的：Microsoft 的做法是在没有已知利用的前提下暂时关掉缓解，并建议问题解决后重新启用 [[8]](https://support.microsoft.com/help/4078130)；同样的判断在第 4.2 节的 KEV 条目上就不成立，那里已经确认在野利用。

### 5.3 【示意】一次 BMC 认证绕过的补丁战役：清单缺口与暂存状态

以下为按机制构造的示意场景，数字为算例。

某机群 8,000 台服务器。一个 BMC 认证绕过漏洞被列入 KEV，修复期限 21 天。资产库按服务器品牌检索，列出两个品牌共 6,000 台使用受影响的 BMC 软件栈。团队对管理网做了一次 Redfish 服务根扫描，按 `Manager` 资源里的固件版本字符串归类，又找到第三个品牌下的 1,200 台，它们的 BMC 来自同一家上游；受影响的机器因此是 7,200 台，其中 16.7% 不在原来的清单里。

厂商固件到位后按第 3.2 节分批推进。第一轮结束时：

```text
== 5. BMC patch campaign (illustrative, section 5.3)
  affected 7,200 (found by network scan 16.7%)
  unreachable 144, failed flash 18, staged-not-active 360
  done after first pass 6,678 (92.75%)
  done by task status (Active + Staged): 97.75%
```

144 台（2%）BMC 不可达，原因有管理网口未接、IP 记录过期、BMC 自身挂起；18 台（0.25%）刷写失败，BMC 无法启动，靠备用镜像或现场恢复；360 台（5%）任务显示成功，`FirmwareInventory` 里新版本是 `Staged` 而不是 `Active`，原因是更新包要求 BMC 重启，而这批任务设成了 `OnReset`。按任务状态统计，完成率是 97.75%；按运行中版本统计，是 92.75%。

起作用的是三件事：清单按底层软件栈记录（第 4.4 节）；完成按 `Active` 统计（第 2.2 节）；不可达和刷写失败的机器单列，由现场在期限内处理，或先在管理网上用 ACL 隔开（第 4.3 节）。

## 第 6 章 · Runbook：固件与带外管理的检查项

以下 12 项按「清单、升级、安全、带外网」排列，阈值可用 `python3 calc/16.py` 按本机群参数复算。

- [ ] **固件清单覆盖率**：每天用 Redfish `FirmwareInventory` 读全机群（`rf_firmware_inventory.py` 或等价脚本），BMC 不可达或缺少 `FirmwareInventory` 的机器单列；覆盖率低于 99% 时先修清单，再谈升级。
- [ ] **按运行中版本统计**：漂移报表只计 `Active` 版本，`Staged` 单独一列；某次升级后 `Staged` 超过 1% 的机器，排进下一个维护窗口做复位。
- [ ] **带内带外交叉核对**：抽样比对 `ipmitool mc info`、`nvme fw-log`、`smartctl -i` 与 Redfish 报告的版本；不一致的机器大于 0 时逐台查原因（清单缓存、暂存未激活、固件完整性）。
- [ ] **入口处升级**：新机入场验收和返修换件时把固件升到基线；离基线机器数超过机群 1% 时，按 $`L = \lambda W`$ 拆解到达速率与停留时间，先缩短停留时间。
- [ ] **组合分层的金丝雀**：按「机型 × 各类固件版本」统计在用组合，金丝雀每个组合至少 2 台；占比低于 1% 的组合不依赖随机抽样（抽 20 台碰到 0.5% 子群的概率只有 9.5%）。
- [ ] **升级前确认是否单向**：读目标组件的 `LowestSupportedVersion` 和厂商说明；单向升级的浸泡期不短于 3 天，并写明向前修复的方案；双镜像或多槽位设备保留上一个已知良好版本。
- [ ] **排期按排空上限和窗口算**：天数 = Σ⌈批次数 ÷ 每天批次⌉ + Σ浸泡天数；2 万台、5% 排空、75 分钟、8 小时窗口为 14 天；有到点期限的缺陷，剩余天数小于排期时从最早到点的设备开始。
- [ ] **BMC 自身升级更保守**：BMC 升级批次不超过常规批次的一半，每批开始前确认远程控制台可用、现场有人；刷写失败率超过 0.5% 立即暂停。
- [ ] **跟踪 KEV 与厂商公告**：每天比对 KEV 目录与本机群的 BMC 软件栈清单；命中后 24 小时内给出受影响机器数，修复按 KEV 到期日倒排，常规节奏放不下时启用压缩浸泡期的紧急节奏。
- [ ] **公网与生产网暴露为零**：定期从外部扫描 UDP 623、TCP 623 与 BMC 的 HTTPS 端口，从生产网扫描管理网段；任何可达的 BMC 计为事件处理。IPMI 关闭 cipher 0 与匿名登录，口令按台唯一。
- [ ] **主机侧通道纳入评估**：清点开启 Redfish 主机接口或类似主机到 BMC 通道的机型；没有业务需要的关闭，需要的随 BMC 补丁一起跟踪。
- [ ] **带外网自身的冗余**：管理交换机与所管机器不同路供电，或双路供电；管理网监控不经生产网；单路检修前确认管理网仍可达，不可达的机柜在检修期间按无带外处理。

## 延伸阅读

- 📎 [FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md)：HPE SAS SSD 通电满 32,768 小时失效的厂商公告内容，以及它对 AFR 统计的影响。
- 📎 [FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截](./14-burn-in-acceptance.md)：验收时按厂商版本号核对固件基线、剩余天数公式与抽样检出概率。
- 📎 [FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)：返修件与备件是固件漂移的主要来源之一。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：经 BMC 批量读温度与有序关机，对应第 2.4 节的并发度算术。
- 📎 [FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)：Wikimedia 机柜失相时先掉线的带外交换机。
- 📎 [CTL-13｜变更控制｜配置秒级推送与毒丸防护：分阶段推送、配置校验、最后已知良好版本与全局开关](https://zyaochen.github.io/sre-control/13-config-push-poison-pill/)：分阶段推送与最后已知良好版本。
- 📎 [CTL-14｜变更控制｜渐进发布控制器：Argo Rollouts 与 Flagger 分析阶段、自动回滚判据与回滚本身的风险](https://zyaochen.github.io/sre-control/14-progressive-delivery-controllers/)：分批推进与自动回滚判据。
- 📎 [CTL-15｜变更控制｜金丝雀的统计判定：样本量与功效、SPRT 与 mSPRT 序贯检验、多重比较与偷看问题](https://zyaochen.github.io/sre-control/15-canary-sequential-testing/)：金丝雀样本量与判定方法。
- 📎 [SEC-13｜主机与内核｜生产运维访问与不可篡改审计：SSH CA 短期证书、JIT 临时提权、会话录屏与 WORM 审计防擦除](https://zyaochen.github.io/sre-security/13-bastion-ssh-audit/)：带外访问的审计与短期凭证。
- 📎 [SYS-09｜硬件与虚拟化｜启动链路与内核韧性：UEFI、systemd、kpatch 热补丁、kdump 与 Watchdog](https://zyaochen.github.io/sre-system/09-boot-kpatch-kdump/)：单机启动链与 UEFI。
- 📎 [OBS-05｜信号与采集｜观测系统自身的独立故障域：Dead Man's Switch 心跳、带外控制面解耦、断网逃生通道与公开监控失明复盘](https://zyaochen.github.io/sre-observability/05-meta-monitoring-plane/)：带外逃生通道的设计。

## 参考文献

[1] Intel. IPMI: A Joint Message from the IPMI Promoters (Dell, Hewlett Packard Enterprise, NEC, Intel Corporation) (2020) [https://www.intel.com/content/www/us/en/products/docs/servers/ipmi/ipmi-home.html](https://www.intel.com/content/www/us/en/products/docs/servers/ipmi/ipmi-home.html)

[2] DMTF. DSP0266 Redfish Specification, Version 1.25.0 (2026) [https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf](https://www.dmtf.org/sites/default/files/standards/documents/DSP0266_1.25.0.pdf)

[3] Open Compute Project. HWMgmt-OCP-Profiles: OCP Redfish profiles README (GitHub) [https://github.com/opencomputeproject/HWMgmt-OCP-Profiles](https://github.com/opencomputeproject/HWMgmt-OCP-Profiles)

[4] DMTF. Redfish SoftwareInventory schema v1.15.0 (2026) [https://redfish.dmtf.org/schemas/v1/SoftwareInventory.v1_15_0.json](https://redfish.dmtf.org/schemas/v1/SoftwareInventory.v1_15_0.json)

[5] DMTF. DSP2062 Redfish Firmware Update White Paper, Version 1.0.0 (2021) [https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf](https://www.dmtf.org/sites/default/files/standards/documents/DSP2062_1.0.0.pdf)

[6] Andrew Regenscheid. NIST SP 800-193: Platform Firmware Resiliency Guidelines (2018) [https://doi.org/10.6028/NIST.SP.800-193](https://doi.org/10.6028/NIST.SP.800-193)

[7] Red Hat. RHSA-2018:0093 - Security Advisory: microcode_ctl security update (2018) [https://access.redhat.com/errata/RHSA-2018:0093](https://access.redhat.com/errata/RHSA-2018:0093)

[8] Microsoft. KB4078130: Update to disable mitigation against Spectre, Variant 2 (2018) [https://support.microsoft.com/help/4078130](https://support.microsoft.com/help/4078130)

[9] CISA. Known Exploited Vulnerabilities Catalog: CVE-2024-54085, AMI MegaRAC SPx Authentication Bypass by Spoofing Vulnerability (2025) [https://www.cisa.gov/known-exploited-vulnerabilities-catalog?field_cve=CVE-2024-54085](https://www.cisa.gov/known-exploited-vulnerabilities-catalog?field_cve=CVE-2024-54085)

[10] Eclypsium. Remotely Exploitable AMI MegaRAC Vulnerabilities - BMC&C Part 3 (2025) [https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/](https://eclypsium.com/blog/ami-megarac-vulnerabilities-bmc-part-3/)

[11] Tian Fang. Introducing "OpenBMC": an open software framework for next-generation system management (Engineering at Meta, 2015) [https://engineering.fb.com/2015/03/10/core-infra/introducing-openbmc-an-open-software-framework-for-next-generation-system-management/](https://engineering.fb.com/2015/03/10/core-infra/introducing-openbmc-an-open-software-framework-for-next-generation-system-management/)

[12] Amnpardaz (Padvish). Implant.ARM.iLOBleed.a (2021) [https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/](https://threats.amnpardaz.com/en/2021/12/28/implant-arm-ilobleed-a/)

[13] HD Moore. A Penetration Tester's Guide to IPMI and BMCs (Rapid7 Blog, 2013) [https://www.rapid7.com/blog/post/2013/07/02/a-penetration-testers-guide-to-ipmi/](https://www.rapid7.com/blog/post/2013/07/02/a-penetration-testers-guide-to-ipmi/)

[14] ipmitool. ipmitool(1) manual page (Debian bookworm) [https://manpages.debian.org/bookworm/ipmitool/ipmitool.1.en.html](https://manpages.debian.org/bookworm/ipmitool/ipmitool.1.en.html)

[15] NIST NVD. CVE-2013-4786: IPMI 2.0 RAKP authentication password hash disclosure (2013) [https://nvd.nist.gov/vuln/detail/CVE-2013-4786](https://nvd.nist.gov/vuln/detail/CVE-2013-4786)

[16] US-CERT (CISA). Alert TA13-207A: Risks of Using the Intelligent Platform Management Interface (IPMI) (2013) [https://www.cisa.gov/news-events/alerts/2013/07/26/risks-using-intelligent-platform-management-interface-ipmi](https://www.cisa.gov/news-events/alerts/2013/07/26/risks-using-intelligent-platform-management-interface-ipmi)

[17] DMTF. Redfish UpdateService schema v1.17.1 (2025) [https://redfish.dmtf.org/schemas/v1/UpdateService.v1_17_1.json](https://redfish.dmtf.org/schemas/v1/UpdateService.v1_17_1.json)

[18] Open Compute Project. Security Appraisal Framework and Enablement (OCP S.A.F.E.) program [https://www.opencompute.org/projects/ocp-safe-program](https://www.opencompute.org/projects/ocp-safe-program)

[19] DMTF. Redfish-Tacklebox: Firmware Inventory (rf_firmware_inventory.py) documentation (GitHub) [https://github.com/DMTF/Redfish-Tacklebox/blob/main/docs/rf_firmware_inventory.md](https://github.com/DMTF/Redfish-Tacklebox/blob/main/docs/rf_firmware_inventory.md)

[20] OpenBMC. OpenBMC Code Update, docs/architecture/code-update (GitHub) [https://github.com/openbmc/docs/blob/master/architecture/code-update/code-update.md](https://github.com/openbmc/docs/blob/master/architecture/code-update/code-update.md)

[21] nvme-cli. nvme-fw-commit(1) manual page (Debian bookworm) [https://manpages.debian.org/bookworm/nvme-cli/nvme-fw-commit.1.en.html](https://manpages.debian.org/bookworm/nvme-cli/nvme-fw-commit.1.en.html)

[22] The Linux Kernel documentation. The Linux Microcode Loader [https://docs.kernel.org/arch/x86/microcode.html](https://docs.kernel.org/arch/x86/microcode.html)

[23] Hewlett Packard Enterprise. Customer Bulletin a00097382en_us: HPE SAS Solid State Drives - Critical Firmware Upgrade Required for Certain HPE SAS Solid State Drive Models to Prevent Drive Failure at 40,000 Hours of Operation (2020, rev. 2021) [https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)

[24] Eclypsium. Virtual Media Vulnerability in BMC Opens Servers to Remote Attack (USBAnywhere, 2019) [https://eclypsium.com/2019/09/03/usbanywhere-bmc-vulnerability-opens-servers-to-remote-attack/](https://eclypsium.com/2019/09/03/usbanywhere-bmc-vulnerability-opens-servers-to-remote-attack/)

[25] NIST NVD. CVE-2023-34329: AMI MegaRAC SPx12 authentication bypass by HTTP header spoofing (2023) [https://nvd.nist.gov/vuln/detail/CVE-2023-34329](https://nvd.nist.gov/vuln/detail/CVE-2023-34329)

[26] AMI. Security Advisory AMI-SA-2025003: Security Audit Reported Vulnerabilities (2025) [https://go.ami.com/hubfs/Security%20Advisories/2025/AMI-SA-2025003.pdf](https://go.ami.com/hubfs/Security%20Advisories/2025/AMI-SA-2025003.pdf)

[27] NIST NVD. CVE-2024-54085 (2025) [https://nvd.nist.gov/vuln/detail/CVE-2024-54085](https://nvd.nist.gov/vuln/detail/CVE-2024-54085)

[28] Eclypsium. A Historic First: BMC Vulnerability CVE-2024-54085 Joins CISA's Most Critical List (2025) [https://eclypsium.com/blog/bmc-vulnerability-cve-2024-05485-cisa-known-exploited-vulnerabilities/](https://eclypsium.com/blog/bmc-vulnerability-cve-2024-05485-cisa-known-exploited-vulnerabilities/)

[29] CISA. BOD 22-01: Reducing the Significant Risk of Known Exploited Vulnerabilities (2021, revoked 2026) [https://www.cisa.gov/news-events/directives/bod-22-01-reducing-significant-risk-known-exploited-vulnerabilities](https://www.cisa.gov/news-events/directives/bod-22-01-reducing-significant-risk-known-exploited-vulnerabilities)

[30] CISA. BOD 26-04: Prioritizing Security Updates Based on Risk (2026) [https://www.cisa.gov/news-events/directives/bod-26-04-prioritizing-security-updates-based-risk](https://www.cisa.gov/news-events/directives/bod-26-04-prioritizing-security-updates-based-risk)

[31] NIST NVD. CVE-2025-7937: Supermicro BMC firmware validation logic (2025) [https://nvd.nist.gov/vuln/detail/CVE-2025-7937](https://nvd.nist.gov/vuln/detail/CVE-2025-7937)

[32] CHIPS Alliance. Caliptra: IP and firmware for integrated Root of Trust block (GitHub) [https://github.com/chipsalliance/Caliptra](https://github.com/chipsalliance/Caliptra)

[33] Scott Sanders. January 28th Incident Report (GitHub Blog, 2016) [https://github.blog/news-insights/the-library/january-28th-incident-report/](https://github.blog/news-insights/the-library/january-28th-incident-report/)

---

上一篇：[FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md) · [目录](./README.md) · 下一篇：[FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)
