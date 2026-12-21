# linux-os-troubleshooting-lab
 Linux 환경에서 OOM, CPU 과점유, Deadlock을 관제 데이터와 시스템 도구로 분석하고, 재현·조치·검증 결과를 기술 리포트로 기록하는 실습 저장소입니다.

## 장애별 GitHub Issue 형식 보고서

| 보고서 | MEMORY_LIMIT (MB) | CPU_MAX_OCCUPY (%) | MULTI_THREAD_ENABLE | 관찰 결과 |
|---|---:|---:|---|---|
| [OOM Crash](reports/oom.md) | 50 → 100 | 40 | false | MemoryGuard 종료 결정까지 약 5초 → 11초 |
| [CPU Latency](reports/cpu.md) | 512 | 90 → 40 | false | 약 30초 후 Watchdog 종료 → 62초 관찰 중 생존 |
| [Deadlock](reports/deadlock.md) | 512 | 40 | true → false | 두 스레드의 순환 대기 → 작업 완료 후 로그 갱신 |

2026-12-21 OrbStack의 Ubuntu 24.04 amd64에서 일반 사용자로 측정했다. 보고서 시각은 한국 시간이다. 각 표의 화살표는 설정 하나만 바꾼 두 번의 실행을 뜻한다. 실제 시점과 PID는 실행마다 달라진다.

## 준비

네트워크가 격리된 Linux 실습 환경에서 진행한다. 앱은 모든 인터페이스의 15034 포트를 사용한다. Python 3, unzip, procps, util-linux가 필요하다. 저장소 루트에서 아래 명령을 실행한다. ZIP 위치는 실제 경로에 맞추고 ARM64에서는 x86을 arm64로 바꾼다.

```bash
python3 setup_agent.py
unzip -p ~/Downloads/agent-app-leak.zip agent-leak-app-x86 > .agent/agent-leak-app
chmod 700 .agent/agent-leak-app
```

첫 실행 시 과제에 지정된 테스트 키를 입력한다. setup_agent.py는 일반 계정, 포트, 폴더, 로그 쓰기 권한, 설정 범위와 키 파일을 확인한다. 키 내용은 앱 부팅 검사가 판정한다. 키, 바이너리와 원본 로그는 Git에서 제외한 .agent 폴더에 둔다.

## 재현과 관찰

첫 번째 터미널에서 아래 세 값을 표에 맞춰 실행한다. run_agent.py가 준비한 환경을 앱에 넘긴다. script는 종료 직전의 터미널 메시지도 저장한다. 매번 다른 이름을 써서 이전 기록을 보존한다.

```bash
export MEMORY_LIMIT=50 CPU_MAX_OCCUPY=40 MULTI_THREAD_ENABLE=false
script -qefc 'echo $$ > .agent/pid; exec python3 -u run_agent.py' .agent/oom-before.log
```

두 번째 터미널을 미리 열고 앱 실행 직후 아래 명령을 실행한다. 첫 PID는 실행용 부모이고 그 자식이 작업을 처리한다. monitor.sh는 두 프로세스를 1초마다 기록한다.

```bash
pid=$(cat .agent/pid)
sh monitor.sh "$pid" | tee .agent/oom-before.mon
```

CPU와 교착상태 실험에서는 추가 터미널에서 아래 명령을 사용한다. top은 q로 끝낸다.

```bash
pid=$(cat .agent/pid)
worker=$(pgrep -P "$pid" -x agent-leak-app | head -1)
# CPU 실험에서 짧은 급등을 확인한다.
top -d 0.1 -p "$worker"
# 교착상태 실험에서는 아래 두 명령을 시간 간격을 두고 반복한다.
ps -ef | grep '[a]gent-leak-app$'
ps -L -p "$worker" -o pid,tid,pcpu,rss,time,stat,wchan
```

CPU 변경 후에는 약 62초, 교착상태 비교는 각각 약 45초 관찰했다. 살아 있는 앱은 첫 터미널에서 Ctrl+C로 종료하고 다음 설정으로 다시 실행한다. 수동 종료와 앱의 보호 정책에 따른 종료는 로그로 구분한다.

## 최종 재현 확인

위 명령으로 50 MB 실험을 한 번 더 실행했다. 터미널 기록에서 종료 직전의 MemoryGuard 메시지와 최종 종료 문구를 모두 확인했다.

```text
2026-12-21 13:19:08,545 [CRITICAL] [MemoryGuard] Memory limit exceeded (50MB >= 50MB) / (Recommend Over 256MB)
2026-12-21 13:19:08,545 [CRITICAL] [MemoryGuard] Self-terminating process 5149 to prevent system instability.
>>> [SYSTEM] SELF-TERMINATED (Memory Limit Exceeded) <<<
Script done on 2026-12-21 13:19:08+09:00 [COMMAND_EXIT_CODE="137"]
```
