import os

from setup_agent import check_environment, home

# 준비한 환경을 그대로 사용하고, 같은 PID로 실습 앱을 실행합니다.
try:
    check_environment()
    os.execv(home / "agent-leak-app", ["agent-leak-app"])
except ValueError:
    raise SystemExit("메모리와 CPU 설정은 정수로 입력해 주세요.")
except OSError as error:
    raise SystemExit(f"실행 환경을 확인해 주세요 - {error}")
