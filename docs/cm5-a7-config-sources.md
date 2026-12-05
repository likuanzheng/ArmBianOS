# CM5/A7 配置采纳依据

2026-12-05 建立，2026-12-06 复核收尾 · BSP-0005 补充 · 需求 `REQ-CM5-RT618-011`。

按用户确定的原则：器件在核心板上，采用 CM5 原版配置；不在核心板上，采用 A7 参考 DTS 配置。
器件所在地以《DShanPi-CM5原理图》核对。原 CM5 common 文件同时包含旧底板器件，
逐器件判断归属后采用对应参数。

| 器件或功能 | 位置及采纳来源 | 当前落实 |
| --- | --- | --- |
| RK806/供电、CPU 电源与核心板 I/O 电压域 | 核心板；CM5 原版 PMIC/common，结合原理图 | 保留电源拓扑、地址/中断和电压约束；按目标 6.18 binding 转换写法 |
| eMMC | 核心板；CM5 原版 `&sdhci` | 8 位、200 MHz 上限、HS400 1.8 V、enhanced strobe、full-pwr-cycle-in-suspend；原理图补全 S3 电源引用 |
| GMAC1 / YT8521S | 核心板；CM5 原版 `&gmac1`/MDIO1 | 保留地址0、C5低有效复位20ms/100ms、rgmii-rxid、output和TX delay0x1a；原理图补全C7 IRQ与供电 |
| 调试 UART0 | 核心板 SoC 与连接器；CM5 原版串口定义 | UART0 M0、1.5 Mbaud；vendor FIQ 接口转换为上游 ttyS0，连接与波特率保持 |
| SD 卡座和电源控制 | 底板；A7 6.18 DTS，6.1 DTS交叉核对 | 200 MHz上限、SDR104、原生PWREN，卡VDD引用vcc_3v3_s0；核心板PLDO5负责I/O电压，Q11负责检测反相 |
| GMAC0 板外 PHY | 底板；A7 参考 DTS | 地址0、C2复位/C6中断、TX delay0x1b等按参考定义；实际PHY与CN3连接待实板 |
| USB0 Host、底板 VBUS 开关 | 底板；A7 参考 DTS | 固定Host、GPIO1_C1高有效；电源属性采用6.18绑定，实际CC/供电方向待实板 |
| 风扇 | 底板；A7 参考 DTS | PWM2_CH3_M1、60000ns、正常极性和40/60℃策略；驱动按目标内核补齐，实际电路/供电待实板 |
| PCIe、无线、显示/音频和扩展器件 | 按原理图确定归属，再选对应来源 | 保留各自原版来源；本轮基础系统验收范围按 PREHW 计划，不在本轮自动增加功能 |

6.18 移植时保留原有硬件参数，对驱动接口、节点名称和属性表达做相应转换。
核心板原配置未描述的固定连接可由核心板原理图补全，并记录出处。
跨板接口同时满足核心板电压/复用约束与底板 DTS 定义；发生资源重复时记录冲突和处理结果。
两份 A7 DTS 存在版本差异时，以目标 6.18 DTS 为本次移植输入，6.1 保留作对照，并记录差异。

本轮修正此前的保守策略：eMMC 的 HS200 改回 CM5 原版 HS400/ES；SD 的50MHz/no-1-8-v及
新增GPIO供电regulator改回 A7 6.18 DTS 的 SDR104/原生PWREN。历史 M1 输入和验证记录保持，
新 DTB 与验证另建证据。恢复能力声明不等于实板已能运行在最高速率；H1 单独验证。

## 核心板参数复核与迁移差异

原 CM5 common 在 ArmBianOS `5a8a000b` 与 `22418c43` 的字节相同，SHA-256 为
`76cbf3c08d17c291c6d315e7ccad3199cd0d270de66549402c829a099f6461b1`。
PMIC/驱动依据为 vendor 提交 `710b52bf89794b837e03638605067e40b9754f85`：

| 原始输入 | SHA-256 |
| --- | --- |
| arch/arm64/boot/dts/rockchip/rk3576-rk806.dtsi | `fd7f58fcb293d03e1b7c46d94c01d0430593ad6214adc2fd529c192c2fcb661b` |
| drivers/mfd/rk806-core.c | `00d164bf426e55277dfc5dce7178592dc7f47c33562378899dfd311b513e22a2` |
| drivers/regulator/rk806-regulator.c | `c1ca52d319e3e2f4128c1e58c46fce99513ec59918e6487285b2600f833ced58` |

GMAC1 的时钟/模式/TX delay/复位时序与 CM5 原版一致，未被 A7 的 GMAC0 参数覆盖。
21 路 regulator 的 min/max/ramp/suspend 数值与原 CM5 PMIC include 一致。
原 `pmic-reset-func = <1>` 通过目标支持的 `rockchip,reset-mode = <1>` 恢复。
UART0 的 FIQ 调试接口迁为标准8250，物理串口与波特率保持；PMIC标准pinctrl名称按6.18驱动表达。

以下差异还没有达到 CM5 原版运行行为等价，后续必须按原版来源继续迁移/验证：

| 原版内容 | 当前6.18差异与后续工作 |
| --- | --- |
| low_voltage_threshold=3000、shutdown_voltage_threshold=2700 | vendor RK806驱动消费，上游无对应配置入口；目前不能保证这些阈值已由Linux重新设置，需要驱动迁移或核对固件/芯片现值 |
| shutdown-sequence、vb-shutdown-sequence | vendor写入21路关断序列，上游无同等DT入口；保留原序列来源，迁移前不能宣称已等价 |
| pmic-power-off pinctrl | vendor选择专用状态，上游采用system-power-controller/DEV_OFF路径；需要核对实际关断功能 |
| CPU OPP/PVTM/binning/低温电压 | 目标使用上游OPP，未移植vendor完整动态机制。例：小核1.8GHz原通用值887500µV、目标825000µV；大核2.208GHz原950000µV、目标925000µV；vendor还可能选择L0–L10并实施低温电压下限。后续应按CM5原版评估迁移，当前不能称为同一DVFS配置 |
| PMIC温度阈值 | vendor声明和实际驱动判断存在差异，必须分别核对寄存器写入与实测，不能仅凭DT声明保证160℃行为 |

`regulator-init-microvolt` 和 `buck5-feedback-disable` 等原始文本在固定vendor RK806驱动中
也未找到消费入口，不把文本省略说成有效行为丢失；不添加目标驱动不解析的伪属性。
上表为实际迁移缺口，不随 DTB/schema 通过自动关闭。后续电源与DVFS验证使用原CM5来源，
并保存新的输入、寄存器/驱动依据及实板结果。
