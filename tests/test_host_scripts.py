def test_environment_files_are_ignored_except_the_example():
    private_env = subprocess.run(["git", "check-ignore", "--quiet", ".env.production"], cwd=ROOT)
    example_env = subprocess.run(["git", "check-ignore", "--quiet", ".env.example"], cwd=ROOT)
    assert private_env.returncode == 0
    assert example_env.returncode == 1


import os
import stat
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def write_executable(path: Path, content: str) -> None:
    path.write_text(content)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


def test_host_shell_scripts_parse_with_bash():
    scripts = [
        ROOT / "scripts/backup-encrypted.sh",
        ROOT / "scripts/host-health-heartbeat.sh",
        ROOT / "scripts/host-preflight.sh",
    ]
    for script in scripts:
        result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr


def test_encrypted_backup_uploads_and_checks_off_host_copy(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    remote_dir = tmp_path / "remote"
    app_env = tmp_path / "app.env"
    app_env.write_text("CAREEROS_API_TOKEN=synthetic-test-token-value-which-is-long-enough\n")

    write_executable(bin_dir / "docker", "#!/bin/sh\nprintf 'synthetic sqlite snapshot'\n")
    write_executable(bin_dir / "age", "#!/bin/sh\ncat\n")
    write_executable(
        bin_dir / "rclone",
        "#!/bin/sh\n"
        "if [ \"$1\" = copyto ]; then\n"
        "  mkdir -p \"$RCLONE_TEST_REMOTE\"\n"
        "  cp \"$2\" \"$RCLONE_TEST_REMOTE/$(basename \"$3\")\"\n"
        "elif [ \"$1\" = lsjson ] && [ \"$2\" = --stat ]; then\n"
        "  test -s \"$RCLONE_TEST_REMOTE/$(basename \"$3\")\"\n"
        "else exit 2; fi\n",
    )
    write_executable(bin_dir / "curl", "#!/bin/sh\nexit 0\n")

    env = os.environ.copy()
    env.update(
        {
            "PATH": f"{bin_dir}:{env['PATH']}",
            "AGE_RECIPIENT": "age1syntheticrecipient",
            "CAREEROS_BACKUP_DIR": str(tmp_path / "staging"),
            "CAREEROS_BACKUP_REMOTE": "test-remote:careeros",
            "CAREEROS_BACKUP_HEARTBEAT_URL": "https://monitor.invalid/secret-test-key",
            "CAREEROS_APP_ENV_FILE": str(app_env),
            "RCLONE_TEST_REMOTE": str(remote_dir),
        }
    )
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/backup-encrypted.sh")],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    local_backups = list((tmp_path / "staging").glob("careeros-*.sqlite.gz.age"))
    remote_backups = list(remote_dir.glob("careeros-*.sqlite.gz.age"))
    assert len(local_backups) == len(remote_backups) == 1
    assert local_backups[0].read_bytes() == remote_backups[0].read_bytes()
    assert stat.S_IMODE(local_backups[0].stat().st_mode) == 0o600
    assert "secret-test-key" not in result.stdout + result.stderr


def test_backup_refuses_to_run_without_off_host_destination(tmp_path):
    env = os.environ.copy()
    env.update(
        {
            "AGE_RECIPIENT": "age1syntheticrecipient",
            "CAREEROS_BACKUP_DIR": str(tmp_path / "staging"),
            "CAREEROS_BACKUP_HEARTBEAT_URL": "https://monitor.invalid/key",
            "CAREEROS_APP_ENV_FILE": str(tmp_path / "app.env"),
            "PATH": env["PATH"],
        }
    )
    (tmp_path / "app.env").write_text("CAREEROS_API_TOKEN=synthetic-test-token-value-which-is-long-enough\n")

    result = subprocess.run(
        ["bash", str(ROOT / "scripts/backup-encrypted.sh")],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "CAREEROS_BACKUP_REMOTE" in result.stderr


def test_health_heartbeat_checks_services_and_disk_before_ping(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    call_log = tmp_path / "curl-calls.log"
    write_executable(
        bin_dir / "curl",
        "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$CURL_CALL_LOG\"\nexit 0\n",
    )
    env = os.environ.copy()
    env.update(
        {
            "PATH": f"{bin_dir}:{env['PATH']}",
            "CURL_CALL_LOG": str(call_log),
            "CAREEROS_HEALTH_HEARTBEAT_URL": "https://monitor.invalid/synthetic-secret",
            "CAREEROS_DISK_WARN_PERCENT": "85",
        }
    )

    write_executable(
        bin_dir / "df",
        """#!/bin/sh
printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\\n'
printf '/dev/root 1000 400 600 40%% /\\n/dev/root 1000 400 600 40%% /var/backups/careeros\\n'
""",
    )
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/host-health-heartbeat.sh")],
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    calls = call_log.read_text()
    assert "127.0.0.1:18000/health" in calls
    assert "127.0.0.1:8501/_stcore/health" in calls
    assert "synthetic-secret" in calls

    call_log.unlink()
    write_executable(
        bin_dir / "df",
        """#!/bin/sh
printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\\n'
printf '/dev/root 1000 950 50 95%% /\\n/dev/root 1000 950 50 95%% /var/backups/careeros\\n'
""",
    )
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/host-health-heartbeat.sh")],
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "disk" in result.stderr.lower()
    assert "synthetic-secret" not in call_log.read_text()
