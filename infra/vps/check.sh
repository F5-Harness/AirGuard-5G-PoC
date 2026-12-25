#!/usr/bin/env bash
# Kiểm tra VPS AirGuard đã được khóa cửa như infra/vps/cloud-init.yaml. Chỉ đọc, không sửa gì.
#
# Chạy:  sudo bash infra/vps/check.sh                  (chỉ cho phép cổng 22/tcp)
#        sudo bash infra/vps/check.sh 80/tcp 443/tcp   (giai đoạn demo staging: thêm 80, 443)
# Thoát mã 0 khi không có FAIL, 1 khi có FAIL, 2 khi chạy sai cách.
set -uo pipefail
# Output của ufw, sudo... đổi theo ngôn ngữ máy; script đọc bản tiếng Anh.
export LC_ALL=C

allowed_ports=("22/tcp" "$@")
fails=0
warns=0

pass() { printf 'PASS  %s\n' "$1"; }
fail() {
  printf 'FAIL  %s\n      -> %s\n' "$1" "$2"
  fails=$((fails + 1))
}
warn() {
  printf 'WARN  %s\n      -> %s\n' "$1" "$2"
  warns=$((warns + 1))
}
is_allowed() {
  local p
  for p in "${allowed_ports[@]}"; do
    [ "$p" = "$1" ] && return 0
  done
  return 1
}

if [ "$(id -u)" -ne 0 ]; then
  echo "Cần quyền root để đọc cấu hình sshd và tường lửa: sudo bash $0" >&2
  exit 2
fi

echo "== SSH (cấu hình sshd đang dùng thật, đã gộp mọi file) =="
if sshd_cfg=$(sshd -T 2>&1); then
  # sshd -T in mỗi giá trị trên một dòng. Tùy chọn như AllowUsers cộng dồn qua mọi file,
  # nên gom hết các dòng: "allowusers devops" và "allowusers alice" thành "alice devops".
  check_sshd() {
    local got
    got=$(awk -v k="$1" '$1 == k { print $2 }' <<<"$sshd_cfg" | sort -u | paste -sd' ' -)
    if [ "$got" = "$2" ]; then
      pass "sshd $1 = $2"
    else
      fail "sshd $1 = $2 (đang là '${got:-trống}')" \
        "xem /etc/ssh/sshd_config.d/: file có số nhỏ hơn thắng; sửa xong chạy sudo sshd -t"
    fi
  }
  check_sshd permitrootlogin no
  check_sshd passwordauthentication no
  check_sshd kbdinteractiveauthentication no
  check_sshd allowusers devops
else
  fail "sshd -T đọc được cấu hình" \
    "lỗi: ${sshd_cfg%%$'\n'*}. Nếu báo thiếu /run/sshd: sudo install -d -m 0755 /run/sshd"
fi
# sshd -T ở trên không áp các khối Match (chỉ áp khi có -C user=...,addr=...).
if grep -rqsE '^[[:space:]]*Match[[:space:]]' /etc/ssh/sshd_config /etc/ssh/sshd_config.d/; then
  warn "sshd_config không có khối Match" \
    "PASS ở trên chưa tính khối Match; kiểm thêm: sudo sshd -T -C user=<tên>,host=x,addr=<IP>"
else
  pass "sshd_config không có khối Match"
fi

keys=/home/devops/.ssh/authorized_keys
if [ -s "$keys" ] && [ "$(stat -c '%U %a' "$keys")" = "devops 600" ] &&
  [ "$(stat -c '%U %a' /home/devops/.ssh)" = "devops 700" ]; then
  pass "devops có khóa SSH, quyền file 600, thư mục .ssh 700"
else
  fail "devops có khóa SSH với quyền đúng" \
    "cần $keys không rỗng, chủ devops, quyền 600; thư mục .ssh quyền 700"
fi

echo "== Tường lửa =="
if ufw_out=$(ufw status verbose 2>&1) && grep -q '^Status: active' <<<"$ufw_out"; then
  pass "ufw đang bật"
  if grep -q 'Default: deny (incoming)' <<<"$ufw_out"; then
    pass "ufw chặn mọi kết nối vào theo mặc định"
  else
    fail "ufw chặn kết nối vào theo mặc định" "sudo ufw default deny incoming"
  fi
  # Chỉ luật cho kết nối đi vào (ALLOW/LIMIT IN, ALLOW FWD) mới là mở cổng; DENY, REJECT và
  # luật OUT thì không. Cột To bỏ hậu tố " (v6)" và " on <card mạng>" để IPv4 và IPv6 gộp một dòng.
  ssh_rule=0
  while read -r rule; do
    [ "$rule" = "22/tcp" ] && ssh_rule=1
    if is_allowed "$rule"; then
      pass "ufw mở $rule (được phép)"
    else
      fail "ufw mở $rule (không có trong danh sách: ${allowed_ports[*]})" \
        "xem sudo ufw status numbered, xóa bằng sudo ufw delete <số>"
    fi
  done < <(awk '
    /^--/ { f = 1; next }
    f && match($0, / +(ALLOW|LIMIT|DENY|REJECT)( (IN|OUT|FWD))? /) {
      action = substr($0, RSTART, RLENGTH)
      gsub(/^ +| +$/, "", action)
      if (action !~ /^(ALLOW|LIMIT)( (IN|FWD))?$/) next
      to = substr($0, 1, RSTART - 1)
      gsub(/ \(v6\)/, "", to)
      sub(/ on .*/, "", to)
      print to
    }' <<<"$ufw_out" | sort -u)
  if [ "$ssh_rule" -eq 0 ]; then
    fail "ufw có luật mở 22/tcp" "lần SSH sau sẽ bị chặn: sudo ufw limit 22/tcp (làm từ phiên SSH đang mở)"
  fi
else
  fail "ufw đang bật" "sudo ufw limit 22/tcp && sudo ufw --force enable (mở 22 trước khi bật)"
fi

echo "== Cổng TCP đang nghe ngoài localhost =="
listeners=$(ss -H -tlnp 2>/dev/null) || listeners=""
if [ -z "$listeners" ]; then
  warn "đọc được danh sách cổng" "ss -tlnp không trả về gì"
fi
while read -r _ _ _ local _ proc; do
  [ -n "${local:-}" ] || continue
  addr=${local%:*}
  port=${local##*:}
  case "$addr" in
    127.* | "[::1]" | *%lo) continue ;;
  esac
  if is_allowed "$port/tcp"; then
    pass "cổng $port/tcp đang nghe ($addr)"
  else
    fail "cổng $port/tcp đang nghe ở $addr: ${proc:-không rõ tiến trình}" \
      "dừng dịch vụ đó, hoặc cho nó nghe ở 127.0.0.1. Docker mở cổng bỏ qua ufw: README mục Docker"
  fi
done <<<"$listeners"

echo "== fail2ban =="
if systemctl is-active --quiet fail2ban; then
  pass "fail2ban đang chạy"
  if fail2ban-client status sshd >/dev/null 2>&1; then
    pass "fail2ban có jail sshd"
  else
    fail "fail2ban có jail sshd" "xem /etc/fail2ban/jail.local và sudo journalctl -u fail2ban"
  fi
else
  fail "fail2ban đang chạy" "sudo systemctl enable --now fail2ban; lỗi: sudo journalctl -u fail2ban"
fi

echo "== Tự cài bản vá =="
UU=0
eval "$(apt-config shell UU APT::Periodic::Unattended-Upgrade 2>/dev/null)"
if [ "${UU:-0}" = "1" ]; then
  pass "APT::Periodic::Unattended-Upgrade = 1"
else
  fail "APT::Periodic::Unattended-Upgrade = 1" "xem /etc/apt/apt.conf.d/20auto-upgrades"
fi
# Hai timer này tải danh sách gói và cài bản vá. unattended-upgrades.service chỉ chạy lúc tắt
# máy, nên không dùng để kiểm. systemctl is-enabled A B trả 0 khi một trong hai bật: kiểm từng cái.
for timer in apt-daily.timer apt-daily-upgrade.timer; do
  if systemctl is-enabled --quiet "$timer" 2>/dev/null && systemctl is-active --quiet "$timer"; then
    pass "$timer đang bật"
  else
    fail "$timer đang bật" "sudo systemctl unmask $timer; sudo systemctl enable --now $timer"
  fi
done
if [ -f /var/run/reboot-required ]; then
  warn "không cần khởi động lại" "đã cài bản vá cần reboot: sudo reboot (tránh lúc đang đo hay demo)"
else
  pass "không cần khởi động lại"
fi

echo "== Tài khoản =="
if ! id devops >/dev/null 2>&1; then
  fail "có user devops" "máy chưa chạy cloud-init.yaml, hoặc cloud-init lỗi: sudo cloud-init status --long"
else
  if grep -qw sudo <<<"$(id -nG devops)"; then
    pass "devops thuộc nhóm sudo"
  else
    fail "devops thuộc nhóm sudo" "sudo usermod -aG sudo devops"
  fi
  # passwd -S: trường 2 là P khi đã có mật khẩu dùng được, L khi bị khóa, NP khi trống.
  pw_state=$(passwd -S devops | awk '{ print $2 }')
  # sudo -l -U gộp mọi nguồn (/etc/sudoers, sudoers.d, luật theo nhóm %sudo, alias).
  sudo_rules=$(sudo -l -U devops 2>&1)
  if grep -q 'NOPASSWD' <<<"$sudo_rules"; then
    warn "sudo của devops cần mật khẩu" "còn NOPASSWD: làm README bước 1.4 (đặt mật khẩu rồi bỏ NOPASSWD)"
  elif [ "$pw_state" = "P" ]; then
    pass "sudo của devops cần mật khẩu"
  else
    fail "devops dùng được sudo" \
      "đã bỏ NOPASSWD nhưng devops chưa có mật khẩu: vào Console web của nhà cung cấp, README mục Sự cố"
  fi
fi
if id ubuntu >/dev/null 2>&1; then
  warn "không còn user ubuntu mặc định" "SSH đã chặn user này (AllowUsers devops); xóa được: sudo deluser --remove-home ubuntu"
fi
if [ -n "$(swapon --show=NAME --noheadings 2>/dev/null)" ]; then
  pass "có swap"
else
  warn "có swap" "build Docker hay frontend có thể hết RAM; xem mục swap trong cloud-init.yaml"
fi

echo
echo "Tổng: $fails FAIL, $warns WARN"
[ "$fails" -eq 0 ]
