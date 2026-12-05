# CM5/A7 配置来源修正的独立验证

2026-12-05 · BSP-0005 补充 · test_engineer · 需求 `REQ-CM5-RT618-011`。
接收人：主 Agent、嵌入式工程师。验证执行于 2026-12-05，交接于 2026-12-06。

## 本轮结论

**配置来源描述验证：PASS；核心板电源/DVFS 行为等价：NOT_RUN，未完成。**

本轮选择的配置来源与属性修正通过软件验证：固定 Linux 6.18.66 的干净源码上独立重放，
CPP/DTC、反编译、12 组契约和全量 schema 检查 PASS。五个退回错误来源或此前保守策略的
输入均被对应契约拒绝。目标 DTB 为 **174,955 字节**，SHA-256
`9093d78e770d122a2f96e735121f88ff5a8f2d847b4eb0808370b2f689112f2f`。

结果关联基线 `29eb8818f` 和正式修正提交 `3715d9279bb1864e059a2c4ec34a409f44556509`。
DTC 仍仅有上游原有的 5 条 GPIO interrupt-provider 告警，无新增告警；binding 文档检查、
schema 生成和全量目标校验均无诊断。驱动补丁未变，本轮未重复四对象编译或 M0 的 184 项检查。

这些结果只覆盖本轮明确修正的参数。CM5 原版 PMIC 低压/关断阈值、关断序列、关断 pinctrl
及 CPU PVTM/DVFS 等仍有迁移缺口，不能据 12 组契约称整个 CM5 BSP 行为等价。
HS400、SDR104、PMIC 复位/关断、休眠和所有电气/实板运行均为 NOT_RUN。

## 来源与实际目标属性

[配置采纳依据](../cm5-a7-config-sources.md)规定：核心板器件采用 CM5 原版；底板器件采用
目标 A7 6.18 参考 DTS，并满足核心板固定供电和引脚约束。[硬件矩阵](../hardware/cm5-a7-mainline618-mapping.md)
用于确认器件位置和跨板连接。CM5 common 同时包含旧底板定义，不能整份继承。

| 对象 | 采纳来源 | 实际编译结果与检查 |
| --- | --- | --- |
| eMMC | 核心板，原 CM5 `&sdhci` | 8 位、200,000,000 Hz、`mmc-hs400-1_8v`、`mmc-hs400-enhanced-strobe`、`full-pwr-cycle-in-suspend`、non-removable 均保留 |
| eMMC 固定供电 | 核心板原理图补全 | VCC 直接引用 RK806 `dcdc-reg4`（S3 3.3 V），VCCQ 直接引用 `dcdc-reg8`（S3 1.8 V），未改为 S0 开关后电源 |
| RK806 复位功能 | 核心板，CM5 vendor `pmic-reset-func=1` | 目标驱动消费的 `rockchip,reset-mode=<1>` 存在；不保留无效的未转换 vendor 属性 |
| SD 卡座与电源控制 | 底板，A7 6.18 DTS | 4 位、200,000,000 Hz、SDR104、允许 1.8 V；五组原生 pinctrl 包括 GPIO0_B6 PWREN；无额外 B6 GPIO regulator |
| SD 供电和检测 | A7 引用＋核心板约束 | 卡 VDD 为 `vcc_3v3_s0`，I/O 为 PLDO5（1.8–3.3 V）；GPIO0_A7 原生 DETn 保留，未额外反相 |

目标 DTB 解析出的全部相关值保存在
[observed-configurations.json](../../output/bsp-0005/config-source-validation/run-01/observed-configurations.json)。
检查器将原来的 SD “GPIO regulator/native PWREN 二选一”收紧为 A7 的 native PWREN。

## 输入身份

| 项目 | 身份 |
| --- | --- |
| 内核 | `2c7bb1d0212c23234a9f85123eb7a36eecc76776`，Linux 6.18.66 |
| ArmBianOS 继承基线 | `29eb8818ffd7f3f4f6d897e7c06bcf66dd9720ae` |
| 本轮实现 | `3715d9279bb1864e059a2c4ec34a409f44556509`，源文件与已验证七文件清单逐字节匹配 |
| 专属输入层 | `patch/kernel/rk3576-dshanpi-a1-cm5-mainline-6.18/` |
| 检查器快照 | `8a811fb7ae699dd50a6160d17eb15cffc7d737d2119150238cd7f0d004ffb48b` |
| 复用局部测试配置 | SHA-256 `cacedb6b137d920880dde0418d95b6cfc8a0a647944c5d559fe00af6f6722b63`；仅为此前实际 olddefconfig 后的测试配置，未充当 M2 正式配置 |

| 输入文件 | SHA-256 |
| --- | --- |
| `.gitattributes` | `9bdbabaf329c4420cf042ad31fdc871ea6b521d4db278e21fe282c7a736a81a3` |
| `0000.patching_config.yaml` | `29154e227001c9fd751bdc6c9e6e0bd1dbab5385bba666723ee88408337b5fe7` |
| `0001-pwm-add-rk3576-v4-continuous-output.patch` | `7ff58efb782dda4d71c319157197a57b576452b91176ec0f221ac3bb801e9a03` |
| `0002-dt-bindings-add-cm5-a7-board.patch` | `2b17633683a4d6d6b1b3c1421b2805b9c6dafddee4280c0d1412e4c37a7dd5a0` |
| `dt/rk3576-100ask-a1-cm5-newbeepi-a7.dtsi` | `a240f1312b7e442aad389d0d01810ee3ed731900fdd47541f26c6de9951fcc9b` |
| `dt/rk3576-100ask-a1-cm5.dtsi` | `0974f1da1ca03d144e7c29f3245b43c89b32ad1ccf87d08c4a1fb3f5b8376545` |
| `dt/rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dts` | `088b9c16aeaeb0ccf966be1be4ac135c204770986dea026ed4a249adc44ecf8d` |

本轮仅两份 DTSI 改变。两份驱动/binding 补丁的字节已与历史 M1 快照核对一致；
此前四对象编译证据继续保留，未以重复编译制造新的实现结论。

## 复现、时间与日志

从 ArmBianOS 仓库根执行：

```bash
python3 -u output/bsp-0005/config-source-validation/verify_config_sources.py run-01
python3 -u output/bsp-0005/config-source-validation/reject_wrong_sources.py
```

独立重放开始于 `2026-12-05T23:52:35.829007+08:00`，结束于 `2026-12-05T23:53:14.624497+08:00`，
耗时 `38.794` 秒，真实脚本退出码 0；会话 81845 已退出。
错误来源用例脚本退出码 0，每个被测错误输入的检查器退出码为预期的 1。

[重放脚本](../../output/bsp-0005/config-source-validation/verify_config_sources.py)、
[来源回退脚本](../../output/bsp-0005/config-source-validation/reject_wrong_sources.py)、
[逐命令日志索引](../../output/bsp-0005/config-source-validation/run-01/results.json)和
[验证摘要](../../output/bsp-0005/config-source-validation/validation-summary.json)保存实际 argv、cwd、
开始时间、耗时、退出码、输入快照与制品摘要。原始历史 M1 报告、JSON、DTB 和日志未覆盖。

测试使用新解出的独立内核目录，并设置 `GIT_CEILING_DIRECTORIES` 防止 Git 向上发现外层仓库。
两份补丁在未修改基线上以 `git apply --check --whitespace=error-all` 核对，再实际应用并导入三份 DT。
Schema 继续使用已有项目缓存 dtschema 2025.8 / pylibfdt 1.7.2.post2；CPP/DTC 仍为11.4.0/1.6.1。
未更新系统包，也未修改开发者构建目录、Git index、原始资料或历史锁。

## 验证记录

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| 基线与来源 | 固定 commit 的 git archive/tar；两份补丁严格检查/重放；三份 DT 导入 | PASS，退出码均0；七文件与正式提交匹配 | run-01/results.json、validation-summary.json |
| CPP/DTC | 目标预处理、带符号 DTB 编译和反编译 | PASS，退出0；仅同上游5条GPIO告警 | target-cpp/target-dtc/target-decompile 日志 |
| 属性/配置 | 检查器解析目标 DTB，并使用复用的实际局部测试 .config | PASS，12组契约全部通过 | run-01/properties.json |
| Binding 文档 | 新 PWM/板型/前缀 YAML 的 dt-doc-validate | PASS，退出0，无诊断 | new-binding-docs 日志 |
| 全量 schema | dt-mk-schema 与 dt-validate -s processed-schema.json | PASS，退出0且stdout/stderr为空 | target-schema-prepare/target-schema-all 日志 |
| Compatible 覆盖 | dt-check-compatible 三个目标字符串 | PASS，退出0，三个均有匹配 | documented-compatibles 日志 |
| 源码空白 | 补丁 whitespace=error-all；三份 DT no-index/逐行检查 | PASS，无真实源码空白错误 | run-01/dt-whitespace-results.json |
| 错误来源 | 五种真实来源/策略回退的副本 | PASS，检查器每次退出1且仅对应契约失败；原始目标字节不变 | source-regression-checks/results.json |
| 驱动/旧制品 | 未变化驱动对象、M0旧制品 | NOT_RUN（本轮不重复）；已核对驱动补丁字节未变 | unchanged_driver_inputs |
| 完整系统/实板 | 完整内核、headers/DEB、镜像、烧录和运行 | NOT_RUN | M2–M6/H1后续执行 |

三份 DT 的 `git diff --no-index --check /dev/null <源文件>` 退出1表示预期的新文件差异；
其stdout/stderr空白诊断为空，另做逐行校验通过。该退出1不应误报为测试失败，
也不能将整轮所有外部命令统称为退出0。

12组契约中的 PMIC 和存储检查已扩展到本轮来源/模式；其他 UART、CPU供电、PHY、USB、
PWM和thermal连接约束继续检查。CPU供电/OPP范围自洽仅证明电压落在regulator区间，
不证明vendor PVTM/binning/低温补偿已等价迁移。

## 来源回退用例

| 故意错误的副本 | 预期拒绝 | 实际 |
| --- | --- | --- |
| eMMC退回此前HS200策略并移除HS400/ES | storage-supplies-detect | PASS，检查器退出1 |
| PMIC退回未转换的pmic-reset-func而删upstream属性 | pmic-i2c1-m0-irq | PASS，检查器退出1 |
| 底板SD误取旧CM5 carrier的150MHz | storage-supplies-detect | PASS，检查器退出1 |
| SD退回no-1-8-v/无SDR104策略 | storage-supplies-detect | PASS，检查器退出1 |
| SD退回缺native PWREN的四组pinmux | storage-supplies-detect | PASS，检查器退出1 |

这些用例只在新输出目录的DTB副本上修改，没有改正式DTS或旧制品。实现没有其他变化，
本轮没有扩展新的PWM驱动、内核功能或M2构建入口。

## 尚未等价迁移与实板项

按主 Agent/嵌入式审计，以下项目保持未完成，详见配置采纳依据的迁移差异表：

- RK806低压/关断电压阈值、21路关断序列和专用power-off pinctrl路径。
- vendor CPU OPP/PVTM/binning及低温电压机制；目标仍采用上游OPP，不能称同一DVFS配置。
- PMIC温度阈值的原始声明、驱动实际写入和运行行为仍需分别核对。

本轮仅补齐CM5复位功能的上游表达和存储来源参数；上述缺口不会随schema或契约通过关闭。
HS400/ES、SDR104/1.8V切换、休眠全电源周期、PMIC复位与关断、风扇电气和温控运行，
均需实际设备验证。当前无设备，未进入WAITING_FLASH。

测试报告与检查器由本角色独占编辑；源码、状态、G14回填及Git提交由主 Agent负责。
