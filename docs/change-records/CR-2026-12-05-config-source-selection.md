---
record_id: CR-2026-12-05-config-source-selection
date: 2026-12-05
repository: armbianos
requirements:
  - REQ-CM5-RT618-011
---
# 按器件位置采纳 CM5 与 A7 配置

## 需求与范围

用户确定：器件在核心板上使用 CM5 原版配置，不在核心板上使用 A7 DTS 配置。
本轮将原则写入可接续文档，复核已完成 M1，并修正 eMMC/SD 的来源偏离。
适用于 CM5/A7 6.18 专属层，不开始 M2 构建路线、完整镜像或实板操作。

## 业务逻辑

按核心板原理图确定器件所在地。核心板 PMIC/eMMC/GMAC1 等采用 CM5 原版物理参数，
底板 SD/GMAC0/USB/风扇等采用 A7 目标 6.18 DTS，6.1 DTS 用于交叉核对。
目标内核的 binding 差异通过等价属性表达处理，来源和功能范围分别记录。
纠正此前保守降速：eMMC恢复HS400/ES/full-cycle；SD恢复200MHz/SDR104/native PWREN，
移除与原生PWREN重复的GPIO regulator定义。原理图确认的eMMC S3供电补全继续保留。

## 流程

```mermaid
flowchart TD
    A[用户确定按器件位置采纳配置] --> B[原理图核对核心板器件]
    B --> C{器件位于核心板}
    C -->|是| D[采用 CM5 原版参数]
    C -->|否| E[采用 A7 目标版本 DTS]
    D --> F[转换6.18 binding并核对跨板约束]
    E --> F
    F --> G{独立编译 schema与语义检查通过}
    G -->|否| H[保存现场 核对来源和驱动后修正]
    H --> F
    G -->|是| I[保存新输入和证据 同步状态与交接]
```

## 安全与失败分支

原CM5 common包含旧底板外设，逐器件判定，不整份继承。核心板固定电压、复用和电源约束
在跨板接口中保持；发生真实连接冲突时记录具体信号与恢复步骤。
移植保留旧原A1/vendor及历史M1输入/证据，新的设备树内容生成新摘要与验证结果。
编译或绑定/语义验证失败时修复对应输入并重试，不把软件检查或速率声明当作实板能力。
无设备时不烧录，不执行远端写入、APT/Release或完整镜像构建。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| baseline | 政策和CM5 source gate | PASS | 变更前退出0，原A1四保护路径一致 |
| source-review | CM5原版common/PMIC、A7两份参考及当前M1对照 | PASS | GMAC1原版参数一致，eMMC/SD保守策略需对齐；详见配置来源说明 |
| build/schema | 新DTB独立重放、CPP/DTC、全量schema与配置归属核对 | PASS | 新run-01的12契约、binding、fullschema通过，无schema诊断；DTB174955字节，SHA-256 `9093d78e770d122a2f96e735121f88ff5a8f2d847b4eb0808370b2f689112f2f`；仅同上游5条GPIO告警 |
| rejection | eMMC退回HS200、PMIC旧属性、SD速率/电压/nativePWREN错误来源 | PASS | 五个错误输入均被对应来源契约拒绝；原始新DTB保持不变 |
| static | G14、hygiene及Git空白/源码隔离检查 | PASS | 源码提交前source、15份G14、Git index hygiene及cached空白检查均退出0，原A1保护路径一致 |
| hardware | HS400、SDR104与底板外设运行 | NOT-RUN | 当前无设备，H1分别验证 |

## 未完成项

eMMC/SD与PMIC复位模式的来源纠正及独立验证已完成，实现 `3715d9279`。
新[测试报告](../testing/cm5-a7-config-source-validation.md)与
[证据摘要](../evidence/cm5-a7-config-source-validation-2026-12-06.json)记录全部七份输入、DTB和原始证据归档。
复核已确认21路regulator范围/斜率/休眠值与CM5原版一致，GMAC1原版参数一致；
PMIC低压阈值/关断序列、关断pinctrl路径及CPU PVTM/OPP的运行行为尚未等价迁移。
这些真实差异详见[配置来源](../cm5-a7-config-sources.md)，保持未完成，后续按原版依据继续处理。
M2–M6和H1继续分别执行，最高速率、启动和电气兼容性未随配置采纳完成。

## 交付影响

增加配置采纳依据，修改CM5专属6.18设备树和匹配验证；原版A1/vendor与公共政策不改。
没有新可安装DEB或镜像，本轮不覆盖历史制品、锁定文件或验证结果。
