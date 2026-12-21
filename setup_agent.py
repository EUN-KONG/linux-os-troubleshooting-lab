import os
import socket
from getpass import getpass
from pathlib import Path

# 앱이 사용할 폴더를 프로젝트 안에 모읍니다.
home = Path(__file__).resolve().parent / ".agent"
upload = home / "upload_files"
keys = home / "api_keys"
logs = home / "logs"
port = 15034


def check_environment():
    # 관리자 계정으로 실행하거나 다른 프로그램과 포트를 공유하지 않도록 확인합니다.
    if os.geteuid() == 0:
        raise SystemExit("일반 사용자 계정으로 실행해 주세요.")
    with socket.socket() as sock:
        sock.bind(("0.0.0.0", port))

    # 과제에서 허용한 범위 안에서만 설정값을 사용합니다.
    memory = int(os.getenv("MEMORY_LIMIT", "256"))
    cpu = int(os.getenv("CPU_MAX_OCCUPY", "80"))
    multi = os.getenv("MULTI_THREAD_ENABLE", "false").lower()
    if not 50 <= memory <= 512:
        raise SystemExit("MEMORY_LIMIT은 50~512 사이여야 합니다.")
    if not 10 <= cpu <= 100:
        raise SystemExit("CPU_MAX_OCCUPY는 10~100 사이여야 합니다.")
    if multi not in ("true", "false", "1", "0", "yes", "no"):
        raise SystemExit("MULTI_THREAD_ENABLE 값을 확인해 주세요.")

    for folder in (upload, keys, logs):
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not os.access(logs, os.W_OK | os.X_OK):
        raise SystemExit("로그 폴더에 쓸 수 없습니다.")

    # 처음 한 번만 과제용 키를 입력받습니다. 입력 내용은 화면에 표시되지 않습니다.
    key = keys / "secret.key"
    if not key.exists():
        value = getpass("과제 설명의 secret.key 값을 입력하세요: ").strip()
        if not value:
            raise SystemExit("키가 비어 있습니다.")
        key.touch(mode=0o600, exist_ok=False)
        key.write_text(value)
    if not key.read_text().strip():
        raise SystemExit("secret.key 파일이 비어 있습니다.")

    # 이후 이 Python 프로그램에서 실행하는 앱이 설정을 물려받습니다.
    os.environ.update(AGENT_HOME=str(home), AGENT_PORT=str(port),
                      AGENT_UPLOAD_DIR=str(upload), AGENT_KEY_PATH=str(keys),
                      AGENT_LOG_DIR=str(logs), MEMORY_LIMIT=str(memory),
                      CPU_MAX_OCCUPY=str(cpu), MULTI_THREAD_ENABLE=multi)
    print(f"환경 준비 완료 | 포트 {port} | 메모리 {memory} MB | CPU {cpu}% | 멀티스레드 {multi}")


if __name__ == "__main__":
    try:
        check_environment()
    except ValueError:
        raise SystemExit("메모리와 CPU 설정은 정수로 입력해 주세요.")
    except OSError as error:
        raise SystemExit(f"포트 또는 파일 접근 오류 - {error}")
