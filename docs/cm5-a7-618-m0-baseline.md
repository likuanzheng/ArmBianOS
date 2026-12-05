# CM5/A7 Linux 6.18 的 M0 输入冻结

日期：2026-12-04。需求：`REQ-CM5-RT618-009`。
候选：`CM5-A7-618-PREHW-01`。M0 保存后续 M1–M6 使用的输入，基础板级移植从 M1 开始。

## 冻结结果

| 输入 | 固定身份 | 核对结果 |
| --- | --- | --- |
| 自有 Linux | `likuanzheng/linux-6.18`，6.18.66，`2c7bb1d0212c23234a9f85123eb7a36eecc76776` | origin 开发分支引用可查询；本地工作树干净 |
| A7 vendor 实现 | 本地提交 `22418c43e45cb040990a98d1cc40324053b7499e` | 三个源码文件独立提交；底板选择和路径检查通过 |
| EL2/PSCI 采集工具 | 本地提交 `61be4261d6d059e702c08b4f8abccd246a1a44e9` | 语法与六类日志软件测试通过 |
| U-Boot | `radxa/u-boot`，`39cd993e5d6296635438e84f4576b3a9bf76f86e`，Makefile 2017.09 | 官方来源分支仍指向此提交；补丁/导入输入已登记 |
| rkbin | `armbian/rkbin`，`98f106532c684c1741c10d027566bfd3662a4698` | 远端引用可查询；所用固件和主机工具与提交字节相同 |
| 编译器 | 系统 `aarch64-linux-gnu-gcc` 11.4.0，binutils 2.38 | 实际选择路径、Debian 包版本和二进制哈希已记录；AArch64 编译探针通过 |
| 候选 Debian revision | `25.11.0-trunk+rt618.prehw.1` | 语法合法，高于当前本地包版本 `25.11.0-trunk` 与 `25.11.0-trunk+a7.1` |
| BTF 策略 | 保留启用，`KERNEL_BTF=yes` | 当前约 18 GiB 可用内存高于框架 6451 MiB 门槛；M3 构建前复查 |

机器可读输入保存为
[cm5-a7-618-m0-input-lock-2026-12-04.json](evidence/cm5-a7-618-m0-input-lock-2026-12-04.json)。
清单含 89 个源码/补丁/配置文件摘要、4 份原始参考输入、19 个主机软件包身份、
9 个工具二进制摘要，以及旧镜像和 11 个 a7.1 DEB 的身份与哈希。

在本仓库根目录核对冻结的源码和不可变参考文件：

```bash
python3 - <<'PY'
from pathlib import Path
import gzip
import hashlib
import json

lock = json.loads(Path('docs/evidence/cm5-a7-618-m0-input-lock-2026-12-04.json').read_text())
for item in lock['source_file_manifest']:
    assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
for item in lock['immutable_reference_files']:
    data = Path(item['repository_file']).read_bytes()
    assert hashlib.sha256(data).hexdigest() == item['stored_sha256'], item['repository_file']
    raw = gzip.decompress(data) if item['storage'] == 'gzip' else data
    assert hashlib.sha256(raw).hexdigest() == item['source_sha256'], item['source_name']
print('PASS M0 source and reference identities')
PY
```

M1 之后修改被列出的源码时，以上检查会报告相对 M0 的差异；历史冻结从相应 Git 提交
恢复核对，新的候选另建清单。

首版仍采用自有内核固定基线＋ArmBianOS 正式板级输入。内核开发分支保持
`work/cm5-a7-618`；ArmBianOS 的后续实现分支为 `bsp/cm5-a7-mainline618`。
本轮提交保存到本地，远端 push 和异机备份状态单独记录。

## 引导链和缓存差异

| 内容 | 路径/选择 | SHA-256 |
| --- | --- | --- |
| DDR v1.09 | `rk35/rk3576_ddr_lp4_2112MHz_lp5_2736MHz_v1.09.bin` | `79bdf7eb259274eec83ea2f6330214b0c0035255bc5563746871f6f8ce7cf089` |
| BL31 v1.20 | `rk35/rk3576_bl31_v1.20.elf` | `34f875f6cc4fd2a633e08dcbe9f4f031ddf95a1bf6d5eaeb7621ac750d997cac` |
| BL32 v1.06 | `rk35/rk3576_bl32_v1.06.bin` | `4f2fb58a31041d25e2a69e80e546128b56619a050aff29ac87311831a6e3cb87` |

三份文件由上述 rkbin 提交取得；本仓库保存身份和哈希，从固定来源恢复。
`/usr/local/bin/loaderimage`、`trust_merger` 与该 rkbin 来源的工具字节一致。

U-Boot 使用 `legacy/u-boot-radxa-rk35xx` 补丁层、CM5 board 子目录和受保护的原 A1
defconfig。临时 `.config` Hook 选择 CM5 control DT，并将早期 Linux DTB 路径指向 A7。
缓存中 `tools/rkcommon.c` 的修改、CM5 DTS、25 个 DT 和 30 个 defconfig 均已对照正式
补丁/导入输入重放或比较通过，未发现需要另行保存的缓存私改。

Git 缓存的通用 origin 名称与实际来源 URL 可能不同。恢复时使用本清单的 URL/commit，
并核对源码内容；不以缓存显示的 origin 名称判断产品来源。

当前 vendor 配置仍使用移动的 BOOTBRANCH，rkbin 扩展仅提供 branch 变量。
**M2 必须让新 mainline618 路线实际消费已冻结的 U-Boot/rkbin commit**，再导出最终有效
配置。设置 `RKBIN_GIT_BRANCH` 为普通分支名仍会移动；需在 CM5 专属 Hook 或明确的
source-ref 支持中按精确提交获取。M0 清单定义输入契约，mainline618 尚待 M2 实现。

系统工具链的实际选择由 `SKIP_EXTERNAL_TOOLCHAINS=yes` 返回 `/usr/bin`；旧配置中的
GCC 范围字符串在此路径不参与外部工具链选择。所选 Linux 源码的 GCC 最低版本为
8.1.0、binutils 为 2.30.0，当前版本满足此项静态检查；完整内核/headers 构建在 M3。
工具链由主机包管理器安装，Git 保存包身份和摘要，系统更新后按清单重建或重新冻结。

## Git 跟踪边界与处理结果

| 对象 | 当前边界 | M0 处理 |
| --- | --- | --- |
| 原 A7 board/DTS/DTSI | 原先修改或未跟踪 | 已审查、复测并本地提交，原 A1 保护路径保持原样 |
| 采集工具与既有文档/证据 | 原先含未提交文件 | 分开保存工具与文档证据，本轮不留下构建依赖的未提交源码 |
| 工作区参考 DTS/PDF | 位于仓库外，原先没有 Git 历史 | 不可变副本纳入 [docs/reference](reference/README.md)，原始哈希与字节核对通过 |
| 根目录工作跟踪表 | 工作区根没有 Git 仓库 | 维护源转为 [docs/work-plan-status.md](work-plan-status.md)，根目录保留链接重定位后的同步副本 |
| 工作区 docs 阅读副本 | 仓库外派生副本 | 从仓库文档恢复，原始内容以维护源为准 |
| `userpatches/` | 被 `.gitignore` 忽略 | 当前仅两个模板文件，逐字节匹配已跟踪模板；候选专属改动必须进入正式配置/Hook |
| `cache/`、`.tmp/` | 被 Git 忽略 | 依据锁定来源重建；缓存修改先检查是否对应正式补丁，不在此维护唯一代码 |
| `output/` 中镜像、DEB、日志 | 被 Git 忽略 | 单独保存原产物和 M0 归档，清单记录大小/哈希；源码 checkout 不包含这些字节 |
| `.git/config`、代理、身份、凭据 | 本机状态 | 凭据/代理不提交，复现只使用明确的 remote URL、refspec 和非敏感配置要求 |
| 主机包与 `/usr/local/bin` 工具 | 系统状态，不属于源码树 | 记录版本/哈希及上游来源，跨机重新安装后比对 |

**Git 不保存本机环境、仓库外副本和被忽略的制品。** 源码、必要资料、输入清单及状态
维护源已放入可版本管理路径；镜像/DEB/日志需独立于 Git 保留。当前归档位于同一磁盘，
异机备份尚未执行，本地 Git 提交也尚未推送远端。

## 保留的旧候选与恢复

旧镜像为 `Armbian-unofficial_25.11.0-trunk+a7.1_Dshanpi-a1-cm5_noble_vendor_6.1.115_newbeepi-a7.img`，
大小 3,909,091,328 字节。M0 重算 SHA-256 为
`c0e2f93bb1b561e82c26d5009904e55a7abc8b7480252cc6b4eb77b68bc870a9`，与历史记录一致。
构建 UUID 为 `5b555c8f-f17b-4c8d-b8ae-5d98cb252bf9`，实板启动仍为 NOT-RUN。

归档目录为 `output/baselines/CM5-A7-618-PREHW-01/m0/`，其中 `artifacts/` 保存旧镜像、
校验文件、完整构建日志和 11 个精确 a7.1 DEB 的独立文件副本，逐字节比较通过。
2026-12-05 复核时尚无 Git bundle 或仓库源码归档；此前将这两项写为已保存属于超前记录。
本轮已补齐 ArmBianOS Git bundle、ArmBianOS/Linux 源码 tar 和原始复核脚本/结果归档。
bundle 的独立 bare clone、引用及对象连接检查通过，两份 tar 的跟踪清单和 gzip 完整性通过。
新增文件的精确提交、大小和哈希见[收尾清单](evidence/cm5-a7-618-m0-closeout-2026-12-05.json)，
历史输入锁保持原样。可恢复输入提交为 `921e83205eadf1bc9bb58e991f49ff7c8417bd68`。

在复制或恢复该目录后，先在目录内核对随附 SHA-256；恢复源码时同时检查所用内核、
ArmBianOS、引导链和包版本。原 A7 DTB 此轮重编的 SHA-256 为
`b29ff5df2a7ac18437596353e369d5465532bac63641d3315c74f63fde03c3e7`，50 行 DTC 告警
与 vendor 诊断记录分开保存，编译结果与旧产物一致。实板回退介质的可启动性在 H1 验收。

## M0 验收和下一步

| 检查 | 结果 |
| --- | --- |
| A7 实现审查、carrier 分支与临时 U-Boot Hook、无效参数拒绝 | PASS |
| A7 DTB 重编与历史哈希对照、采集器六类日志测试 | PASS |
| U-Boot 缓存差异来源重放、rkbin 固件字节对照、远端来源查询 | PASS |
| revision 合法性/递增、系统工具身份、AArch64 编译探针 | PASS |
| 原始参考输入保留、旧镜像/DEB/日志核对与归档 | PASS |
| 6.18 板级移植、内核/headers/镜像构建、实板测试 | NOT-RUN，分别属于 M1–M6/H1 |

M1 从已冻结的实际 6.18.66 基线上核对串口、PMIC/存储和 PWM/风扇/热保护，
不沿用删减风扇后的结构诊断 DTB 作为候选。M2 接入精确来源与独立包/补丁空间。
后续更新本轮输入时建立新锁定记录和 revision，保留当前历史。
