# GrannyOptimized on/off on the released player

| Take | Profile | Intervals | Seconds | FPS | Median ms | p95 ms | Worst ms | >33.3 ms | Tap → observed Pause, median ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A1 | off | 50 | 23.14 | 2.16 | 466.07 | 486.43 | 492.22 | 50 | 3450.4 |
| B1 | on | 53 | 23.87 | 2.22 | 452.00 | 478.11 | 485.26 | 53 | 3643.4 |
| B2 | on | 53 | 23.23 | 2.28 | 435.21 | 465.48 | 476.69 | 53 | 3694.5 |
| A2 | off | 50 | 23.70 | 2.11 | 474.26 | 500.66 | 514.28 | 50 | 3443.1 |

Throughput across both windows: off 2.13 FPS; on 2.25 FPS (+5.4% on this device). The denominator is elapsed time, not a count of meter readings.

Condition: FPS Limit (144), **not uncapped**. Android 14 software-rendered emulator; Performance Stats enabled for every take. Pause times include ADB, capture and detection. Neither temperature nor physical input-to-display latency was measured.
