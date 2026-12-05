# CM5/A7 的 Linux 6.18 板级移植

本页保留 `fd68764f9` 初版M1的实现和验证记录。用户随后确定按器件所在地选配置，
当前eMMC/SD和PMIC参数调整见[配置采纳依据](cm5-a7-config-sources.md)及
[补充记录](change-records/CR-2026-12-05-config-source-selection.md)；下文HS200、50MHz及摘要为初版历史事实。

2026-12-05 · BSP-0005 / M1 · 负责人：embedded_engineer。
内核固定为 6.18.66 `2c7bb1d0212c23234a9f85123eb7a36eecc76776`，
M0 输入提交 `921e83205`、收尾提交 `df2ab82e1`；ArmBianOS 实现分支为
`bsp/cm5-a7-mainline618`。本轮交付正式板级输入、必要驱动补丁和软件验证，
不生成内核/headers DEB 或完整镜像，不宣称实板启动、外设或温控已通过。

## 输入与实现边界

硬件依据见 [连接矩阵](hardware/cm5-a7-mainline618-mapping.md)。RK3576 电气连接采用
CM5 24 页原理图；名为 cm5-datasheet.pdf 的文件实际属于 Raspberry Pi CM5，未作为本次
RK3576 器件依据。A7 底板闭源，外部 GMAC0、风扇、USB 供电和卡座细节仍属于参考 DTS
推断，后续以实物和电路补齐。原始资料及原 A1/CM5 vendor 层均未改动。

正式输入位于 `patch/kernel/rk3576-dshanpi-a1-cm5-mainline-6.18/`。
`0000.patching_config.yaml` 声明 DT 导入和增量 Makefile 生成；M2 尚未把该层接入板型 Hook。
因此本轮的独立编译通过不代表 `BRANCH=mainline618` 已可构建镜像。
本层 .gitattributes 仅对 patch 容器关闭 blank-at-eol 和 space-before-tab 两项检查，
因为 unified diff 的上下文前缀会产生这些合法字节；应用后的 C/DTS 仍执行正常空白检查。

| 输入 | 内容及预期行为 |
| --- | --- |
| dt/rk3576-100ask-a1-cm5.dtsi | CM5 输入电源和21路 RK806 输出、I2C1 PMIC、CPU supply、eMMC/S3 供电、UART0、SARADC/TSADC、板载 GMAC1/YT8521S |
| dt/rk3576-100ask-a1-cm5-newbeepi-a7.dtsi | A7 的外部 GMAC0、SD 卡供电/检测、固定 USB0 Host、PWM 风扇及 CPU active cooling maps |
| dt/rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dts | SoC/core/carrier 组合，保留 vendor CM5/A7 的 model/compatible 身份，独立 DTB 文件名 |
| 0001-pwm-add-rk3576-v4-continuous-output.patch | 独立 PWM v4 驱动、Kconfig/Makefile、专属 binding 和 PWM2 通道3 SoC 节点；已有 v1–v3 驱动不变 |
| 0002-dt-bindings-add-cm5-a7-board.patch | CM5/A7 compatible 三元组及 dshanpi vendor prefix；只用于新路线 |

## 设备与驱动对应

| 功能 | 定义、依据及处理 |
| --- | --- |
| 串口 | `uart0m0_xfer`；CN1.55 TX/51 RX；`serial0:1500000n8`。没有 vendor FIQ debugger 或硬编码 root/console bootargs。M2 的 SERIALCON/earlycon/getty 必须使用 UART0/ttyS0 并核对 DTB 加载路径 |
| PMIC | RK806S-5 经 I2C1 M0，IRQ GPIO0_A6 低有效；地址0x23来自原有 BSP/参考，响应待测。采用6.18标准子节点名称和 DVS pin binding，保留 DDR/逻辑/共用输出，不为裁剪 NPU 删除电源 |
| CPU/温控 | 八个 CPU 连接对应 big/little regulator；保留 SoC OPP、85°C 被动限频、115°C critical 和120°C硬件 shutdown 原定义；TSADC启用。首版 GPU/NPU/多媒体未启用 |
| eMMC | 8位、不可插拔，`vmmc = vcc_3v3_s3`、`vqmmc = vcc_1v8_s3`，对应原理图 p10/p18 的 BUCK4/8；首版声明 HS200，未声明 HS400/增强strobe，速率与启动待实测 |
| SD | 4位、50MHz上限、SD high-speed、no-1-8-v，暂不声明SDR104；PLDO5作为vqmmc。GPIO0_B6作为高有效 regulator 唯一占用，SD pinctrl不再请求native PWREN，避免两类所有者冲突；卡座VDD开关的电路仍待核对 |
| SD检测 | CN1.76 DET_H在核心板经Q11反相成GPIO0_A7/DET_L，保留原生`sdmmc0_det`输入。不同时添加`cd-gpios`或`cd-inverted`；6.18 `dw_mci_get_cd()`直接将CDETECT位为0解释为插卡。卡座本身的开关和实际插拔仍待H1 |
| GMAC1 | 板载YT8521S，MDIO1地址0、reset GPIO0_C5低有效20ms/100ms、IRQ C7低有效；供电为实际VCC_3V3_S0。需要Motorcomm PHY驱动，不能按RTL8211F交接。目标YT8521驱动描述未提供config_intr/handle_interrupt，IRQ属性仅表达接线，驱动的轮询/事件行为需实测 |
| GMAC0 | 板外RGMII经CN3；参考地址0、reset C2、IRQ C6、TX delay0x1b，PHY型号/供电尚未确认。不继承原LCD对C6的占用 |
| 网络时钟/延迟 | 两口采用参考rgmii-rxid、MAC TX delay0x1b/0x1a，不叠加MAC RX delay。`clock_in_out=output`选择CRU内部时钟路径，未请求`eth1m0_mclk`，不直接驱动连到PHY CLKOUT的GPIO2_D7；CLKOUT真实频率/strap/延迟仍待测 |
| USB | `u2phy0_otg`的`phy-supply`连接唯一GPIO1_C1高有效5V Host regulator；固定目标绑定`phy/rockchip,inno-usb2phy.yaml`将该属性定义为VBUS供电，`drivers/phy/phy-core.c`以`regulator_get_optional(...,"phy")`读取。未使用TCPC的vbus-supply或原HUSB311 graph；USB1/PCIe1均保持关闭，COMBPHY1无双重占用 |
| 风扇 | GPIO4_C7/CN1.21的PWM2_CH3_M1，60,000ns、正常极性来自参考DTS；没有凭空定义fan-supply/tach/停转保证。40°C map限制state1–4，60°C固定state5（255），2°C迟滞；CPU区1秒轮询，保留原CPU passive maps |

## PWM v4 的来源与限制

6.18.66 的 `pwm-rockchip.c` 仅支持v1–v3，SoC DTSI也没有参考的`pwm2_8ch_3`。
新增驱动使用独立 `CONFIG_PWM_ROCKCHIP_V4`，不伪装成v3兼容。
寄存器、HIWORD写掩码和连续输出配置顺序来源为固定 Rockchip vendor 提交
`710b52bf89794b837e03638605067e40b9754f85`：

- `drivers/pwm/pwm-rockchip.c` SHA-256 `b33d994c920fac1ff351e46df3ee4d26de8cea543a25f1a201986313edba8115`。
- `arch/arm64/boot/dts/rockchip/rk3576.dtsi` SHA-256 `48fa925dab51071679e82d0ded425e0695132640a77dc28bef62784ab6da0f6f`。

已用 `git show <commit>:<path>` 与缓存文件逐字节核对；缓存只提供可追溯输入，正式补丁
留在本层。节点采用0x2ade3000/0x1000、GIC SPI111、CLK_PWM2/PCLK_PWM2和已存在的
`pwm2m1_ch3`。没有猜加独立reset：已知复位线控制共享PWM2块，vendor此通道也未声明reset。

驱动只实现连续、边沿对齐PWM，支持正常/反向极性、周期及占空比。period先检查32位计数
范围，再用64位乘除换算；无法表达的周期返回ERANGE。probe核对v4版本，不重置寄存器；
活动的非默认时钟源/divider或非连续模式返回EOPNOTSUPP，不能宣称支持所有固件PWM状态。
两个时钟通过devm在驱动生命周期内常开，注册失败按devres释放，apply/get_state没有时钟
引用计数配对；保留标准固件输出不需要在probe中改波形。驱动卸载/解绑或probe失败后的
时钟释放不能保证保持风扇输出，该行为及实际波形均待实板验收。
捕获、one-shot、IR、wave-table、动态时钟缩放和共享PWM复位管理不在首版实现内。

## M2/M3 必要配置交接

本轮临时使用arm64 defconfig加PWM_ROCKCHIP_V4验证对象编译；这不是已冻结的发行内核配置。
M2至少核对以下配置及依赖，根文件系统启动所需驱动应内建或精确进入initramfs：

| 范围 | 必需配置 |
| --- | --- |
| 电源/时钟 | ARCH_ROCKCHIP、COMMON_CLK、CLK_RK3576、PINCTRL_ROCKCHIP、I2C_RK3X、MFD_RK8XX、MFD_RK8XX_I2C、REGULATOR_RK808、PINCTRL_RK805、REGULATOR_FIXED_VOLTAGE |
| 控制台/存储 | SERIAL_8250、SERIAL_8250_DW、SERIAL_8250_CONSOLE、MMC_DW_ROCKCHIP、MMC_SDHCI_OF_DWCMSHC、EXT4_FS及目标rootfs/initramfs依赖 |
| 网络 | STMMAC_ETH、DWMAC_ROCKCHIP、MOTORCOMM_PHY；板外GMAC0所需PHY驱动据实际器件追加 |
| USB | USB_DWC3、USB_DWC3_HOST或DUAL_ROLE、USB_XHCI_HCD、PHY_ROCKCHIP_INNO_USB2、PHY_ROCKCHIP_USBDP |
| 风扇/温控 | PWM、PWM_ROCKCHIP_V4、SENSORS_PWM_FAN、ROCKCHIP_THERMAL、THERMAL_OF、CPU_THERMAL、CPU_FREQ、对应cpufreq与thermal governor |

注意arm64 defconfig当前没有启用MOTORCOMM_PHY，不能仅依赖默认配置就宣布板载网口驱动配套。
M1没有修改board Hook、默认vendor扩展、profile、U-Boot/rkbin来源或包命名，相关接入属于M2。

## 开发验证

在被忽略的 `output/bsp-0005/m1-development/` 中使用独立临时clone；原 `linux-6.18/`
checkout未修改。相对Armbian根的重放步骤为：在固定内核源码依次应用0001/0002补丁，
将本层dt/三个文件复制到`arch/arm64/boot/dts/rockchip/`，再用目标include目录执行CPP/DTC。
目标Makefile规则由M2消费本层metadata生成；独立测试不依赖新路线已接入。

```bash
# 以下在临时内核根执行，output路径与测试目录应单独分配。
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=../build defconfig
scripts/config --file ../build/.config --enable PWM_ROCKCHIP_V4
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- O=../build -j8 W=1 \
  drivers/pwm/pwm-rockchip-v4.o
```

开发期首轮DTC发现GPIO头文件包含顺序及DTS未定义的NORMAL符号，已分别在入口提前包含
GPIO binding、将正常极性编码为0修正；最终CPP/DTC通过。最终命令和结果保存于
`output/bsp-0005/m1-development/development-results.json`，CPP/DTC/局部编译/checkpatch日志同目录。

| 检查 | 结果与限度 |
| --- | --- |
| CPP/DTC，含symbols | PASS；DTB 175,216字节，5条GPIO interrupt_provider告警均位于未改SoC定义，独立测试与上游对照 |
| arm64 `W=1` 新PWM驱动对象编译 | PASS，33520字节；没有完整Image/modules/DEB或运行时硬件验证 |
| checkpatch | 0 errors、4 warnings，退出码1；提示提交说明行宽、MAINTAINERS核对和binding/驱动补丁拆分；本层作为本地移植输入保留，不能宣称上游评审已通过 |
| 独立重放/schema/硬件属性 | 测试角色另报告；与开发编译结果分别记录 |
| 实板/镜像/headers | NOT-RUN，属于后续H1/M2–M6 |

DTB SHA-256 `47ca468b639ab61b303cb6cb2b38ef0c1605932174c50cc5953a014a9e7c99c8`；
新驱动对象 SHA-256 `6e119435cee3c376a6c86cf9bbf1f5516a0b0f319e4e7c0820110028a34b4b59`。
原A1/CM5 vendor隔离和整个仓库的最终门禁由主Agent汇总；本角色不操作Git index、提交或分支。

## 输入冻结摘要与回退

| 正式输入 | SHA-256 |
| --- | --- |
| .gitattributes | `9bdbabaf329c4420cf042ad31fdc871ea6b521d4db278e21fe282c7a736a81a3` |
| 0000.patching_config.yaml | `29154e227001c9fd751bdc6c9e6e0bd1dbab5385bba666723ee88408337b5fe7` |
| 0001-pwm-add-rk3576-v4-continuous-output.patch | `7ff58efb782dda4d71c319157197a57b576452b91176ec0f221ac3bb801e9a03` |
| 0002-dt-bindings-add-cm5-a7-board.patch | `2b17633683a4d6d6b1b3c1421b2805b9c6dafddee4280c0d1412e4c37a7dd5a0` |
| dt/rk3576-100ask-a1-cm5-newbeepi-a7.dtsi | `6e664eda1757eaee1b6ff3e929982b60e7ff4609ba7682bcd0ab338062b81997` |
| dt/rk3576-100ask-a1-cm5.dtsi | `abdf20c88f63010eb3e4c6c597ba6b42dcf58c2af29637689f6d1aa131036761` |
| dt/rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dts | `088b9c16aeaeb0ccf966be1be4ac135c204770986dea026ed4a249adc44ecf8d` |

回退时选择原vendor构建路线或移除这套未接入的新层；不覆盖历史DTB或软件包。
测试发现问题后修改本层对应输入，重放、编译并重新冻结摘要；实际包内容变化在M3以后递增版本。
当前底板缺少完整电路/实物，H1至少验证SD检测/PWREN、两个RJ45与PHYID/时钟/延迟、USB供电
角色与速率、风扇实际占空比/起转/故障状态及CPU温控/critical动作，不能用schema通过代替这些结果。
