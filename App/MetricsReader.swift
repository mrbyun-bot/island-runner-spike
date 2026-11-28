// 기기 전체 CPU·메모리·배터리 측정. 앱이 앞에 있을 때만 부른다(iOS 는 뒤에 있는 앱을 재워서 잴 수 없다).
//
// CPU   host_processor_info(PROCESSOR_CPU_LOAD_INFO): 코어별 누적 틱(user/system/idle/nice).
//       누적값이라 한 번으로는 사용률을 모른다. 이전 측정과의 차이로 (바쁨 틱 / 전체 틱) 을 계산한다.
//       받은 배열은 커널이 내 메모리 공간에 만들어 준 것이라 vm_deallocate 로 돌려준다.
// 메모리 host_statistics64(HOST_VM_INFO64): (활성 + 고정(wired) + 압축) 페이지 × 페이지 크기 / 실제 메모리.
//       iOS 설정 앱이 보여 주는 값과 정의가 꼭 같지는 않다(애플이 공개한 공식 정의 없음).
// 배터리 UIDevice.current.batteryLevel (0.0~1.0, 모르면 -1. 시뮬레이터는 -1). isBatteryMonitoringEnabled 필요.
//
// 공식 문서
//   https://developer.apple.com/documentation/kernel/1502854-host_processor_info
//   https://developer.apple.com/documentation/kernel/1502863-host_statistics64
//   https://developer.apple.com/documentation/uikit/uidevice/batterylevel

import Darwin
import Foundation
import UIKit

struct CPUTicks: Equatable {
    var busy: UInt64
    var total: UInt64
}

enum MetricsReader {
    /// 모든 코어 틱 합계. 실패하면 nil.
    static func cpuTicks() -> CPUTicks? {
        var cpuCount: natural_t = 0
        var info: processor_info_array_t?
        var infoCount: mach_msg_type_number_t = 0
        let kr = host_processor_info(mach_host_self(), PROCESSOR_CPU_LOAD_INFO, &cpuCount, &info, &infoCount)
        guard kr == KERN_SUCCESS, let info = info else { return nil }
        defer {
            let bytes = vm_size_t(Int(infoCount) * MemoryLayout<integer_t>.stride)
            vm_deallocate(mach_task_self_, vm_address_t(bitPattern: info), bytes)
        }
        var busy: UInt64 = 0
        var total: UInt64 = 0
        let stride = Int(CPU_STATE_MAX)
        for core in 0..<Int(cpuCount) {
            let base = core * stride
            let user = UInt64(UInt32(bitPattern: info[base + Int(CPU_STATE_USER)]))
            let system = UInt64(UInt32(bitPattern: info[base + Int(CPU_STATE_SYSTEM)]))
            let nice = UInt64(UInt32(bitPattern: info[base + Int(CPU_STATE_NICE)]))
            let idle = UInt64(UInt32(bitPattern: info[base + Int(CPU_STATE_IDLE)]))
            busy += user + system + nice
            total += user + system + nice + idle
        }
        return CPUTicks(busy: busy, total: total)
    }

    /// 두 측정 사이 CPU 사용률(0~100). 틱이 줄었거나(카운터 되감김) 차이가 0 이면 nil.
    static func cpuPercent(previous: CPUTicks, current: CPUTicks) -> Int? {
        guard current.total > previous.total, current.busy >= previous.busy else { return nil }
        let busy = Double(current.busy - previous.busy)
        let total = Double(current.total - previous.total)
        return Int((busy / total * 100).rounded()).clamped(0, 100)
    }

    /// 메모리 사용률(0~100)과 사용 바이트. 실패하면 nil.
    static func memory() -> (percent: Int, usedBytes: UInt64, totalBytes: UInt64)? {
        var stats = vm_statistics64_data_t()
        var count = mach_msg_type_number_t(MemoryLayout<vm_statistics64_data_t>.stride / MemoryLayout<integer_t>.stride)
        let kr = withUnsafeMutablePointer(to: &stats) { pointer in
            pointer.withMemoryRebound(to: integer_t.self, capacity: Int(count)) { reboundPointer in
                host_statistics64(mach_host_self(), HOST_VM_INFO64, reboundPointer, &count)
            }
        }
        guard kr == KERN_SUCCESS else { return nil }
        let pageSize = UInt64(vm_kernel_page_size)
        let pages = UInt64(stats.active_count) + UInt64(stats.wire_count) + UInt64(stats.compressor_page_count)
        let used = pages * pageSize
        let total = ProcessInfo.processInfo.physicalMemory
        guard total > 0 else { return nil }
        let percent = Int((Double(used) / Double(total) * 100).rounded()).clamped(0, 100)
        return (percent, used, total)
    }

    /// 배터리 잔량(0~100)과 충전 중 여부. 모르면 nil. 메인 스레드에서 부른다.
    @MainActor
    static func battery() -> (percent: Int?, charging: Bool) {
        let device = UIDevice.current
        if !device.isBatteryMonitoringEnabled {
            device.isBatteryMonitoringEnabled = true
        }
        let level = device.batteryLevel
        let percent: Int? = level < 0 ? nil : Int((Double(level) * 100).rounded()).clamped(0, 100)
        let charging = device.batteryState == .charging || device.batteryState == .full
        return (percent, charging)
    }
}

extension Int {
    func clamped(_ low: Int, _ high: Int) -> Int { Swift.min(Swift.max(self, low), high) }
}
