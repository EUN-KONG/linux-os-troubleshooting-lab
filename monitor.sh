#!/bin/sh
# 지정한 앱과 자식 프로세스를 추적합니다. RSS는 실제 사용 중인 메모리 크기입니다.
pid=${1:?사용법: sh monitor.sh PID}
echo "시각 PID CPU(%) MEM(%) RSS(KiB) 상태 프로세스"
while row=$(ps -p "$pid" --ppid "$pid" -o pid=,pcpu=,pmem=,rss=,stat=,comm=); do
    echo "$row" | sed "s|^|$(date '+%F %T') |"
    sleep 1
done
