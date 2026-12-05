# CM5/A7 原始参考资料

需求 `REQ-CM5-RT618-009`。M0 将工作区 `docs/sch/` 中用于移植的输入保存到维护仓库。
文件作为不可变参考保留，板级适配放在 `patch/kernel/` 或对应正式源码中。

| 仓库文件 | 原始文件 | 原始 SHA-256 |
| --- | --- | --- |
| `newbeepi-a7/linux-6.18-reference.dts` | `6.18内核rk3576-newbeepi-a7.dts` | `0fcc860f03d3017ab31596839d0a7e47ebc120e5226855ef25d5e2f65dad3978` |
| `newbeepi-a7/linux-6.1-reference.dts.gz` | `6.1内核rk3576-newbeepi-a7.dts` | `5628165658767afa68fba7cc1af88196797e8159daba50300191f582264b4cee` |
| `cm5/cm5-schematic.pdf` | `DShanPi-CM5原理图.pdf` | `5207e2d92887658c6b813e96cd271209887850d5a5f807613ba0efd157f64236` |
| `cm5/cm5-datasheet.pdf` | `RP-008180-DS-7-cm5-datasheet.pdf` | `80070fefd8db6e8abc6e146c8b7b5fb318ba129cc1e28826936d547fde79c863` |

2026-12-05 识别：cm5-datasheet.pdf 的内容属于 Raspberry Pi Compute Module 5，不能作为
DShanPi/RK3576 核心板电气规格。DShanPi 电路依据使用 cm5-schematic.pdf；树莓派资料仅作为
连接器编号及兼容目标的参考，不能据此推断 DShanPi 电源、接口电平或芯片实现。

6.1 DTS 使用固定 mtime 的 gzip 保存原始字节，包括原文件的空白；解压后的哈希如上。
6.18 DTS 和两份 PDF 与原文件逐字节相同。未导入 Windows Zone.Identifier 元数据。
参考 DTS 带原始 SPDX/Copyright，PDF 保留原样；来源为用户提供的本地资料，未核实
原作者配套提交与实板测试。6.18 参考的 NPU include 仍缺失，按既定范围不实现 NPU。

从仓库根读取 6.1 参考：

```bash
gzip -cd docs/reference/newbeepi-a7/linux-6.1-reference.dts.gz
```

正式板级修改采用目标 6.18 源码和 binding；本目录不参与 DTS 自动导入或镜像安装。
