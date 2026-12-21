# [Bug] Deadlock - 두 작업 스레드가 서로의 자원을 기다리며 멈춤

## 1. Description (현상 설명)

2026-12-21 Ubuntu 24.04에서 동시 실행을 켠 뒤 약 9초 만에 두 작업이 BLOCKED 상태에 들어갔다. 프로세스는 살아 있었지만 작업 완료 로그가 더 이상 나오지 않았다.

## 2. Evidence & Logs (증거 자료)

[실행 방법](../README.md)에 따라 MEMORY_LIMIT=512, CPU_MAX_OCCUPY=40을 유지하고 MULTI_THREAD_ENABLE만 true에서 false로 변경했다. 각 실행을 약 45초 관찰했다.

### true 설정에서 마지막으로 기록된 잠금과 대기

```text
2026-12-21 13:16:52,801 [INFO] Agent listening at port 15034
2026-12-21 13:16:59,840 [INFO] [AgentWorker][Worker-Thread-1] LOCK ACQUIRED: [Shared_Memory_A]. (Holding...)
2026-12-21 13:16:59,840 [INFO] [AgentWorker][Worker-Thread-2] LOCK ACQUIRED: [Socket_Pool_B]. (Holding...)
2026-12-21 13:17:01,853 [INFO] [AgentWorker][Worker-Thread-2] WAITING for [Shared_Memory_A]... (Status: BLOCKED)
2026-12-21 13:17:01,854 [INFO] [AgentWorker][Worker-Thread-1] WAITING for [Socket_Pool_B]... (Status: BLOCKED)
```

### 프로세스와 스레드 상태

monitor.sh 발췌에 이어 두 시점의 date, ps -ef | grep '[a]gent-leak-app$', ps -L -p 4136 -o pid,tid,pcpu,rss,time,stat,wchan 결과를 표시했다. 각 묶음의 마지막 숫자는 wc -c로 측정한 터미널 기록의 바이트 수다.

```text
시각 PID CPU(%) MEM(%) RSS(KiB) 상태 프로세스
2026-12-21 13:17:10    4136  0.2  0.1 18944 SNl+ agent-leak-app
2026-12-21 13:17:37    4136  0.0  0.1 18944 SNl+ agent-leak-app
13:17:10
leeeunb+    4135    4133  0 13:16 pts/1    00:00:00 agent-leak-app
leeeunb+    4136    4135  0 13:16 pts/1    00:00:00 agent-leak-app
    PID     TID %CPU   RSS     TIME STAT WCHAN
   4136    4136  0.2 18944 00:00:00 SNl+ futex_wait
   4136    4221  0.0 18944 00:00:00 SNl+ futex_wait
   4136    4222  0.0 18944 00:00:00 SNl+ futex_wait
2972
13:17:37
leeeunb+    4135    4133  0 13:16 pts/1    00:00:00 agent-leak-app
leeeunb+    4136    4135  0 13:16 pts/1    00:00:00 agent-leak-app
    PID     TID %CPU   RSS     TIME STAT WCHAN
   4136    4136  0.0 18944 00:00:00 SNl+ futex_wait
   4136    4221  0.0 18944 00:00:00 SNl+ futex_wait
   4136    4222  0.0 18944 00:00:00 SNl+ futex_wait
2972
```

## 3. Root Cause Analysis (원인 분석)

- Worker-Thread-1은 Shared_Memory_A를 잡고 Socket_Pool_B를 기다린다.
- Worker-Thread-2는 Socket_Pool_B를 잡고 Shared_Memory_A를 기다린다.

각 자원은 한 번에 한 작업만 쓸 수 있다(상호 배제). 두 작업은 자기 잠금을 유지한 채 상대의 자원을 요청한다(점유 대기). 상대에게서 잠금을 강제로 빼앗을 수 없으므로(비선점) 서로가 먼저 풀어야만 진행할 수 있다(순환 대기).

PID 4136과 두 작업 스레드가 모두 futex_wait에 머물렀다. 대기 중인 스레드는 CPU를 계속 쓰지 않는다. 27초 간격으로 확인한 작업 스레드의 CPU 사용률은 0.0%, 프로세스 RSS는 18,944 KiB, 터미널 기록은 2,972바이트로 같았다. 대기 상태만으로 원인을 단정할 수 없어 위의 잠금 획득 순서와 마지막 로그를 함께 확인했다.

## 4. Workaround & Verification (조치 및 검증)

변경 전(true)에는 두 작업이 서로 막혔다. 실험자가 앱을 종료하고 false로 다시 실행하자 동시 잠금 경로를 피하면서 작업 완료와 이후 진행 로그가 확인됐다. 비교 범위는 각 실행의 관찰 시간으로 한정한다.

```text
   ... MEMORY_LIMIT=512MB, CPU_MAX_OCCUPY=40%, MULTI_THREAD_ENABLE=False
2026-12-21 13:17:42,312 [INFO] [Scheduler] All tasks completed.
2026-12-21 13:18:22,074 [INFO] [MemoryWorker] Current Heap: 350MB
2026-12-21 13:18:22,975 [INFO] [CpuWorker] Current Load: 5.00%
```
