"""Kiểm cách ``infra/vps/check.sh`` đọc output của lệnh hệ thống.

check.sh chạy thật trên VPS Ubuntu 24.04 với quyền root. Ở đây mỗi lệnh nó gọi (sshd, ufw, ss,
systemctl, sudo...) được thay bằng một script in output mẫu theo định dạng của Ubuntu 24.04, và
các đường dẫn tuyệt đối được chuyển vào ``tmp_path``. Test chỉ kiểm logic đọc output, không kiểm
một máy thật. Cần ``bash``: Linux có sẵn, Windows dùng Git Bash.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

CHECK_SH = Path(__file__).resolve().parents[1] / "infra" / "vps" / "check.sh"
# Đường dẫn tuyệt đối trong check.sh được chuyển vào thư mục tạm của test.
REWRITTEN_PATHS = ("/home/devops", "/etc/ssh", "/var/run")

SSHD_T = (
    "permitrootlogin no\n"
    "passwordauthentication no\n"
    "kbdinteractiveauthentication no\n"
    "allowusers devops\n"
)
UFW_STATUS = (
    "Status: active\n"
    "Logging: on (low)\n"
    "Default: deny (incoming), allow (outgoing), deny (routed)\n"
    "New profiles: skip\n"
)
UFW_TABLE = (
    "\nTo                         Action      From\n--                         ------      ----\n"
)


def ufw_rule(to: str, action: str, source: str, comment: str = "") -> str:
    """Một dòng luật như ``ufw status verbose`` in: cột To rộng 27, cột Action rộng 12."""
    line = f"{to:<27}{action:<12}{source}"
    return f"{line:<54}{comment}".rstrip() + "\n"


UFW_SSH = ufw_rule("22/tcp", "LIMIT IN", "Anywhere", "# SSH") + ufw_rule(
    "22/tcp (v6)", "LIMIT IN", "Anywhere (v6)", "# SSH"
)
SS = (
    "LISTEN 0      4096   127.0.0.53%lo:53        0.0.0.0:*    "
    'users:(("systemd-resolve",pid=500,fd=15))\n'
    "LISTEN 0      4096         0.0.0.0:22        0.0.0.0:*    "
    'users:(("sshd",pid=900,fd=3),("systemd",pid=1,fd=60))\n'
    "LISTEN 0      4096            [::]:22           [::]:*    "
    'users:(("sshd",pid=900,fd=4),("systemd",pid=1,fd=61))\n'
)
SUDO_L = (
    "Matching Defaults entries for devops on airguard-vps:\n"
    "    env_reset, mail_badpass, use_pty\n"
    "\n"
    "User devops may run the following commands on airguard-vps:\n"
    "    (ALL : ALL) ALL\n"
)

# Lệnh giả: đọc output mẫu từ thư mục $FAKE, hoặc trả lời theo biến môi trường của từng test.
STUBS = {
    "id": (
        'case "$*" in\n'
        '  "-u") echo 0 ;;\n'
        '  "devops") echo "uid=1001(devops) gid=1001(devops) groups=1001(devops),27(sudo)" ;;\n'
        '  "-nG devops") echo "devops sudo" ;;\n'
        "  *) exit 1 ;;\n"
        "esac"
    ),
    "sshd": 'cat "$FAKE/sshd_T"',
    "ufw": 'cat "$FAKE/ufw"',
    "ss": 'cat "$FAKE/ss"',
    "sudo": 'cat "$FAKE/sudo_l"',
    "systemctl": (
        'unit="${*: -1}"\ncase " ${DISABLED_UNITS:-} " in *" $unit "*) exit 3 ;; esac\nexit 0'
    ),
    "fail2ban-client": "exit 0",
    "apt-config": "echo \"UU='1'\"",
    "passwd": 'echo "devops ${PW_STATE:-P} 12/26/2026 0 99999 7 -1"',
    "stat": 'case "$*" in *authorized_keys) echo "devops 600" ;; *) echo "devops 700" ;; esac',
    "swapon": "echo /swapfile",
}


class FakeVps:
    """check.sh đã đổi đường dẫn, cùng lệnh giả và output mẫu của một máy đã khóa cửa đúng."""

    def __init__(self, tmp_path: Path, bash: str) -> None:
        self.bash = bash
        self.root = tmp_path / "root"
        self.fake_dir = tmp_path / "fake"
        self.bin_dir = tmp_path / "bin"
        for d in (self.root / "home/devops/.ssh", self.root / "etc/ssh/sshd_config.d"):
            d.mkdir(parents=True)
        for d in (self.root / "var/run", self.fake_dir, self.bin_dir):
            d.mkdir(parents=True, exist_ok=True)
        self._write(self.root / "home/devops/.ssh/authorized_keys", "ssh-ed25519 AAAA airguard\n")
        self._write(self.root / "etc/ssh/sshd_config", "Include /etc/ssh/sshd_config.d/*.conf\n")

        script = CHECK_SH.read_text(encoding="utf-8")
        for path in REWRITTEN_PATHS:
            script = script.replace(path, self.root.as_posix() + path)
        self.script = tmp_path / "check.sh"
        self._write(self.script, script)

        for name, body in STUBS.items():
            stub = self.bin_dir / name
            self._write(stub, f"#!/usr/bin/env bash\n{body}\n")
            stub.chmod(0o755)
        self.fake("sshd_T", SSHD_T)
        self.fake("ufw", UFW_STATUS + UFW_TABLE + UFW_SSH)
        self.fake("ss", SS)
        self.fake("sudo_l", SUDO_L)

    @staticmethod
    def _write(path: Path, text: str) -> None:
        path.write_text(text, encoding="utf-8", newline="\n")  # bash không đọc được CRLF

    def fake(self, name: str, text: str) -> None:
        self._write(self.fake_dir / name, text)

    def etc_ssh(self, relpath: str, text: str) -> None:
        self._write(self.root / "etc/ssh" / relpath, text)

    def run(self, *ports: str, **env: str) -> subprocess.CompletedProcess[str]:
        full_env = {
            **os.environ,
            "PATH": f"{self.bin_dir}{os.pathsep}{os.environ['PATH']}",
            "FAKE": self.fake_dir.as_posix(),
            **env,
        }
        return subprocess.run(
            [self.bash, str(self.script), *ports],
            env=full_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
            check=False,
        )


@pytest.fixture
def vps(tmp_path) -> FakeVps:
    bash = shutil.which("bash")
    if bash is None:
        pytest.fail("cần bash để chạy check.sh: Linux có sẵn, Windows cài Git for Windows")
    return FakeVps(tmp_path, bash)


def test_hardened_machine_has_no_fail_or_warn(vps):
    result = vps.run()

    assert "Tổng: 0 FAIL, 0 WARN" in result.stdout, result.stdout + result.stderr
    assert result.returncode == 0


def test_any_extra_allowed_ssh_user_fails(vps):
    # AllowUsers cộng dồn qua mọi file cấu hình; sshd -T in mỗi giá trị một dòng.
    vps.fake("sshd_T", SSHD_T + "allowusers alice\n")

    result = vps.run()

    assert "FAIL  sshd allowusers = devops (đang là 'alice devops')" in result.stdout
    assert result.returncode == 1


def test_ufw_without_ssh_rule_fails(vps):
    vps.fake("ufw", UFW_STATUS)

    result = vps.run()

    assert "FAIL  ufw có luật mở 22/tcp" in result.stdout
    assert result.returncode == 1


def test_ufw_deny_and_outgoing_rules_do_not_count_as_open_ports(vps):
    vps.fake(
        "ufw",
        UFW_STATUS
        + UFW_TABLE
        + UFW_SSH
        + ufw_rule("23/tcp", "DENY IN", "Anywhere")
        + ufw_rule("53", "ALLOW OUT", "Anywhere"),
    )

    result = vps.run()

    assert "ufw mở 23/tcp" not in result.stdout
    assert "ufw mở 53" not in result.stdout
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("ports", "expected_line", "code"),
    [
        ((), "FAIL  ufw mở 8501/tcp", 1),
        (("8501/tcp",), "PASS  ufw mở 8501/tcp (được phép)", 0),
    ],
)
def test_ufw_allow_in_rule_is_an_open_port(vps, ports, expected_line, code):
    vps.fake(
        "ufw",
        UFW_STATUS
        + UFW_TABLE
        + UFW_SSH
        + ufw_rule("8501/tcp", "ALLOW IN", "Anywhere")
        + ufw_rule("8501/tcp (v6)", "ALLOW IN", "Anywhere (v6)"),
    )

    result = vps.run(*ports)

    assert expected_line in result.stdout
    assert result.returncode == code, result.stdout


def test_nopasswd_from_any_sudoers_rule_warns(vps):
    # Ví dụ: "%sudo ALL=(ALL) NOPASSWD:ALL" trong /etc/sudoers, không có tên devops ở đầu dòng.
    vps.fake("sudo_l", SUDO_L + "    (ALL) NOPASSWD: ALL\n")

    result = vps.run()

    assert "WARN  sudo của devops cần mật khẩu" in result.stdout


@pytest.mark.parametrize("timer", ["apt-daily.timer", "apt-daily-upgrade.timer"])
def test_disabled_apt_timer_fails(vps, timer):
    result = vps.run(DISABLED_UNITS=timer)

    assert f"FAIL  {timer} đang bật" in result.stdout
    assert result.returncode == 1


def test_match_block_in_sshd_config_warns(vps):
    # sshd -T không có -C bỏ qua khối Match, nên PASS ở trên có thể không đúng cho mọi user.
    vps.etc_ssh("sshd_config.d/60-git.conf", "Match User git\n    PasswordAuthentication yes\n")

    result = vps.run()

    assert "WARN  sshd_config không có khối Match" in result.stdout


def test_public_listener_outside_allowlist_fails(vps):
    vps.fake(
        "ss",
        SS + "LISTEN 0      4096         0.0.0.0:8501      0.0.0.0:*    "
        'users:(("docker-proxy",pid=1200,fd=4))\n',
    )

    result = vps.run()

    assert "FAIL  cổng 8501/tcp đang nghe ở 0.0.0.0" in result.stdout
    assert result.returncode == 1
