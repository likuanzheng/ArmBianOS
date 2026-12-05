---
record_id: CR-2026-12-05-mainline618-board-port
date: 2026-12-05
repository: armbianos
requirements:
  - REQ-CM5-RT618-010
---
# CM5/A7 的 Linux 6.18 板级移植

## 需求与范围

完成 M0 后接续 M1，为固定 Linux 6.18.66 的 CM5/NewBeePi A7 建立设备树和基础外设输入。
目标含串口、供电、SD/eMMC、双有线网络、必要 USB 以及风扇和热保护。
NPU/AI、多媒体、无线、PCIe 扩展和实时/隔离功能不进入本轮实现。
M2 构建路线、完整内核/headers DEB、镜像与实板验证后续按里程碑执行。

## 业务逻辑

从 M0 收尾提交 `df2ab82e1` 创建 `bsp/cm5-a7-mainline618`。硬件角色依据 CM5 图纸与
A7 参考 DTS 建立电路映射；嵌入式角色在 CM5 6.18 专属补丁层移植核心板和底板描述，
匹配目标驱动和 binding；测试角色从正式输入独立重放，检查 DTB、属性与 schema。
正式源码与验证证据分别保存，保留不可变参考资料和历史输入锁。

核心板与底板 DTS 分层保留 UART0、I2C1/RK806、eMMC BUCK4/8 的 S3 电源、板载
GMAC1/YT8521S，以及参考的板外 GMAC0、SD、USB0 Host 与 PWM 风扇。SD 的 Q11 反相
采用原生低有效检测；PWREN GPIO 与 native pinctrl 不重复占用。CPU 的 active fan maps
与原 SoC passive/critical 保护并存。新 PWM v4 连续输出驱动使用固定 vendor 的寄存器依据，
独立于 v1–v3，补齐 binding/SoC 节点及板 compatible；M2 后续消费本层 DT 导入元数据。

## 流程

```mermaid
flowchart TD
    A[M0 提交 归档和门禁完成] --> B[创建独立实现分支]
    B --> C[硬件映射与目标驱动核对]
    C --> D[移植供电 基础外设与温控]
    D --> E{CPP DTC 属性和绑定检查通过}
    E -->|否| F[核对电路和驱动 修复正式输入后重试]
    F --> D
    E -->|是| G[独立重放 编译与回归]
    G --> H{必要驱动和语义配套}
    H -->|否| F
    H -->|是| I[保存源码和证据 交接 M2]
```

## 安全与失败分支

硬件冲突以图纸、实际控制器及绑定核对，参考 DTS 未经实物证实的连接明确标注。
缺少 PWM 等必要驱动时落实最小可追溯输入，不删除风扇后宣告完成。
原 A1 四路径、CM5 vendor 层及原始参考字节保持原样；修改仅进入 CM5 6.18 专属输入。
源码/补丁或检查失败时保留日志，修复后从干净目标重放；缺少电路或驱动证据的项目保持未完成。
当前没有硬件，不宣称启动、外设电气或热保护实测通过；不进行烧录、push 或公开发行。
专属层的 .gitattributes 只排除 *.patch 容器中合法上下文的空行/空格加 tab 误报；
应用后的 C/DTS/YAML 仍独立执行空白检查，不能以容器格式豁免放松真实源码。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| baseline | M0 的身份、源码归档和门禁 | PASS | 输入 `921e83205`、收尾 `df2ab82e1`，见 M0 补充清单 |
| hardware-review | CM5 图纸和 A7 参考连接映射 | PASS | [硬件矩阵](../hardware/cm5-a7-mainline618-mapping.md)核对 PMIC、串口、S3 eMMC、YT8521S、SD 反相及 PWM 引出；A7 外部电路仍明确待测 |
| build/schema | 两个补丁独立重放、CPP/DTC、目标 DTB/schema 与驱动匹配 | PASS | 独立 run-02 的 DTB 与开发结果一致：175216 字节，SHA-256 `47ca468b639ab61b303cb6cb2b38ef0c1605932174c50cc5953a014a9e7c99c8`；12 组属性/配置契约、dt-doc、全量/定向 schema 通过，无 schema 诊断；仅 5 条基线已存在的 GPIO DTC 告警 |
| compile | `make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- ... W=1` 编译新旧 PWM、pwm-fan 与 rockchip_thermal 四对象 | PASS | 独立测试所需配置契约和对象交叉编译通过，编译 stderr 为空；不代表完整 Image/modules/DEB 已构建 |
| style-review | 固定内核 checkpatch 对新 PWM 补丁检查 | FAIL | 退出码 1，0 errors/4 warnings：提交描述行宽、MAINTAINERS 核对、驱动与 binding 补丁拆分提示；本地移植保留此结果，不宣称上游风格验收通过 |
| negative | 错误板型、disabled fan、丢 critical、eMMC S0、GPIO 冲突及缺驱动配置的拒绝检查 | PASS | 上游 Sige5 作为错误板型被拒绝；五项定向失败输入均被对应检查项拒绝，正确 DTB 字节保持不变；eMMC 检查已收紧为直接 S3 引用 |
| static | 政策、source gate、G14、hygiene 与空白 | PASS | 暂存正式输入后 source gate、14 份 G14、Git index hygiene 和 cached whitespace 全部退出 0；原 A1 四路径一致，应用后源码空白由独立测试通过 |
| build/hardware | 完整内核/headers/镜像及实板功能 | NOT-RUN | 本轮 M1 不交付完整镜像，当前无设备 |

## 未完成项

M1 软件验收已完成，实现提交为 `fd68764f98aaad538839ff97295a4cd6b4a5e30d`。
硬件矩阵、[独立测试报告](../testing/cm5-a7-mainline618-validation.md)与小型证据随证据提交保存。
[机器摘要](../evidence/cm5-a7-618-m1-validation-2026-12-05.json)关联实现提交、全部七份输入和制品哈希，
并记录原始脚本/日志/schema/DTB/配置/四对象的142文件归档，归档内输入清单及哈希复核通过。
PWM 首版只支持连续输出，时钟在驱动生命周期常开，非默认固件时钟/运行模式会拒绝接管；
解绑或 probe 失败不能保证风扇持续输出。细节见[移植说明](../cm5-a7-mainline618-port.md)。
M1 软件验收后按 M2 接入构建，M3–M6 和 H1 分别完成包、镜像及实板验证。

## 交付影响

新增 CM5/A7 6.18 的板级输入和报告，原 A1 和既有 vendor 运行路径不受此任务修改。
没有新 DEB、APT 或 Release，DTB 软件检查与真实硬件结果分别记录。
