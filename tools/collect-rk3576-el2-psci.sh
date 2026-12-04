#!/usr/bin/env bash
# Read-only runtime evidence for REQ-CM5-RT618-003. No CPU hotplug or module loading.
set -euo pipefail

classify_runtime_log() {
	local boot_log="$1"
	if grep -Fq 'CPU: CPUs started in inconsistent modes' <<< "$boot_log"; then
		printf '%s\n' 'EL_ENTRY=MIXED_REPORTED'
	elif grep -Fq 'CPU: All CPU(s) started at EL2' <<< "$boot_log"; then
		printf '%s\n' 'EL_ENTRY=EL2_REPORTED'
	elif grep -Fq 'CPU: All CPU(s) started at EL1' <<< "$boot_log"; then
		printf '%s\n' 'EL_ENTRY=EL1_REPORTED'
	else
		printf '%s\n' 'EL_ENTRY=UNKNOWN (entry message absent from available boot log)'
	fi
	if grep -Eq 'psci: PSCIv[0-9]+\.[0-9]+ detected in firmware\.' <<< "$boot_log"; then
		printf '%s\n' 'PSCI_FIRMWARE=VERSION_REPORTED'
	else
		printf '%s\n' 'PSCI_FIRMWARE=UNKNOWN (firmware probe message absent)'
	fi
	if grep -Eiq 'psci:.*(conflicting|failed|denied|not supported|no cpu_on|no cpu_off|not have shut down)' <<< "$boot_log"; then
		printf '%s\n' 'PSCI_DIAGNOSTICS=REVIEW_ERRORS'
	else
		printf '%s\n' 'PSCI_DIAGNOSTICS=NO_MATCHING_ERRORS_IN_AVAILABLE_LOG'
	fi
}

read_dt_string() {
	local property="$1"
	if [[ -r "$property" ]]; then
		tr '\0' '\n' < "$property"
	else
		printf '%s\n' 'UNAVAILABLE'
	fi
}

main() {
	if [[ "${1:-}" == '--help' && $# -eq 1 ]]; then
		printf '%s\n' 'Usage: sudo bash tools/collect-rk3576-el2-psci.sh' \
			'Collects running RK3576 identity, selected config, CPU maps and boot messages to stdout.' \
			'Exit 0 means collection finished; exit 2 means wrong target or unavailable runtime log.' \
			'CPU hotplug, Jailhouse activation and firmware updates are separate tests.'
		return 0
	fi
	if (( $# != 0 )); then
		printf '%s\n' 'Unsupported argument; use --help.' >&2
		return 2
	fi
	local arch dt_root compatible kernel config_text boot_log log_source
	arch="$(uname -m)"
	if [[ "$arch" != aarch64 && "$arch" != arm64 ]]; then
		printf 'NOT-RUN: target must be RK3576 AArch64; current architecture=%s\n' "$arch" >&2
		return 2
	fi
	dt_root=/sys/firmware/devicetree/base
	[[ -d "$dt_root" ]] || dt_root=/proc/device-tree
	compatible="$(read_dt_string "$dt_root/compatible")"
	if ! grep -Fxq 'rockchip,rk3576' <<< "$compatible"; then
		printf '%s\n' 'NOT-RUN: live device tree does not identify rockchip,rk3576.' >&2
		return 2
	fi
	kernel="$(uname -r)"
	printf 'UTC=%s\nKERNEL=%s\nARCH=%s\n' "$(date -u +%FT%TZ)" "$kernel" "$arch"
	printf 'MODEL=%s\n' "$(read_dt_string "$dt_root/model")"
	printf '%s\n' '[live device tree compatible]' "$compatible" '[PSCI declaration]'
	printf 'compatible=%s\nmethod=%s\n' \
		"$(read_dt_string "$dt_root/psci/compatible")" "$(read_dt_string "$dt_root/psci/method")"
	printf '%s\n' '[CPU maps and online controls; read only]'
	local item name
	for name in possible present online offline; do
		item="/sys/devices/system/cpu/$name"
		[[ ! -r "$item" ]] || printf '%s=%s\n' "$name" "$(cat "$item")"
	done
	for item in /sys/devices/system/cpu/cpu[0-9]*/online; do
		[[ ! -r "$item" ]] || printf '%s=%s\n' "${item#/sys/devices/system/cpu/}" "$(cat "$item")"
	done
	printf '%s\n' '[selected running-kernel configuration]'
	config_text=''
	if [[ -r /proc/config.gz ]] && command -v gzip > /dev/null; then
		config_text="$(gzip -cd /proc/config.gz 2>/dev/null)" || config_text=''
	elif [[ -r "/boot/config-$kernel" ]]; then
		config_text="$(cat "/boot/config-$kernel")"
	fi
	if [[ -n "$config_text" ]]; then
		grep -E '^(# )?CONFIG_(ARM_PSCI_FW|HOTPLUG_CPU|SMP|KVM|ARM64_VHE|ARM_GIC|ARM_ARCH_TIMER|ARM_PSCI_CPUIDLE|CPU_IDLE)(=| is not set)' \
			<<< "$config_text" || true
	else
		printf '%s\n' 'KERNEL_CONFIG=UNAVAILABLE'
	fi
	if boot_log="$(dmesg --color=never 2>/dev/null)"; then
		log_source=dmesg
	elif command -v journalctl > /dev/null && boot_log="$(journalctl -k -b --no-pager -o cat 2>/dev/null)"; then
		log_source=journal-current-boot
	else
		printf '%s\n' 'BOOT_LOG=UNAVAILABLE (run with root privileges or collect serial boot log)' \
			'EL_ENTRY=UNKNOWN' 'PSCI_FIRMWARE=UNKNOWN' 'CPU_HOTPLUG_TEST=NOT-RUN'
		return 2
	fi
	printf '\nBOOT_LOG_SOURCE=%s\n' "$log_source"
	grep -Ei 'psci:|CPU:.*(EL1|EL2|inconsistent modes)|SMP:|arch_timer|GIC[ :v-]|kvm.*(HYP|VHE|EL1|EL2)' \
		<<< "$boot_log" || true
	printf '\n%s\n' '[runtime log classification]'
	classify_runtime_log "$boot_log"
	printf '%s\n' 'CPU_HOTPLUG_TEST=NOT-RUN (read-only collection)' \
		'JAILHOUSE_ACTIVATION=NOT-RUN'
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
	main "$@"
fi
