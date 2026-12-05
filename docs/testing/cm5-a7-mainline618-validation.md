# CM5/A7 mainline 6.18 的独立验证

2026-12-05 · BSP-0005 / M1 · test_engineer · 接收人：主 Agent、嵌入式工程师。

## 结论与边界

M1 板级层的软件验证 PASS：固定内核上独立重放两份补丁及三份 DT 输入，目标 DTB
编译/反编译、12 组硬件与驱动契约、新增 binding 文档、全量及定向 schema 检查均通过。
新旧 PWM、pwm-fan、Rockchip 温度驱动的四个 arm64 对象在 `W=1` 下编译通过，stderr 为空。
五个针对性错误输入均被对应契约拒绝，原始目标 DTB 的字节未改变。

目标 DTB 为 **175,216 字节**，SHA-256
`47ca468b639ab61b303cb6cb2b38ef0c1605932174c50cc5953a014a9e7c99c8`，与嵌入式角色开发产物一致。
DTC 仅有未修改 RK3576 SoC 的 5 条 GPIO interrupt-provider 告警，无新增告警；
目标全量及分组 schema 均无 stdout/stderr 诊断。

本报告证明软件输入、编译和约束检查结果。A7 板外 PHY、Type-C 电气角色、风扇接口/反相/供电和
真实温控均未上板验证；M2 构建路线、M3 内核/headers 和 M5 镜像仍待执行。

## 输入与环境

| 项目 | 实际身份 |
| --- | --- |
| 内核 | Linux 6.18.66，`2c7bb1d0212c23234a9f85123eb7a36eecc76776` |
| ArmBianOS 继承基线 | M0 `921e83205`、收尾 `df2ab82e1`；本轮实现分支 `bsp/cm5-a7-mainline618` |
| M1 正式实现提交 | `fd68764f98aaad538839ff97295a4cd6b4a5e30d`；七个专属层输入与本报告的摘要一致，提交动作未改变已验证字节 |
| 正式输入层 | `patch/kernel/rk3576-dshanpi-a1-cm5-mainline-6.18/`，源码负载 6 文件及补充容器属性 1 文件，摘要如下 |
| 硬件依据 | [CM5/A7 连接矩阵](../hardware/cm5-a7-mainline618-mapping.md)：CM5 图纸连接和 A7 参考推断分别标明；未用 Raspberry Pi CM5 数据手册推导 RK3576 电气关系 |
| 基础工具 | CPP/GCC 11.4.0、DTC/fdtget 1.6.1、make 4.3、AArch64 binutils 2.38 |
| Schema | 项目缓存 dtschema 2025.8、pylibfdt 1.7.2.post2、jsonschema 4.17.3、ruamel.yaml 0.19.1、rfc3987 1.3.8、yamllint 1.37.1；满足目标内核最低 dtschema 2023.9 |
| 工作目录 | ArmBianOS 仓库根；测试树 `output/bsp-0005/m1-validation/run-02/kernel/`，对象目录 `run-02/build/` |
| 实板/烧录 | 当前无设备；PCB 实物版本、介质和接入待确认；未进入 WAITING_FLASH |

系统 PATH 起初未暴露 dt-schema，但项目缓存已具备全部依赖；本轮直接使用缓存，未修改系统包。
运行缓存工具前设置：

```bash
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/cache/pip/base/lib/python3.10/site-packages"
```

工具的通用约束与内核器件 binding 配合使用，方法参见
[dt-schema 文档](https://pypi.org/project/dtschema/)。`dt-check-compatible` 已确认两个 dshanpi
板 compatible 及 `rockchip,rk3576-pwm` 都有 schema 匹配，避免将未匹配节点误记为验证通过。

| 输入文件 | SHA-256 |
| --- | --- |
| `.gitattributes` | `9bdbabaf329c4420cf042ad31fdc871ea6b521d4db278e21fe282c7a736a81a3` |
| `0000.patching_config.yaml` | `29154e227001c9fd751bdc6c9e6e0bd1dbab5385bba666723ee88408337b5fe7` |
| `0001-pwm-add-rk3576-v4-continuous-output.patch` | `7ff58efb782dda4d71c319157197a57b576452b91176ec0f221ac3bb801e9a03` |
| `0002-dt-bindings-add-cm5-a7-board.patch` | `2b17633683a4d6d6b1b3c1421b2805b9c6dafddee4280c0d1412e4c37a7dd5a0` |
| `dt/rk3576-100ask-a1-cm5-newbeepi-a7.dtsi` | `6e664eda1757eaee1b6ff3e929982b60e7ff4609ba7682bcd0ab338062b81997` |
| `dt/rk3576-100ask-a1-cm5.dtsi` | `abdf20c88f63010eb3e4c6c597ba6b42dcf58c2af29637689f6d1aa131036761` |
| `dt/rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dts` | `088b9c16aeaeb0ccf966be1be4ac135c204770986dea026ed4a249adc44ecf8d` |

前六份源码/导入输入在重放后保持冻结；第七份 `.gitattributes` 为随后增加的补丁容器元数据，
不改变任何 patch 或 DTB 字节。其摘要及原输入一致性已复核。

## 命令、日志与时间

原始重放脚本、局部编译脚本和错误输入验证脚本分别保存在
[replay_m1.py](../../output/bsp-0005/m1-validation/replay_m1.py)、
[compile_m1.py](../../output/bsp-0005/m1-validation/compile_m1.py) 和
[rejection_checks.py](../../output/bsp-0005/m1-validation/rejection_checks.py)。
每次新重放使用独立 run 名称；本轮实际命令为：

```bash
python3 -u output/bsp-0005/m1-validation/replay_m1.py run-02
python3 -u output/bsp-0005/m1-validation/compile_m1.py
python3 -u output/bsp-0005/m1-validation/rejection_checks.py
```

重放从 `2026-12-05T22:33:19.116569+08:00` 到 `2026-12-05T22:34:01.979121+08:00`，耗时 `42.863` 秒。
局部配置/编译从 `2026-12-05T22:35:02.902910+08:00` 到 `2026-12-05T22:35:11.916449+08:00`，耗时
`9.014` 秒。会话 39518、82651 均已退出；本测试未启动完整内核或镜像构建。

[重放结果](../../output/bsp-0005/m1-validation/run-02/results.json)、
[局部编译结果](../../output/bsp-0005/m1-validation/run-02/compile-results.json)、
[实际源码空白检查](../../output/bsp-0005/m1-validation/run-02/source-whitespace-results.json)保存
逐条 argv、cwd、起始时间、耗时、真实退出码和日志名。
[验证摘要](../../output/bsp-0005/m1-validation/m1-validation-summary.json)关联输入、制品和检查结果。

重放流程由 `git archive <固定 commit>` 经 tar 解出到测试目录，再逐份 `git apply --check` / `git apply`，
导入 `dt/`，使用 CPP/DTC 编译。设置 `GIT_CEILING_DIRECTORIES` 指向测试目录，防止 Git 向上发现
ArmBianOS 仓库后跳过补丁路径；测试不更改主仓库 index 或源码工程师的目录。

## 测试记录

| 类型 | 命令/检查 | 预期 | 实际结果 | 证据 |
| --- | --- | --- | --- | --- |
| 基线 | 未修改 6.18.66 的 `dt-mk-schema -j`、上游 Sige5 CPP/DTC/全 schema | 建立上游告警对照 | PASS；schema 无诊断；DTC 5 条既有告警 | baseline-schema-result.json、baseline-dtb-results.json |
| 来源重放 | 固定 commit 的 git archive/tar；两份 patch 的 apply --check/apply；三份 DT 导入 | 输入可独立恢复 | PASS，命令均退出 0；6 文件摘要与正式层一致 | run-02/results.json |
| DTB 构建 | `cpp -nostdinc -undef -D__DTS__ -x assembler-with-cpp ...`、`dtc -I dts -O dtb -@ ...` | 目标可编译且无新增告警 | PASS，退出 0；仅同上游 5 条告警 | target-cpp/target-dtc 日志 |
| 属性与驱动 | `python3 tools/check-cm5-mainline618-dtb.py <DTB> --config <实际 .config>` | 12 组契约通过 | PASS，退出 0 | final-properties.json |
| Binding 文档 | `dt-doc-validate -u <bindings> <PWM YAML> <arm/rockchip.yaml> <vendor-prefixes.yaml>` | 新 PWM/板型 binding 正确 | PASS，退出 0；无诊断 | new-binding-docs 日志 |
| 全量 schema | `dt-mk-schema -j -o <processed> <bindings>`；`dt-validate -s <processed> <DTB>` | 全目标节点符合配套 binding | PASS，退出 0；无诊断 | target-schema-prepare/target-schema-all 日志 |
| 定向 schema | `dt-validate -l` 的 pwm/fan、thermal、PMIC/storage、network/USB/PHY 四组 | 必需功能无隐藏 binding 错误 | PASS，各退出 0；无诊断 | target-schema-*.log |
| 驱动配置 | arm64 defconfig＋显式功能选择后 `olddefconfig` | Kconfig 依赖可满足 | PASS，实际 .config 含 PWM v4、PMIC/存储/网络/USB/温控所需选择 | compile-results.json、final-properties.json |
| 局部构建 | `make ... ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- W=1 -j4 drivers/pwm/pwm-rockchip-v4.o drivers/pwm/pwm-rockchip.o drivers/hwmon/pwm-fan.o drivers/thermal/rockchip_thermal.o` | 新驱动与原有接口可编译 | PASS，退出 0，stderr 为空 | compile-affected-objects 日志 |
| 失败路径 | 五份故意错误的 DTB/.config 副本 | 对应契约应拒绝且原始 DTB 不变 | PASS，五次检查器均退出 1；拒绝验证脚本退出 0 | rejection-checks/results.json |
| 源码空白 | 干净基线上 `git apply --check --whitespace=error-all`，新增 C/YAML/DT 的 no-index/逐行检查 | 容器豁免不放松真实源码 | PASS；两份 patch 严格检查退出 0；新增源无空白诊断 | source-whitespace-results.json |
| 实板 | 启动、外设、PWM 波形、温控响应 | 设备到货后验证 | NOT_RUN | H1 后续执行 |

`git diff --no-index --check /dev/null <新增源>` 的退出 1 表示预期的新文件差异，不能直接当成
空白失败；本轮同时检查无 stdout/stderr 空白诊断、无行尾空白/缩进空格后接 Tab/EOF 多余空行。
两份补丁在干净内核上的 `--whitespace=error-all` 另行通过。

## 硬件契约与失败用例

[检查器](../../tools/check-cm5-mainline618-dtb.py)从实际 DTB 解析 phandle、引脚和供电图，预期值来自硬件矩阵：
UART0 M0 与 1.5 Mbaud stdout；I2C1 M0 的 RK806/IRQ；八核供电和 OPP 范围；eMMC 直接引用
BUCK4/BUCK8 的 S3 电源；SD 原生 DETn、独占 B6 供电控制和 PLDO5；双 PHY 的地址、复位、IRQ；
USB0 的上游 `phy-supply`、GPIO1_C1 VBUS 和 COMBPHY1 互斥；PWM2_CH3_M1 的周期/极性及
CPU 两簇 40/60°C fan maps、八核 passive cooling 和六个原始 115°C critical trips。

GPU 不在本轮最小基础系统范围内，检查器不强迫启用 GPU 主动风扇 map；所有 SoC critical trips
仍必须保留。风扇电源没有直接硬件依据，检查器不强迫虚构 `fan-supply`。

| 错误输入 | 预期拒绝项 | 实际 |
| --- | --- | --- |
| disabled-fan | fan-pwm-v4 | 检查器退出 1，PASS |
| 删除 package critical trip | thermal-protection | 检查器退出 1，PASS |
| eMMC VCCQ 误指向 S0 电源 | storage-supplies-detect | 检查器退出 1，PASS |
| VBUS 误占 GPIO0_C7 PHY IRQ | usb-vbus-resource-exclusion | 检查器退出 1，PASS |
| .config 缺 PWM v4 驱动 | required-driver-config | 检查器退出 1，PASS |

供电失败用例发现早期检查器只沿父电源追溯到 BUCK8，会错误放行 S0 中间节点；
已修正为核对直接 S3 引用，并复验正确/错误输入。原实现 DTB 始终使用正确的 S3 引用。
历史首次检查器结果保存在 rejection-checks/first-checker-results.json。

## 告警与制品

五条既有 DTC 告警均为 `(interrupt_provider)`：`/pinctrl/gpio@27320000`、`@2ae10000`、
`@2ae20000`、`@2ae30000`、`@2ae40000` 缺 `#address-cells`。未修改内核的 Sige5 与本目标
告警类别、节点和文字逐条一致；本轮没有为消除这些上游告警改动通用 GPIO 描述。

| 对象 | 大小（字节） | SHA-256 |
| --- | --- | --- |
| 目标 DTB | 175216 | `47ca468b639ab61b303cb6cb2b38ef0c1605932174c50cc5953a014a9e7c99c8` |
| `.config` | 314887 | `cacedb6b137d920880dde0418d95b6cfc8a0a647944c5d559fe00af6f6722b63` |
| `drivers/pwm/pwm-rockchip-v4.o` | 33584 | `9753e9300762aa0f47ef9789c5d30d3b0e8675811dad129dbfe36de818ce10f2` |
| `drivers/pwm/pwm-rockchip.o` | 39808 | `aad0e8315b8cde6afff236fbf1580da89776031ad19b7f315dd94ef122ec4e76` |
| `drivers/hwmon/pwm-fan.o` | 64864 | `4156bc33a28bbdb0de48f74857a17f882acdbdfee853f795961597a4c2cb4ae8` |
| `drivers/thermal/rockchip_thermal.o` | 95024 | `e5f395ed37fd3dabe5cdf1a9a094eb418e3510db33c29e46289cd8bd79c8f514` |
| 检查器源码 | 19628 | `b413d3c91da8795cf040144fa4f0b03ea92d7ba0797fcdd76e3e994c69b20198` |

原始 DTB、配置、对象、预处理/反编译结果和日志保存在测试输出目录；它们不是 DEB 或镜像。
上述原始证据由 Git 忽略，需与小型验证摘要分开保存。

## 后续交接

M1 无未解决的新增编译/schema/硬件契约错误。正式实现已由主 Agent 保存为 `fd68764f9`，
整体状态和证据提交由主 Agent 汇总。
M2 需将已验证板级输入接入 mainline618 路线，并将这里的局部功能选择回收到正式配置。
尤其不能漏 `MOTORCOMM_PHY`（板载为 YT8521S）；本轮测试配置显式设为内建。
`PINCTRL_RK805` 和 USBDP PHY 在本轮 defconfig 中为模块，正式启动驱动/模块/initramfs 配套
需在 M2/M3/M5 固定并验证；局部对象通过不表示已具备可启动的完整包集。

H1 继续核对 SD 卡座 DET/PWREN、实际网口与 PHY、RGMII 延迟/时钟、USB Type-C 供电方向/CC/速率、
风扇电路与起转极性、温控响应、critical 关断及恢复。当前全部实板结果为 NOT_RUN。
测试角色未修改原 A1、vendor 路线、历史锁或原始参考资料，未操作 Git index、推送、发布或烧录。
