#!/usr/bin/env python3
"""Check CM5/A7 hardware contracts in a compiled mainline 6.18 DTB.

Requires pylibfdt from the documented dt-schema environment. Expected connections
come from docs/hardware/cm5-a7-mainline618-mapping.md, not from the DTS under test.
On-module configuration follows the original CM5; carrier configuration follows
the A7 6.18 reference, as recorded in docs/cm5-a7-config-sources.md.
The checks cover static descriptions only; electrical and runtime tests are H1.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re

try:
    import libfdt
except ImportError as error:
    raise SystemExit("pylibfdt is required; use the documented dt-schema environment") from error


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Tree:
    def __init__(self, path):
        self.fdt = libfdt.Fdt(path.read_bytes())
        self.nodes = list(self.walk(0))

    def walk(self, node):
        yield node
        child = self.fdt.first_subnode(node, quiet=(libfdt.NOTFOUND,))
        while child >= 0:
            yield from self.walk(child)
            child = self.fdt.next_subnode(child, quiet=(libfdt.NOTFOUND,))

    def path(self, node):
        return self.fdt.get_path(node)

    def node(self, path):
        return self.fdt.path_offset(path)

    def has(self, node, name):
        return self.fdt.hasprop(node, name)

    def cells(self, node, name):
        return self.fdt.getprop(node, name).as_uint32_list()

    def strings(self, node, name):
        return self.fdt.getprop(node, name).as_stringlist()

    def string(self, node, name):
        return self.fdt.getprop(node, name).as_str()

    def resolve(self, phandle):
        return self.fdt.node_offset_by_phandle(phandle)

    def reference(self, node, name):
        cells = self.cells(node, name)
        require(len(cells) == 1, f"{self.path(node)}: {name} must have one phandle")
        return self.resolve(cells[0])

    def enabled(self, node):
        while node >= 0:
            if self.has(node, "status") and self.string(node, "status") not in ("ok", "okay"):
                return False
            node = self.fdt.parent_offset(node, quiet=(libfdt.NOTFOUND,))
        return True

    def compatible(self, value):
        return [node for node in self.nodes if self.has(node, "compatible")
                and value in self.strings(node, "compatible")]

    def pins(self, node):
        pins = []
        for phandle in self.cells(node, "pinctrl-0"):
            group = self.resolve(phandle)
            values = self.cells(group, "rockchip,pins")
            require(len(values) % 4 == 0, f"Malformed pinctrl group: {self.path(group)}")
            pins.extend(tuple(values[i:i + 3]) for i in range(0, len(values), 4))
        return pins

    def gpio(self, node, name):
        values = self.cells(node, name)
        require(len(values) == 3, f"{self.path(node)}: {name} must have one GPIO specifier")
        return self.path(self.resolve(values[0])), values[1], values[2]


class Checks:
    def __init__(self):
        self.results = []

    def run(self, name, callback):
        try:
            detail = callback()
        except (ValueError, IndexError, KeyError, libfdt.FdtException) as error:
            self.results.append({"check": name, "status": "FAIL", "detail": str(error)})
        else:
            self.results.append({"check": name, "status": "PASS", "detail": detail})


def check_tree(tree, suite):
    uart = "/soc/serial@2ad40000"
    sd = "/soc/mmc@2a310000"
    emmc = "/soc/mmc@2a330000"
    gpio0 = "/pinctrl/gpio@27320000"
    gpio1 = "/pinctrl/gpio@2ae10000"

    def identity():
        compatible = tree.strings(0, "compatible")
        require(compatible[:3] == ["dshanpi,dshanpi-a1-cm5-newbeepi-a7",
                                  "dshanpi,dshanpi-a1-cm5", "rockchip,rk3576"],
                f"Unexpected board compatible: {compatible}")
        return tree.string(0, "model")

    def console():
        aliases = tree.node("/aliases")
        require(tree.string(aliases, "serial0") == uart, "serial0 must select UART0, not UART2")
        stdout = tree.string(tree.node("/chosen"), "stdout-path")
        require(stdout in ("serial0:1500000n8", uart + ":1500000n8"),
                f"Unexpected stdout-path: {stdout}")
        node = tree.node(uart)
        require(tree.enabled(node), "Console UART is disabled")
        require({(0, 28, 9), (0, 29, 9)}.issubset(tree.pins(node)),
                "UART0 must use M0 GPIO0_D4/D5, mapped to CM5 CN1.55/51")
        return stdout

    def aliases():
        node = tree.node("/aliases")
        for name, path in {"mmc0": sd, "mmc1": emmc,
                           "ethernet0": "/soc/ethernet@2a220000",
                           "ethernet1": "/soc/ethernet@2a230000"}.items():
            require(tree.string(node, name) == path, f"Wrong {name} alias")
        return "SD/eMMC and GMAC numbering follows the hardware handoff"

    def pmic():
        devices = tree.compatible("rockchip,rk806")
        require(len(devices) == 1, "Expected exactly one RK806 PMIC")
        node = devices[0]
        parent = tree.fdt.parent_offset(node)
        require(tree.path(parent) == "/soc/i2c@2ac40000", "CM5 PMIC is wired to I2C1, not SPI")
        require(tree.enabled(node) and tree.cells(node, "reg") == [0x23], "RK806 must be enabled at address 0x23")
        require({(0, 10, 11), (0, 11, 11)}.issubset(tree.pins(parent)), "I2C1 must use GPIO0_B2/B3 M0")
        require(tree.path(tree.reference(node, "interrupt-parent")) == gpio0
                and tree.cells(node, "interrupts") == [6, 8], "PMIC IRQ must be GPIO0_A6, level low")
        require(tree.cells(node, "rockchip,reset-mode") == [1],
                "On-module RK806 must preserve CM5 reset function 1 using the upstream binding")
        require(not tree.has(node, "pmic-reset-func"), "Vendor pmic-reset-func must be converted to rockchip,reset-mode")
        return tree.path(node) + "; on-module CM5 reset function 1"

    def cpu_supplies():
        cpus = [node for node in tree.nodes if tree.has(node, "device_type")
                and tree.string(node, "device_type") == "cpu"]
        require(len(cpus) == 8, "Expected all eight RK3576 CPUs")
        for cpu in cpus:
            rail = tree.reference(cpu, "cpu-supply")
            require(tree.enabled(rail), f"Disabled CPU supply: {tree.path(rail)}")
            low = tree.cells(rail, "regulator-min-microvolt")[0]
            high = tree.cells(rail, "regulator-max-microvolt")[0]
            require(0 < low <= high, "Invalid CPU regulator voltage range")
            table = tree.reference(cpu, "operating-points-v2")
            for opp in tree.walk(table):
                if tree.has(opp, "opp-microvolt"):
                    require(all(low <= value <= high for value in tree.cells(opp, "opp-microvolt")),
                            f"CPU OPP outside regulator range: {tree.path(opp)}")
        return "All CPU supplies resolve and cover the described OPP voltages"

    def storage():
        for path, width in ((sd, 4), (emmc, 8)):
            node = tree.node(path)
            require(tree.enabled(node) and tree.cells(node, "bus-width") == [width], f"Invalid storage bus: {path}")
            for prop in ("vmmc-supply", "vqmmc-supply"):
                require(tree.enabled(tree.reference(node, prop)), f"Disabled {prop}: {path}")
        emmc_node = tree.node(emmc)
        require(tree.has(emmc_node, "non-removable"), "On-module eMMC must be non-removable")
        require(tree.path(tree.reference(emmc_node, "vmmc-supply")).endswith("/regulators/dcdc-reg4"),
                "CM5 eMMC VCC must directly reference BUCK4/VCC_3V3_S3")
        require(tree.path(tree.reference(emmc_node, "vqmmc-supply")).endswith("/regulators/dcdc-reg8"),
                "CM5 eMMC VCCQ/VCCIO0_1V8 must directly reference BUCK8/VCC_1V8_S3, not S0")
        require(tree.cells(emmc_node, "max-frequency") == [200000000],
                "On-module eMMC must preserve the CM5 200 MHz limit")
        for prop in ("mmc-hs400-1_8v", "mmc-hs400-enhanced-strobe", "full-pwr-cycle-in-suspend"):
            require(tree.has(emmc_node, prop), f"On-module eMMC must preserve CM5 {prop}")
        node = tree.node(sd)
        sd_pins = tree.pins(node)
        require((0, 7, 1) in sd_pins, "Native SD detect must use GPIO0_A7; Q11 inverts connector DET_H")
        require((0, 14, 1) in sd_pins, "A7 SD must preserve native GPIO0_B6 PWREN pinmux")
        vmmc = tree.reference(node, "vmmc-supply")
        require(tree.string(vmmc, "regulator-name") == "vcc_3v3_s0"
                and not any(tree.has(vmmc, name) for name in ("gpio", "gpios")),
                "A7 SD VDD must reference core vcc_3v3_s0, without an extra GPIO regulator")
        for regulator in tree.compatible("regulator-fixed"):
            for name in ("gpio", "gpios"):
                if tree.has(regulator, name):
                    controller, pin, _ = tree.gpio(regulator, name)
                    require((controller, pin) != (gpio0, 14),
                            "Native A7 SD PWREN must not also be claimed by a GPIO regulator")
        require(not tree.has(node, "cd-inverted"), "Native SD detect is low after the CM5 Q11 inverter")
        require(tree.cells(node, "max-frequency") == [200000000],
                "Carrier SD must use the A7 6.18 200 MHz limit, not the old CM5 carrier limit")
        require(tree.has(node, "sd-uhs-sdr104") and not tree.has(node, "no-1-8-v"),
                "Carrier SD must preserve A7 SDR104 and 1.8 V signaling capability")
        rail = tree.reference(node, "vqmmc-supply")
        require(tree.path(rail).endswith("/regulators/pldo-reg5"), "SD I/O must be powered by RK806 PLDO5")
        require(tree.cells(rail, "regulator-min-microvolt")[0] <= 1800000
                and tree.cells(rail, "regulator-max-microvolt")[0] >= 3300000, "SD I/O rail must cover 1.8/3.3 V")
        return "CM5 eMMC HS400/ES/full-cycle and A7 SD SDR104/native PWREN retain their 200 MHz limits"

    def ethernet(index):
        node = tree.node(f"/soc/ethernet@{0x2a220000 + index * 0x10000:x}")
        require(tree.enabled(node), f"GMAC{index} disabled")
        require(tree.string(node, "phy-mode") == "rgmii-rxid", "PHY must provide the RX delay")
        phy = tree.reference(node, "phy-handle")
        require(tree.cells(phy, "reg") == [0], "Expected PHY address 0 on its own MDIO bus")
        reset_pin, irq_pin = ((18, 22), (21, 23))[index]
        if tree.has(phy, "reset-gpios"):
            controller, pin, flags = tree.gpio(phy, "reset-gpios")
            active_low = bool(flags & 1)
        else:
            controller, pin, flags = tree.gpio(node, "snps,reset-gpio")
            active_low = bool(flags & 1) or tree.has(node, "snps,reset-active-low")
        require(controller == gpio0 and pin == reset_pin and active_low, f"Incorrect GMAC{index} PHY reset")
        require(tree.path(tree.reference(phy, "interrupt-parent")) == gpio0
                and tree.cells(phy, "interrupts") == [irq_pin, 8], f"Incorrect GMAC{index} PHY IRQ")
        return tree.path(phy) + ("; carrier connection from reference DTS" if index == 0 else "; on-module YT8521S")

    def usb():
        controller = tree.node("/soc/usb@23000000")
        require(tree.enabled(controller) and tree.string(controller, "dr_mode") == "host", "USB0 must be Host")
        port = tree.node("/soc/syscon@2602e000/usb2-phy@0/otg-port")
        require(tree.enabled(port), "USB0 USB2 PHY port is disabled")
        require(tree.has(port, "phy-supply") and not tree.has(port, "vbus-supply"),
                "Upstream inno-usb2phy binding uses phy-supply")
        vbus = tree.reference(port, "phy-supply")
        require(tree.enabled(vbus), "USB0 VBUS regulator is disabled")
        prop = "gpio" if tree.has(vbus, "gpio") else "gpios"
        ctl, pin, flags = tree.gpio(vbus, prop)
        require((ctl, pin, flags) == (gpio1, 17, 0), "USB0 VBUS enable must use GPIO1_C1, active high")
        require(tree.has(vbus, "enable-active-high"), "Fixed-regulator VBUS polarity must explicitly be active high")
        for regulator in tree.compatible("regulator-fixed"):
            if tree.enabled(regulator):
                for name in ("gpio", "gpios"):
                    if tree.has(regulator, name):
                        ctl, pin, _ = tree.gpio(regulator, name)
                        require((ctl, pin) != (gpio0, 23), "GPIO0_C7 is a PHY IRQ and cannot also switch USB power")
        pcie1 = tree.enabled(tree.node("/soc/pcie@22400000"))
        usb1 = tree.enabled(tree.node("/soc/usb@23400000"))
        require(not (pcie1 and usb1), "PCIe1 and USB1 cannot share active COMBPHY1")
        return "USB0 VBUS mapping and COMBPHY1 resource exclusion match the handoff"

    def fan():
        fans = tree.compatible("pwm-fan")
        require(len(fans) == 1 and tree.enabled(fans[0]), "The PWM fan must not be deleted or disabled")
        node = fans[0]
        values = tree.cells(node, "pwms")
        require(len(values) == 4 and values[2:] == [60000, 0], "A7 reference specifies a 60,000 ns normal PWM")
        provider = tree.resolve(values[0])
        require(tree.enabled(provider) and tree.cells(provider, "#pwm-cells") == [3], "PWM provider missing or disabled")
        require("rockchip,rk3576-pwm" in tree.strings(provider, "compatible"), "Expected PWM v4 provider, not legacy PWM")
        reg = tree.cells(provider, "reg")
        require(len(reg) == 4, "PWM provider must have a 64-bit address and size")
        address = (reg[0] << 32) | reg[1]
        require(address >= 0x2ade0000 and (address - 0x2ade0000) // 0x1000 + values[1] == 3,
                "Fan PWM must select PWM2 channel 3")
        require((4, 23, 14) in tree.pins(provider), "Fan pinmux must be GPIO4_C7, PWM2_CH3_M1 (CM5 CN1.21)")
        require(tree.cells(node, "#cooling-cells") == [2], "Fan must provide thermal cooling states")
        levels = tree.cells(node, "cooling-levels")
        require(levels == [0, 100, 125, 150, 200, 255], "Unexpected reference fan cooling levels")
        if tree.has(node, "fan-supply"):
            require(tree.enabled(tree.reference(node, "fan-supply")), "Described fan supply is disabled")
        return tree.path(provider) + "; reference waveform and supply behavior require H1 measurement"

    def thermal():
        fan_nodes = tree.compatible("pwm-fan")
        require(len(fan_nodes) == 1, "Expected one fan cooling device")
        fan_handle = tree.cells(fan_nodes[0], "phandle")[0]
        for zone_name in ("bigcore", "littlecore"):
            zone = tree.node(f"/thermal-zones/{zone_name}-thermal")
            sensor = tree.resolve(tree.cells(zone, "thermal-sensors")[0])
            require(tree.enabled(sensor), "Thermal sensor is disabled")
            trips_node = tree.node(tree.path(zone) + "/trips")
            trips = list(tree.walk(trips_node))[1:]
            require(any(tree.has(trip, "type") and tree.string(trip, "type") == "critical"
                        and tree.cells(trip, "temperature") == [115000] for trip in trips),
                    f"{zone_name}: upstream critical protection must remain")
            cooling = tree.node(tree.path(zone) + "/cooling-maps")
            fan_temperatures = set()
            passive_cpus = set()
            for mapping in list(tree.walk(cooling))[1:]:
                if not tree.has(mapping, "cooling-device"):
                    continue
                trip_values = tree.cells(mapping, "trip")
                require(len(trip_values) == 1, "Each thermal map must reference exactly one trip")
                trip = tree.resolve(trip_values[0])
                devices = tree.cells(mapping, "cooling-device")
                require(len(devices) % 3 == 0, "Malformed cooling-device specifier")
                for start in range(0, len(devices), 3):
                    target = tree.resolve(devices[start])
                    require(tree.cells(target, "#cooling-cells") == [2], "Invalid cooling provider")
                    if devices[start] == fan_handle:
                        require(tree.string(trip, "type") == "active", "Fan maps must use active thermal trips")
                        temperature = tree.cells(trip, "temperature")[0]
                        fan_temperatures.add(temperature)
                        limits = devices[start + 1:start + 3]
                        if temperature == 60000:
                            require(limits == [5, 5], "60 C CPU fan map must request the highest cooling state")
                        elif temperature == 40000:
                            require(1 <= limits[0] <= limits[1] <= 4,
                                    "40 C CPU fan map must request a running state below the maximum")
                    elif tree.string(trip, "type") == "passive":
                        passive_cpus.add(tree.path(target))
            require({40000, 60000}.issubset(fan_temperatures), f"{zone_name}: missing fan low/high maps")
            cpu_ids = range(4) if zone_name == "littlecore" else range(0x100, 0x104)
            require({f"/cpus/cpu@{number:x}" for number in cpu_ids}.issubset(passive_cpus),
                    f"{zone_name}: upstream passive cooling must retain all four CPUs")
        for name in ("package", "bigcore", "littlecore", "gpu", "npu", "ddr"):
            trips = tree.node(f"/thermal-zones/{name}-thermal/trips")
            require(any(tree.has(trip, "type") and tree.string(trip, "type") == "critical"
                        and tree.cells(trip, "temperature") == [115000] for trip in tree.walk(trips)),
                    f"{name}: upstream critical protection must remain")
        return "CPU 40/60 C fan maps, all CPU passive cooling and six upstream critical trips are present"

    for name, callback in (("board-identity", identity), ("console-uart0-m0", console),
                           ("stable-aliases", aliases), ("pmic-i2c1-m0-irq", pmic),
                           ("cpu-supply-opp-ranges", cpu_supplies), ("storage-supplies-detect", storage),
                           ("gmac0-phy-wiring", lambda: ethernet(0)),
                           ("gmac1-phy-wiring", lambda: ethernet(1)),
                           ("usb-vbus-resource-exclusion", usb), ("fan-pwm-v4", fan),
                           ("thermal-protection", thermal)):
        suite.run(name, callback)


def check_config(path):
    values = dict(re.findall(r"^(CONFIG_[A-Z0-9_]+)=(.+)$", path.read_text(), re.M))
    required = ("CONFIG_ARCH_ROCKCHIP", "CONFIG_SERIAL_8250_DW", "CONFIG_SERIAL_8250_CONSOLE",
                "CONFIG_MFD_RK8XX_I2C", "CONFIG_REGULATOR_RK808", "CONFIG_REGULATOR_FIXED_VOLTAGE",
                "CONFIG_MMC_DW_ROCKCHIP", "CONFIG_MMC_SDHCI_OF_DWCMSHC", "CONFIG_DWMAC_ROCKCHIP",
                "CONFIG_MOTORCOMM_PHY", "CONFIG_USB_DWC3", "CONFIG_PHY_ROCKCHIP_INNO_USB2",
                "CONFIG_PWM_ROCKCHIP_V4", "CONFIG_SENSORS_PWM_FAN", "CONFIG_ROCKCHIP_THERMAL",
                "CONFIG_THERMAL_OF", "CONFIG_CPU_FREQ_THERMAL")
    missing = [name for name in required if values.get(name) not in ("y", "m")]
    require(not missing, "Missing required driver/configuration support: " + ", ".join(missing))
    return "Required static driver selections enabled; module availability/initramfs remain M3/M5 checks"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtb", type=Path)
    parser.add_argument("--config", type=Path, help="Check an actual Kconfig output in addition to the DTB")
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()
    tree = Tree(args.dtb)
    suite = Checks()
    check_tree(tree, suite)
    if args.config:
        suite.run("required-driver-config", lambda: check_config(args.config))
    else:
        suite.results.append({"check": "required-driver-config", "status": "NOT_RUN",
                              "detail": "No actual Kconfig output supplied"})
    result = {"dtb": str(args.dtb), "dtb_sha256": hashlib.sha256(args.dtb.read_bytes()).hexdigest(),
              "hardware_evidence": "docs/hardware/cm5-a7-mainline618-mapping.md", "checks": suite.results,
              "configuration_sources": "docs/cm5-a7-config-sources.md",
              "runtime_and_electrical_validation": "NOT_RUN"}
    if args.config:
        result["config_sha256"] = hashlib.sha256(args.config.read_bytes()).hexdigest()
    if args.json_output:
        args.json_output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    for row in suite.results:
        print(f"[{row['status']}] {row['check']}: {row['detail']}")
    return 1 if any(row["status"] == "FAIL" for row in suite.results) else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, libfdt.FdtException) as error:
        raise SystemExit(f"DTB check failed: {error}") from error
