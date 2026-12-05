# CM5/A7 Linux 6.18 基础外设硬件映射

2026-12-05 · BSP-0005 / M1 · 执行：hardware_engineer · 接收：主 Agent、嵌入式、测试。
软件核对基线为 Linux 6.18.66 `2c7bb1d0212c23234a9f85123eb7a36eecc76776`；
ArmBianOS 的 M0 输入提交为 `921e83205`，收尾提交为 `df2ab82e1`。
本报告只解析资料和交接映射，未修改设备树、内核、Git 或原始参考文件。

## 资料身份与结论边界

| 资料 | 身份、版本和用途 |
| --- | --- |
| [cm5-schematic.pdf](../reference/cm5/cm5-schematic.pdf) | 24 页 DshanPI-A1-CM5 原理图，SoC U1 为 RK3576；p8/p10/p15/p20 图框 V1.0、日期 2026-05-08。PDF 元数据标题为 `dshanpi-a1 cm5 v11`，p24 部分版本栏为占位符，不能据此确认实物 PCB 版本。SHA-256 `5207e2d92887658c6b813e96cd271209887850d5a5f807613ba0efd157f64236` |
| [cm5-datasheet.pdf](../reference/cm5/cm5-datasheet.pdf) | 实为 **Raspberry Pi Compute Module 5** 的 38 页资料，不能作为 DShanPi/RK3576 GPIO、PMIC、电源或接口电气规格。仅保留为兼容目标参考，未用于本报告的 RK3576 连接结论。SHA-256 `80070fefd8db6e8abc6e146c8b7b5fb318ba129cc1e28826936d547fde79c863` |
| [A7 6.18 参考 DTS](../reference/newbeepi-a7/linux-6.18-reference.dts) | model 为 NewBeePi A7；作者配套内核/补丁、底板原理图和实板记录未提供。SHA-256 `0fcc860f03d3017ab31596839d0a7e47ebc120e5226855ef25d5e2f65dad3978` |
| [A7 6.1 参考 DTS](../reference/newbeepi-a7/linux-6.1-reference.dts.gz) | gzip 保留原始字节，解压 SHA-256 `5628165658767afa68fba7cc1af88196797e8159daba50300191f582264b4cee`；与 6.18 参考交叉核对 GPIO 和基本拓扑 |
| 现有 CM5 vendor common/A7 DTSI | `patch/kernel/rk3576-dshanpi-a1-cm5-vendor-6.1/dt/`；作为既有软件定义，不能替代原理图或实测 |

页码采用 PDF 页序。状态“已确认（图纸）”表示连接在 CM5 原理图中可追踪，
不代表当前实物装配或运行已测；“推断（参考 DTS）”表示只有 A7 软件参考；
“待确认”表示缺少底板电路、BOM、器件规格或实测。当前没有 A7 原理图、点位图、BOM 和实物。

CN1/CN2/CN3 均为 DF40C-100DP-04V：CN1 使用全局 1–100；CN2 的图形本地脚 n
对应兼容接口全局 100+n；CN3 为额外扩展连接器。不得将 CN3 的 GMAC0 直接视为
标准 CN1/CN2 上的第二路以太网。连接器 101–104 机械接地脚不属于功能脚编号。

## 首要适配结论

1. 调试串口是 UART0 M0，TX/RX 为 CN1.55/51，3.3 V。6.18 的 `serial0 = &uart0` 可直接配套，
   `stdout-path = "serial0:1500000n8"` 与参考一致；M2 的 console/getty 应核对 `ttyS0`，不能套用家族默认 `ttyS2`。
2. CM5 上 RK806S-5 是 **I2C1 M0** 连接。p20 U6C 的 CS/模式脚经 R66=0 Ω 接 VCCA，
   图注明确选择 I2C 模式；不能因为通用 RK806 模板有 SPI 示例而改用 SPI。
3. eMMC VCC 接 **VCC_3V3_S3 / BUCK4**，VCCQ 和 SoC VCCIO0 接 **VCC_1V8_S3 / BUCK8**。
   原理图未将 eMMC 接到额外开关后的 S0 电源；供电引用必须与此一致。
4. 板载千兆 PHY 是 **U10 YT8521S**，不是 RTL8211F。它连接 GMAC1 M0，地址 strap 默认 0，
   RESET 为 GPIO0_C5、IRQ 为 GPIO0_C7。GMAC0 的板外 PHY 型号与地址仍未获直接电路证明。
5. CN1.21 仅标为 `GPIO4_C7_d`。它从 SoC AJ1 直连，支持 PWM2_CH3_M1；
   A7 的风扇用途和 60,000 ns/正常极性来自参考 DTS。没有资料证明风扇线数、供电、反相级、
   是否有转速反馈或停转极性，不能推导 `fan-supply` 或宣称风扇能力已经验收。

## 电源、PMIC、串口与存储连接矩阵

| 功能 | SoC 引脚/焊球 | 网络及中间器件 | 外设/连接器 | 电压与时序约束 | 资料位置与状态 | 软件映射 |
| --- | --- | --- | --- | --- | --- | --- |
| 系统 5 V 输入 | 各电源输入 | VCC5V0_SYS_S5 | CN1.77/79/81/83/85/87 → PMIC/板载变换器 | 5 V；板端源/负载分配及上电斜率待实测 | p20/p21/p24，已确认（图纸）；A7 输入保护/供电能力待确认 | 固定系统输入 `vcc_sys`；不能凭参考叠造可独立切换的电源 |
| PMIC SCL/SDA | GPIO0_B2/1T22、GPIO0_B3/1T23 | I2C1_SCL/SDA_M0_RK806，R6/R7=2.2 kΩ 上拉 PMUIO0_VCC1V8 | U6C.17 SCL / .15 SDA；另引出 CN3.45/.43 | 1.8 V；外部设备不能据其他 CN1 GPIO 的 3.3 V 推定此总线电平 | p8/p20/p24，已确认（图纸） | `&i2c1`、`i2c1m0_xfer`、`rockchip,rk806`；0x23 是参考/既有 BSP 定义，板上响应待实测 |
| PMIC 模式 | 非 SoC 控制 | R66=0 Ω 将 I2C_MODE_SEL 接 VCC5V0_SYS_S5/VCCA | U6C.18 `(IIC/SPI)CS` | 图注：I2C 模式 CS 接 VCCA，SPI 缺省悬空或接地；图示装配为 I2C | p20，已确认（图纸） | 使用 I2C MFD；不启用 SPI 实例 |
| PMIC IRQ | GPIO0_A6/1T21 | PMIC_INT_L | U6C.19 INT | PMUIO0=1.8 V，低有效；上拉/波形在实板确认 | p8/p20，已确认（图纸） | `interrupt-parent = <&gpio0>`，`interrupts = <RK_PA6 IRQ_TYPE_LEVEL_LOW>` |
| PMIC 控制及系统复位 | GPIO0_A3/Y28、A4/1T24；NPOR/W28 | PMIC_PWR_CTRL1/2、RESET_L；RESET_L 与 NPOR 相连 | U6C.62 PWRCTRL1 / .61 PWRCTRL2 / .40 RESETB | 控制脚为 PMUIO0 1.8 V；各睡眠/关断功能须按驱动及实际固件配置，不凭网名改 DVS | p8/p20/p21，已确认（图纸） | 保留必要 PMIC 状态；不能删除共用 regulator 来裁剪 NPU |
| 调试 TX/RX | GPIO0_D4/1U24、D5/AA28 | UART0_TX_M0_DEBUG / UART0_RX_M0_DEBUG，无图示转换级 | CN1.55 TX / .51 RX | PMUIO1 接 VCC_3V3_S3，3.3 V；与 1.8 V PMIC 域分开 | p8/p24，已确认（图纸） | `uart0` @0x2ad40000、`uart0m0_xfer`；serial0；参考 1,500,000 baud |
| SD CLK/CMD | GPIO2_A5/1B21、A4/1A21 | CLK 经 R20=22 Ω；CMD 直引 | CN1.57 CLK / .62 CMD | VCCIO1=VCCIO_SD_S0；PLDO5 调节；高速能力待测 | p10/p24，已确认（图纸） | `sdmmc` @0x2a310000、`sdmmc0_clk/cmd` |
| SD D0–D3 | GPIO2_A0/B24、A1/B25、A2/A23、A3/B23 | SDMMC0_D0…D3 | CN1.63/.67/.69/.61 | 4 位总线；与 CAN/JTAG 复用互斥 | p10/p24，已确认（图纸） | `sdmmc0_bus4`，`bus-width = <4>` |
| SD 检测 | GPIO0_A7/1U21 | CN1.76 SDMMC0_DET_H → Q11 gate；R143=100 kΩ 下拉；Q11 漏极为 SDMMC0_DET_L，R5=100 kΩ 上拉 1.8 V，C42=1 nF | CN1.76；SoC 输入 DET_L | 核心板有反相：外部高时内部低；底板检测开关/上拉未知 | p8/p24，已确认核心电路；A7 卡座待确认 | 原生 `sdmmc0_det` 低有效输入；不能在没有底板证据时再加一层 `cd-inverted` |
| SD 供电使能 | GPIO0_B6/1Y24 | SDMMC0_PWREN_H 直引 | CN1.75 | 3.3 V 域；实际底板电源开关型号和使能极性待确认 | p8/p24，已确认核心电路；A7 高有效用途为参考推断 | 上游 `sdmmc0_pwren` 可将该脚复用给控制器；不要同时建立 GPIO regulator 重复占用 |
| SD I/O 电源 | U1D VCCIO1/2A8 | VCCIO_SD_S0 来自 U6B.PLDO5 | SoC SD I/O；卡座 VDD 在底板 | 参考电压范围 1.8–3.3 V；首版 50 MHz/no-1-8-v 是软件保守策略，不能证明 SDR104 | p10/p20，已确认核心电路；参考 DTS pldo-reg5 | `vqmmc-supply = <&vccio_sd_s0>`；卡 VDD 与 I/O 电源分别描述 |
| eMMC 8 位及控制 | GPIO1_A0…A7、B0…B3，VCCIO0 | EMMC D0–D7/CMD；CLK 经 R18=0 Ω；RESET 经 R19=0 Ω；DS 经 R46=0 Ω | U3A，板载 eMMC BGA153 | 非可插拔，I/O 1.8 V；HS400/增强 strobe 的实际时序和颗粒配置待测 | p10/p18，已确认（图纸） | `sdhci` @0x2a330000，`emmc_bus8/clk/cmd/strb/rstnout`；保留独立电源引用 |
| eMMC VCC/VCCQ | U1C VCCIO0/1J20 | VCC_3V3_S3；VCCIO0_1V8 直接接 VCC_1V8_S3 | U3A.VCC E6/F5/J10/K9；VCCQ C6/M4/N4/P3/P5 | 3.3 V / 1.8 V；不是 S0 开关之后的电源；图有复位/上拉 NC 选件 | p10/p18/p20，已确认（图纸） | `vmmc-supply = <&vcc_3v3_s3>`、`vqmmc-supply = <&vcc_1v8_s3>` |

上游 `rk3576.dtsi` 已将 SD 的 clk/cmd/det/bus4/pwren 五组列入默认 pinctrl。
保持 PWREN 的硬件复用与固定电源描述一致，实际卡座 VDD 是否由该脚控制需在 H1 核验。
eMMC 芯片图只标封装 `EMMC_B153_2L`，未给完整料号，不能凭封装宣称容量或最高速率。

### RK806 电源输出及共用关系

下表按 p20 U6A/U6B 的实际网络和 p3/p4 电源树核对；电压为图纸默认/注记，
不能据此替代电气手册的允许范围或 DVFS OPP 验收。采用 6.18 的 regulator 名称及绑定，
不要把其他 RK806 示例板的 BUCK 编号直接复制过来。

| PMIC 输出 | CM5 网络 | 图纸默认/用途 | 软件与保留要求 |
| --- | --- | --- | --- |
| BUCK1 / dcdc-reg1 | VDD_CPU_BIG_S0 | 默认 0.85 V，大核 DVFS | 大核 `cpu-supply` |
| BUCK2 / dcdc-reg2 | VDD_NPU_S0 | 默认 0.75 V | NPU 不验收；PMIC 输出和其他共用关系不能无依据删去 |
| BUCK3 / dcdc-reg3 | VDD_CPU_LIT_S0 | 默认 0.85 V，小核 DVFS | 小核 `cpu-supply` |
| BUCK4 / dcdc-reg4 | VCC_3V3_S3 | 3.3 V；eMMC VCC、PMUIO1 等 | eMMC 直接使用；经 U9/SY6280AAAC 得 VCC_3V3_S0/VCC3P3 |
| BUCK5 / dcdc-reg5 | VDD_GPU_S0 | 默认/范围按颗粒及 OPP 核对 | 保留 PMIC 网络，GPU 功能是否启用另管 |
| BUCK6 / dcdc-reg6 | VDDQ_DDR_S0 | R59/R60：LPDDR4/4X 0.61 V、LPDDR5 0.51 V | DDR 由实际装配及引导固件匹配；不猜改电压 |
| BUCK7 / dcdc-reg7 | VDD_LOGIC_S0 | 默认 0.75 V | SoC 共用逻辑供电 |
| BUCK8 / dcdc-reg8 | VCC_1V8_S3 | 1.8 V；PMUIO0、eMMC VCCQ/VCCIO0 | eMMC 和 PMIC I/O 域引用该实际电源 |
| BUCK9 / dcdc-reg9 | VDD2_DDR_S3 | R61/R63：LPDDR4/4X 1.1 V、LPDDR5 1.05 V | 保留 DDR 电源 |
| BUCK10 / dcdc-reg10 | VDD_DDR_S0 | 默认 0.85 V，图注明低频可 0.75 V | 保留 DDR 电源 |
| PLDO1/2/3 | VCCA_1V8_S0 / VCCA1V8_PLDO2_S0 / VDDA_1V2_S0 | 1.8/1.8/1.2 V | VCC11 输入来自板载 2.0 V 转换器，不是直接 5 V |
| PLDO4/5 | VCCA_3V3_S0 / VCCIO_SD_S0 | PLDO4 图示上电 3.0 V、工作 3.3 V；PLDO5 默认 3.3 V | VCC12 输入系统 5 V；PLDO5 为 SD I/O 可调电源 |
| PLDO6 | VCCA1V8_PLDO6_S3 | 1.8 V；p20 U6C VCCIO 来自该 PLDO6 域 | VCCA 输入系统 5 V；别与 eMMC VCCQ 的 BUCK8 混同 |
| NLDO1–5 | VDD_0V75_S3 / VDDA_DDR_PLL_S0 / VDDA0V75_HDMI_S0 / VDDA_0V85_S0 / VDDA_0V75_S0 | 0.75/0.85/0.75/0.85/0.75 V 注记 | VCC13/14 来自板载 1.1 V 转换器；保留共享供电关系 |

p21 U7/U8 为板载辅助变换器，PMIC_EXT_EN_OUT 控制其上电；U9 是 VCC_3V3_S0/VCC3P3
负载开关。参考中将这些网络描述为 always-on 固定 regulator 是软件建模，不能将每个
S0 名称理解成可由独立 GPIO 随意断电。休眠与关机行为仍需实际固件、PMIC 功能和波形核验。

## 网络连接与时钟/延迟约束

| 功能 | SoC 引脚/连接链 | 中间器件/外设 | 电气及资料状态 | 软件映射 |
| --- | --- | --- | --- | --- |
| GMAC1 数据与管理 | U1H GPIO2_C0…C7、D0…D5 的 ETH1 M0；p16 → p22 RGMII0_* 网名 | U10 YT8521S；MDC=U10.14、MDIO=.15，R82/R84=4.7 kΩ 上拉 DVDD_RGMII | VCCIO4=VCC_3V3_S0，3.3 V；已确认（图纸）。p22 网名 RGMII0 不代表 SoC GMAC0 | `&gmac1`、`eth1m0_miim/tx_bus2/rx_bus2/rgmii_clk/rgmii_bus`；参考 `phy-mode = "rgmii-rxid"` |
| GMAC1 RESET | GPIO0_C5/1AA22 → R92 22 Ω → ETH0_RESET | U10.13 RESET_N；R90 4.7 kΩ 上拉、C253 10 µF 对地 | 低有效；PMUIO1=3.3 V；已确认（图纸）。参考 20 ms assert/100 ms post-delay 需连同 RC 实测 | PHY `reset-gpios` C5 低有效，或等价上游支持的 reset 位置；不能复制不相干 PHY 器件名 |
| GMAC1 IRQ | GPIO0_C7/1Y23 ← R94 22 Ω ← ETH0_INTn | U10.34 INT_N/PME_N，R91 4.7 kΩ 上拉 VDD_ENET | 低有效；已确认（图纸） | PHY interrupt C7/LEVEL_LOW；不得再用 C7 控制 USB VBUS |
| GMAC1 地址/延迟 | p22 R103/R105/R107 的 PHYAD0/1/2 均 4.7 kΩ 下拉；R100 上拉 RXD0、R101 NC | U10 strap 表标默认 PHYADDR=00000；RX_CLK 加 2 ns | 已确认图示 strap；实际电阻装配、上电采样和 PHY ID 待测 | MDIO1 地址 0 有直接图纸支持；RX 延迟不得在 MAC/PHY 叠加两次；TX `0x1a` 仅参考起点 |
| GMAC1 PHY 供电 | VCC3P3 → FB1 → VDD_ENET → FB2/FB4 | U10 3.3 V 与 RGMII 电源；L17/FB3 为内部低压相关支路 | p21/p22：VCC3P3 与 VCC_3V3_S0 同网；已确认（图纸） | PHY supply 引用实际 3.3 V_S0，保留板载开关父电源 |
| GMAC1 时钟 | GPIO2_D7/1E15 GMAC1_MCLKINOUT_M0 ← R87 22 Ω ← ETH0_CLK125_NDO | U10.44 CLKOUT；U10 XI/XO 接 Y3 25 MHz 晶体 | p16/p22 已确认网络。该管脚接 PHY 输出，不能无依据将 MAC MCLK 输出也驱动到线上 | 参考/vendor `clock_in_out = "output"` 与 MCLK 引脚真实网向需分别核对；首版不请求 `eth1m0_mclk` 可避免直接驱动此网，实际时钟路径待测 |
| GMAC1 MDI 到底板 | U10 → L13–L16 共模器件 → PHY1_MDI0…3± | CN1：0+/.12，0-/.10；1+/.4，1-/.6；2+/.11，2-/.9；3+/.3，3-/.5 | p22/p24 已确认核心板；A7 RJ45/磁性器件/LED 连接待确认 | GMAC1 为板载 PHY 的口，不能只按最终 eth 编号认 RJ45 |
| GMAC0 板外 RGMII | U1I GPIO3_A5/A6/A7、B0…B6、C2/C3、D1/D2/D3 → CN3 | PHY 未在 CM5 核心板上画出 | p16/p24 已确认到扩展座；A7 是否接 CN3、PHY 型号/供电/strap 待确认 | `&gmac0`、ETH0 M0；参考 PHY addr0、reset C2、IRQ C6 仍为推断（参考 DTS） |
| GMAC0 RESET/IRQ 候选 | GPIO0_C2/1W24 → CN3.35；GPIO0_C6/1Y21 → CN3.37 | 核心板仅直引；底板目标器件未知 | p8/p24 已确认引出；低有效 reset/IRQ 和地址0由 A7 两份参考共同给出，未直接证实 | GPIO0_C6 不能同时给旧 LCD regulator；GMAC0 TX `0x1b` 及 RX 延迟为参考待测 |

CN3 的 GMAC0 RGMII 逐针对应：TXD0/1/2/3=3/5/7/9，TXCTL=11，TXCLK=13；
RXD0/1/2/3=17/19/21/25，RXCTL=27，RXCLK=29；MDC=31，MDIO=33，MCLKINOUT=34。
这些针与 CN1 的 MDI 不同，A7 是否通过这个额外座连接第二个 PHY 是首轮上板必须验证的事项。

可以按参考启用两条 GMAC 软件路径作为 PREHW 候选，但目前只能确认 GMAC1 具有板载 PHY
硬件依据；不能宣布 A7 两个 RJ45 均可用。参考与 CM5 的 GMAC1 地址/RESET/IRQ 恰好一致，
不代表参考的板外 GMAC0 PHY 也已确认。

## USB、PWM/风扇与热保护矩阵

| 功能 | SoC 引脚及网络链 | 中间器件/连接器 | 电气、资料位置与状态 | 软件映射/限制 |
| --- | --- | --- | --- | --- |
| USB0 VBUS 使能 | GPIO1_C1/1B22 → TYPEC5V_PWREN_H → CN2.11（全局111） | 核心板仅输出控制；A7 负载开关/限流电路未提供 | p15/p24 已确认核心引出；VCCIO3 经 R33=0 Ω 默认3.3 V，R34=NC 为1.8 V选项；高有效用途为参考推断 | 唯一 VBUS regulator 使用 GPIO1_C1；不与旧 `vbus_usb_fixed` 重复申请同一 GPIO；不得用 GPIO0_C7 |
| USB0 D+/D-、ID | U1L USB2_OTG0_DP/DM、ID → CN2 | CN2.5 DP / .3 DM / .1 ID；ID 标1.8 V；VBUSDET另出 CN3.39，图标3 V | p11/p24 核心连接已确认；A7 Type-C CC/角色/供电方向/正反插链路待确认 | 参考固定 Host；不把控制器 Host 配置当成 Type-C CC 或正反插验收；去掉不匹配的旧 HUSB311 graph |
| USB0 SuperSpeed/DP 复用 | USBDP PHY 的多组差分 → CN3 | 扩展座相关差分脚，板端 lane switch/连接器未知 | p5/p11/p24，核心引出已确认；A7 连接待确认 | M1 先落实必要 USB；不凭 USB2 枚举推定 USB3/DP 能力 |
| USB1 与 PCIe1 | COMBPHY1 共用一组 PHY 通道 → CN2.57/59 RX、69/71 TX | 另有 USB2_HOST1_DP/DM 到 CN2.63/65 | p5/p14/p24 核心资源共用关系已确认；A7 Type-A/Hub 链路未知 | 两条参考选择 PCIe1、关闭 USB1；不得同时启用同一 COMBPHY1 的 USB3 与 PCIe1；USB2/Hub实际路由另测 |
| 风扇控制候选 | GPIO4_C7/AJ1 → GPIO4_C7_d → CN1.21，核心图无串联反相/电平转换级 | 未提供 A7 风扇接口、驱动晶体管、电源开关、风扇料号或RPM线路 | p15/p24 已确认信号直引、VCCIO6=3.3 V；用途为推断（参考 DTS） | `pwm2m1_ch3` 对应 mux14；参考 `pwm2_8ch_3` 通道0/60,000ns/normal。移植 PWM v4 控制器时核对实际 channel 与 binding |
| 风扇供电/RPM/停转 | 未知 | 核心板原理图没有 FAN_PWR/FAN_TACH 或 A7 风扇电源 | 待确认；CN1.21 的用途不能反推二线/三线/四线风扇、风扇供电电压、开漏或反相 | 不凭空增加 `fan-supply`、tach 中断或停转保证；占空比/起转/失效状态须实测 |
| SoC 温度与保护 | RK3576 内部 TSADC；p8 GPIO0_A1/1R24 可复用 TSADC_CTRL，R3=0 Ω 接 NPOR/RESET_L | p20 RESETB/复位键与SoC复位关系；软件 `tsadc` @0x2ae70000 | 核心图存在硬件复位路径；GPIO shutdown 功能、动作是否覆盖实际PMIC需测 | 6.18 SoC 默认 hw-tshut 120°C、mode0 CRU、polarity0 LOW；保留原 critical trips/CPU cooling，不为通过 DTC 删除热保护 |

6.18.66 的 RK3576 pinctrl 已有 `pwm2m1_ch3`，但 SoC DTSI 未提供参考所用的
`pwm2_8ch_3` 控制器，现有 `pwm-rockchip.c` 也不能仅靠新增旧标签证明 RK3576 PWM v4
可工作。这是 M1 的控制器/驱动适配项。参考的风扇 active trips 为40/60°C、2°C迟滞，
属于待验证的控制策略；不能把参考温度和正常极性当成整机热设计或电气验收结果。

## 必须保留的冲突检查和 H1 项

| 项目 | 软件检查/待实测要求 |
| --- | --- |
| 串口链 | DT serial0/uart0、earlycon、M2 SERIALCON、systemd getty 同一 UART；3.3 V 接入，确认 TX/RX、1.5 Mbaud 和启动日志 |
| 供电身份 | eMMC 使用 BUCK4/8 的 S3 网络；PMIC I2C1 1.8 V 与IRQ A6低有效；保留DDR/逻辑/共用电源 |
| SD | 记录卡座 DET 与 PWREN 真实电路；检查插拔状态和Q11反相，首轮50 MHz读写通过后再评估1.8 V/SDR104 |
| 双网口 | 实际 PHY ID/addr、两个 RJ45 与 GMAC对应、GMAC0外置PHY/额外CN3连接；波形/吞吐核对RGMII延迟及PHY CLKOUT |
| GPIO复用 | GPIO0_C7=GMAC1 IRQ，不能再作USB开关；GPIO0_C6参考作GMAC0 IRQ，不能仍被LCD占用；GPIO0_C0若后续用PCIe1 PERST，不能同时启用I2C2_M0；GPIO2_B0为SDIO D2，不能旧HDMI GPIO重复申请 |
| USB/PCIe | 核对 A7 Type-A/Hub/Type-C 的控制器、供电方向、CC、正反插、速率及COMBPHY1分配；不能以DWC3 Host状态代替接口验收 |
| 风扇 | 获取A7风扇电路/料号或在实板测CN1.21和接口；核对供电、电平、反相、占空比起转、0/100%状态、掉电/停转与升温策略；RPM如未连则不宣称可测转速 |
| 热保护 | 确认传感器有效、CPU限频、风扇响应、critical关机/硬件复位与温度恢复；无设备时均 NOT_RUN |

## 本轮方法与交接

使用 `pdfinfo`、`pdftotext -layout`、`pdftoppm` 读取资料；已回看核心板 p8、p10、p15、p18、p20、
p21、p22、p24 的渲染，交叉核对文本/网络。p1 修订记录为 V1.0 Draft / 2025-12-17，
图框日期为 2026-05-08；两者均保留为资料信息，不推断实物 PCB 日期。
临时文本/图片位于 `output/bsp-0005/hardware/`，不作为原始资料改写。
已核对目标 `rk3576.dtsi`/pinctrl、RK806 binding 和 MFD I2C 支持；政策检查与 source gate 通过。
本轮不执行 DTB/驱动构建、上电或网络实测，相关结果交由嵌入式和测试角色分别记录。

关键映射已通过消息交接给嵌入式与测试，主 Agent 汇总本报告并维护 BSP-0005 与总状态。
软件实现应以本报告中的已确认核心板连接为先，底板推断保持显式说明；资料补齐后按日期追加更正。
