# [Bug] OOM Crash - 힙 사용량이 한도에 도달하면 MemoryGuard가 앱을 종료함

## 1. Description (현상 설명)

2026-12-21 Ubuntu 24.04에서 앱을 실행하자 힙이 25 MB씩 커졌다. 50 MB로 설정한 첫 실행은 포트 수신 시작 약 5초 후 종료됐다.

## 2. Evidence & Logs (증거 자료)

[실행 방법](../README.md)에 따라 CPU_MAX_OCCUPY=40, MULTI_THREAD_ENABLE=false로 고정하고 MEMORY_LIMIT만 50, 100 순서로 바꿔 실행했다.

아래는 monitor.sh의 ps 출력에서 작업 프로세스의 RSS가 달라진 시점과 앱 로그를 발췌한 결과다. RSS 단위는 KiB다.

```text
시각 PID CPU(%) MEM(%) RSS(KiB) 상태 프로세스
2026-12-21 13:12:54    1938  4.3  0.1 18960 SN   agent-leak-app
2026-12-21 13:12:56    1938  2.7  0.2 44564 SN   agent-leak-app
2026-12-21 13:13:00    1997  4.3  0.1 18812 SN   agent-leak-app
2026-12-21 13:13:02    1997  1.3  0.2 44416 SN   agent-leak-app
2026-12-21 13:13:05    1997  0.8  0.4 70020 SN   agent-leak-app
2026-12-21 13:13:08    1997  1.0  0.5 95624 SN   agent-leak-app
2026-12-21 13:12:53,707 [INFO] Agent listening at port 15034
2026-12-21 13:12:55,757 [INFO] [MemoryWorker] Current Heap: 25MB
2026-12-21 13:12:58,811 [INFO] [MemoryWorker] Current Heap: 50MB
2026-12-21 13:12:58,811 [CRITICAL] [MemoryGuard] Memory limit exceeded (50MB >= 50MB) / (Recommend Over 256MB)
2026-12-21 13:12:58,812 [CRITICAL] [MemoryGuard] Self-terminating process 1938 to prevent system instability.
2026-12-21 13:12:59,749 [INFO] Agent listening at port 15034
2026-12-21 13:13:01,764 [INFO] [MemoryWorker] Current Heap: 25MB
2026-12-21 13:13:04,786 [INFO] [MemoryWorker] Current Heap: 50MB
2026-12-21 13:13:07,840 [INFO] [MemoryWorker] Current Heap: 75MB
2026-12-21 13:13:10,863 [INFO] [MemoryWorker] Current Heap: 100MB
2026-12-21 13:13:10,863 [CRITICAL] [MemoryGuard] Memory limit exceeded (100MB >= 100MB) / (Recommend Over 256MB)
2026-12-21 13:13:10,863 [CRITICAL] [MemoryGuard] Self-terminating process 1997 to prevent system instability.
Bash 종료 표시 (실행 PID 1936, 1995)
Killed
이후 ps -C agent-leak-app
    PID TTY          TIME CMD
```

## 3. Root Cause Analysis (원인 분석)

힙은 프로그램이 실행 중 동적으로 확보하는 메모리다. 힙 증가와 함께 물리 메모리에 올라온 크기(RSS)도 계단식으로 늘었다. 확보한 메모리를 계속 보유하는 누수 패턴과 일치한다. 관측만으로 어느 코드에서 누수가 생겼는지는 특정할 수 없다.

이 상태가 지속되면 다른 프로세스가 쓸 메모리가 줄고 스왑 사용으로 시스템이 느려질 수 있다. 이번 종료는 앱이 자체 한도 도달과 종료 결정을 기록했으므로 MemoryGuard가 원인이다. 커널 OOM Killer 개입 증거는 없다.

## 4. Workaround & Verification (조치 및 검증)

| MEMORY_LIMIT | 수신 시작부터 종료 결정까지 | 최종 힙 |
|---|---:|---:|
| 변경 전 50 MB | 5.105초 | 50 MB |
| 변경 후 100 MB | 11.114초 | 100 MB |

한도를 높인 뒤 약 6초 더 실행됐다. 메모리 증가가 계속돼 두 번째 실행도 종료됐다.
