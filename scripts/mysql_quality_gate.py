"""Run the opt-in MySQL integration test against an isolated Docker service."""

from __future__ import annotations

import os
import subprocess
import sys

COMPOSE_FILE = "compose.mysql.yml"
MYSQL_ENV = {
    "RUN_MYSQL_TESTS": "true",
    "MYSQL_HOST": "127.0.0.1",
    "MYSQL_PORT": "3307",
    "MYSQL_USER": "chatbot",
    "MYSQL_PASSWORD": "chatbot_test_password",
    "MYSQL_DATABASE": "langchain_chat_test",
}


def run(*args: str, env: dict[str, str] | None = None) -> None:
    subprocess.run(args, check=True, env=env)


def main() -> int:
    try:
        run("docker", "compose", "-f", COMPOSE_FILE, "up", "-d", "--wait")
        test_env = os.environ.copy()
        test_env.update(MYSQL_ENV)
        run(
            sys.executable,
            "-m",
            "pytest",
            "tests/test_storage.py",
            "-q",
            env=test_env,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"MySQL integration gate failed: {exc}", file=sys.stderr)
        return 1
    finally:
        try:
            run("docker", "compose", "-f", COMPOSE_FILE, "down", "-v")
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
