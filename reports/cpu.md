# [Bug] CPU Latency - CPU 부하 급상승 직후 Watchdog이 SIGTERM으로 종료

## 1. Description (현상 설명)

2026-12-21 Ubuntu 24.04에서 CPU_MAX_OCCUPY=90으로 실행했다. 수신 시작 약 30초 후 작업 프로세스(PID 3098)의 CPU 사용률이 급등하고 앱이 종료됐다.

## 2. Evidence & Logs (증거 자료)

[실행 방법](../README.md)에 따라 MEMORY_LIMIT=512, MULTI_THREAD_ENABLE=false로 고정하고 CPU_MAX_OCCUPY를 90에서 40으로 바꿔 재실행했다.

monitor.sh의 ps 출력과 같은 PID를 추적한 top -b -d 0.1 -p 3098의 연속 표본 발췌. 사용자 이름은 생략했다.

```text
시각 PID CPU(%) MEM(%) RSS(KiB) 상태 프로세스
2026-12-21 13:15:38    3097  0.2  0.0  2256 Ss+  agent-leak-app
2026-12-21 13:15:38    3098  0.9  0.1 19040 RN+  agent-leak-app
time PID %CPU system_idle
13:15:38 3098 0.0 100.0
13:15:38 3098 60.0 91.7
변경 전
2026-12-21 13:15:07,951 [INFO] Agent listening at port 15034
2026-12-21 13:15:09,963 [INFO] [CpuWorker] Started. Maximum CPU Limit: 90%
2026-12-21 13:15:09,963 [INFO] [CpuWorker] Current Load: 5.00%
2026-12-21 13:15:34,913 [INFO] [CpuWorker] Current Load: 42.76%
2026-12-21 13:15:38,031 [INFO] [CpuWorker] Current Load: 51.51%
2026-12-21 13:15:38,132 [CRITICAL] [CpuWorker] CPU Threshold Violated! (51.51%).
>>> [SYSTEM] WATCHDOG: INITIATING EMERGENCY ABORT (SIGTERM) <<<
Script done on 2026-12-21 13:15:38+09:00 [COMMAND_EXIT_CODE="143"]
변경 후
2026-12-21 13:15:39,313 [INFO] Agent listening at port 15034
2026-12-21 13:15:42,451 [INFO] [CpuWorker] Started. Maximum CPU Limit: 40%
2026-12-21 13:16:37,585 [INFO] [CpuWorker] Cooldown complete (5.00%). Resuming load increase...
2026-12-21 13:16:41,710 [INFO] [CpuWorker] Current Load: 7.58%
```

## 3. Root Cause Analysis (원인 분석)

top에서 PID 3098의 사용률은 0%에서 60%로 뛰었지만 가상 CPU 5개 전체의 유휴율은 91.7%였다. 특정 프로세스의 짧은 급등이다. ps는 실행 이후 평균(0.9%)을 보여 주므로 짧은 변화를 확인하기 어렵다. 한 작업이 계속 CPU를 점유하면 같은 CPU를 기다리는 다른 작업의 응답이 늦어질 수 있다. 이 실험에서 서비스 응답 시간은 직접 측정하지 않았다.

앱이 기록한 내부 부하 51.51%에서 임계치 위반과 Watchdog의 SIGTERM 전송이 이어졌다. 종료 코드 143도 SIGTERM(15)에 부합한다. CPU_MAX_OCCUPY는 작업 부하의 상한이며 90%에 도달하기 전에 보호 정책이 작동했다. 앱의 내부 부하 값과 OS 측정값은 구분해야 한다.

## 4. Workaround & Verification (조치 및 검증)

변경 전(90%)에는 수신 시작 30.181초 만에 Watchdog이 종료를 지시했다. 변경 후(40%)에는 부하를 낮추고 다시 작업하는 로그가 이어졌다. 약 62초까지 Watchdog 종료 없이 살아 있어 실험자가 관측을 끝냈다.
