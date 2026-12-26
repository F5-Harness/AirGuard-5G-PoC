# VPS của AirGuard

VPS là máy chuẩn để đo thời gian xử lý mỗi CPI (#6, #72). Số đo trên laptop dao động vì máy còn chạy việc khác; trên VPS có CPU riêng, mọi người đo cùng một chỗ. VPS cũng là nơi DevOps học vận hành Linux.

VPS **không** chạy code của PR. Lint, test và smoke của PR vẫn chạy trên runner GitHub. Monte Carlo (#5) cũng chạy trên runner GitHub: miễn phí cho repo public và chạy song song được nhiều job.

| File | Dùng để |
|---|---|
| [cloud-init.yaml](cloud-init.yaml) | Dán vào ô "User data" khi tạo máy. Máy tự tạo user `devops`, khóa SSH, bật tường lửa, fail2ban, tự vá |
| [check.sh](check.sh) | Kiểm máy đã khóa cửa đúng chưa. Chỉ đọc, in PASS/FAIL từng mục. Cách nó đọc output có test: `tests/test_infra_vps_check.py` |
| `python -m airguard.eval.bench` | Đo thời gian từng bước của một CPI, in bảng để dán vào issue |

## Vì sao VPS chưa gắn runner GitHub

Repo public: ai cũng mở được PR. Nếu VPS là runner tự host (self-hosted runner), một PR có thể sửa workflow để chạy code của họ trên VPS. GitHub viết: *"self-hosted runners should almost never be used for public repositories"* ([Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)). Tổ chức đang dùng gói Free nên không giới hạn được workflow nào dùng runner. Cách nối VPS với GitHub (giai đoạn 3) sẽ chốt sau, trong một issue riêng.

## Gói cần thuê

| Thông số | Chọn | Ghi chú |
|---|---|---|
| CPU | 4 vCPU **dedicated** | Tên gói thường có "Dedicated", "CPU-Optimized" hoặc "CCX". Gói "shared" dùng chung CPU với khách khác, số đo dao động, không dùng làm máy chuẩn |
| RAM, ổ đĩa | 8 GB, ít nhất 50 GB SSD | |
| Hệ điều hành | Ubuntu 24.04 LTS | `cloud-init.yaml` và `check.sh` viết theo gói của 24.04 (OpenSSH 9.6, sudo, fail2ban 1.0). Số đo phụ thuộc CPU và OpenBLAS trong NumPy do uv cài, không phụ thuộc bản Ubuntu. Runner `ubuntu-latest` của CI hiện là 26.04: muốn dùng 26.04 thì phải kiểm lại hai file trên |
| Vùng | Singapore | Gần Việt Nam, SSH ít trễ |
| Tính tiền | Theo giờ, có snapshot | Xóa máy là ngừng tính tiền. **Tắt máy thường vẫn bị tính tiền** |
| Console web | VNC hoặc serial console | Dùng khi SSH hỏng. Loại console chạy SSH trong trình duyệt bị chính cấu hình khóa cửa chặn, không cứu được máy |
| User data | Có ô "User data" hoặc "Cloud-init" khi tạo máy | Không có thì không dùng được `cloud-init.yaml` |

Trước khi tạo máy: đặt cảnh báo chi tiêu (billing alert) trong tài khoản nhà cung cấp.

## Giai đoạn 0: tạo khóa SSH trên máy bạn

Khóa SSH gồm hai file: khóa riêng (giữ trên máy bạn, không gửi ai) và khóa công khai `.pub` (dán lên nhà cung cấp). Trên Windows dùng PowerShell, trên macOS và Linux dùng Terminal:

```bash
ssh-keygen -t ed25519 -C "airguard-vps" -f ~/.ssh/airguard_vps
```

- Đặt passphrase khi được hỏi: mất laptop thì người khác vẫn không dùng được khóa.
- `-C "airguard-vps"` thay phần ghi chú mặc định (tên máy, có khi là email) để khóa công khai không lộ thông tin cá nhân.

Thêm vào file `~/.ssh/config` (tạo file nếu chưa có), thay `<IP>` sau khi có máy:

```
Host airguard
    HostName <IP>
    User devops
    IdentityFile ~/.ssh/airguard_vps
    IdentitiesOnly yes
```

Từ đó chỉ cần gõ `ssh airguard`.

## Giai đoạn 1: tạo máy và khóa cửa (khoảng 1–2 giờ)

**Luật an toàn:** khi sửa SSH hay sudo, luôn giữ một phiên SSH đang mở và thử bằng phiên thứ hai. Lỡ cấu hình sai thì vẫn còn phiên cũ để sửa.

1. **Tạo máy.** Chọn gói ở trên, Ubuntu 24.04, vùng Singapore. Ở phần xác thực chọn **SSH key**, dán nội dung `~/.ssh/airguard_vps.pub`. Không chọn mật khẩu: `cloud-init.yaml` tắt đăng nhập SSH bằng mật khẩu ngay từ đầu. Mở phần "Advanced" hoặc "User data", dán toàn bộ [cloud-init.yaml](cloud-init.yaml) (bản trên `dev`: <https://raw.githubusercontent.com/F5-Harness/Si-Cong-Nong-Thuong-Binh/dev/infra/vps/cloud-init.yaml>).
2. **Chờ cloud-init chạy xong** rồi mới đăng nhập `ssh airguard`. Máy cài hết bản vá trước, rồi mới chép khóa cho `devops`, nên có thể mất 5–15 phút. Đăng nhập sớm sẽ bị `Permission denied (publickey)`. Muốn theo dõi: mở Console web, hoặc đăng nhập bằng user nhà cung cấp tạo (`ssh -i ~/.ssh/airguard_vps root@<IP>`, có nơi là `ubuntu@<IP>`), chạy `cloud-init status --wait`. Lần đầu SSH hỏi có tin máy này không: gõ `yes`.
3. **Xem kết quả cloud-init:** `cloud-init status --long` phải ra `status: done`. Ra `error` thì đọc `sudo less /var/log/cloud-init-output.log`; nếu đăng nhập thấy dòng "CẢNH BÁO" thì SSH chưa được khóa cửa (xem mục Sự cố).
4. **Đặt mật khẩu cho sudo.** cloud-init cho `devops` dùng sudo không cần mật khẩu để dựng máy. Bỏ quyền đó, để người lấy được khóa SSH vẫn chưa thành root:
   ```bash
   sudo passwd devops && sudo sed -i '/^devops /d' /etc/sudoers.d/90-cloud-init-users
   sudo visudo -c          # phải báo "parsed OK"
   sudo -k && sudo true    # phải hỏi mật khẩu vừa đặt
   ```
   Lưu mật khẩu vào trình quản lý mật khẩu. Không ghi vào repo, issue hay chat nhóm.
5. **Lấy repo và chạy kiểm tra:**
   ```bash
   git clone https://github.com/F5-Harness/Si-Cong-Nong-Thuong-Binh.git ~/airguard
   cd ~/airguard && git switch dev
   sudo bash infra/vps/check.sh
   ```
   Mỗi dòng FAIL có dòng `->` ngay dưới, chỉ cách sửa.
6. **Thử bị từ chối**, từ máy bạn:
   ```bash
   ssh -i ~/.ssh/airguard_vps root@<IP>                                  # phải: Permission denied
   ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password devops@<IP>   # phải: Permission denied (publickey)
   ```
7. **Dọn lối vào thừa.** SSH đã chặn root và user `ubuntu`, nhưng khóa của họ vẫn nằm trên máy. Bỏ đi để chỉ còn một lối vào:
   ```bash
   sudo rm -f /root/.ssh/authorized_keys
   id ubuntu && sudo deluser --remove-home ubuntu     # chỉ khi có user ubuntu
   ```
8. **Chụp snapshot** tên `giai-doan-1` trên trang nhà cung cấp.

**Xong khi:** `check.sh` báo `0 FAIL` (WARN cần reboot thì reboot rồi chạy lại; sau bước 7 không còn WARN user `ubuntu`) và hai lệnh ở bước 6 đều bị từ chối. Ghi kết quả vào #85.

## Giai đoạn 2: cài công cụ và đo thử (khoảng 1 giờ)

1. **Cài uv.** Đọc script trước khi chạy, vì đây là code tải từ mạng chạy trên máy mình:
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh -o /tmp/uv-install.sh
   less /tmp/uv-install.sh
   sh /tmp/uv-install.sh && source ~/.local/bin/env
   ```
2. **Cài môi trường và chạy kiểm tra như CI:**
   ```bash
   cd ~/airguard && git pull --ff-only
   uv sync --locked --all-groups
   make check            # lint, test, S1–S4 seed 7; phải thoát mã 0
   ```
3. **Đo thời gian mỗi CPI.** Cố định 1 luồng BLAS để số đo không phụ thuộc số nhân đang rảnh:
   ```bash
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
     uv run python -m airguard.eval.bench --scenario S1 --seed 7 --repeats 15 \
     --json "results/bench-$(date +%Y%m%d-%H%M).json"
   ```
   Lệnh in một bảng Markdown: dán nguyên bảng vào #72. Bảng đã ghi máy, kịch bản, seed, commit và số lần chạy. Cột CV là độ dao động: càng nhỏ máy càng ổn định.
4. **Kiểm máy có ổn định không:** chạy lại bước 3 thêm 2 lần, mỗi lần cách nhau ít nhất 10 phút. Ngưỡng đề xuất: CV của mỗi bước ≤ 5% và median giữa 3 lần lệch nhau ≤ 5%. Không đạt thì gói đó không dùng làm máy chuẩn được: ghi vào #85 và đổi gói.

**Xong khi:** `make check` thoát mã 0 và #72 có bảng đo đầu tiên từ VPS.

### So hai nhà cung cấp bằng số đo (tùy chọn)

Tính tiền theo giờ nên thử vài giờ chỉ tốn ít tiền. Tạo một máy ở mỗi nhà cung cấp, làm bước 1–3 của giai đoạn 1 và cả giai đoạn 2. Lần đầu tạo máy ở một nhà cung cấp, đọc `/var/log/cloud-init-output.log` để chắc runcmd chạy hết, không lỗi. Giữ máy có CV thấp và median thấp hơn, **xóa** máy còn lại.

## Vận hành hằng ngày

- Cập nhật code trước khi đo: `cd ~/airguard && git pull --ff-only`.
- Chạy `sudo bash infra/vps/check.sh` sau mỗi lần đổi cấu hình máy.
- `check.sh` báo cần reboot: `sudo reboot` vào lúc không đo, không demo.
- Chụp snapshot trước mỗi thay đổi lớn. Không sửa máy trong 2 ngày trước buổi bảo vệ.
- Giai đoạn 1–2 không cần token nào: repo public nên clone không cần đăng nhập. Không để token GitHub trên máy.
- Không dùng nữa thì **xóa** máy (sau khi đã lưu snapshot cần giữ).

### Docker và tường lửa

Docker tự thêm luật tường lửa riêng. Chạy `docker run -p 8501:8501 ...` là cổng 8501 mở ra Internet dù `ufw` chặn. Vì vậy **không chạy `make docker` trên VPS** (lệnh đó dùng `-p 8501:8501`). Khi chạy container, chỉ mở trên localhost rồi xem qua đường hầm SSH:

```bash
docker run -p 127.0.0.1:8501:8501 airguard-poc     # trên VPS
ssh -L 8501:localhost:8501 airguard                # trên máy bạn, rồi mở http://localhost:8501
```

`check.sh` báo FAIL nếu có cổng nào ngoài 22 đang nghe trên địa chỉ public.

## Sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `Permission denied (publickey)` khi `ssh airguard` ngay sau khi tạo máy | cloud-init chưa chép khóa cho `devops`. Chờ, rồi thử lại (bước 2). Đừng thử liên tục: mở 6 kết nối trong 30 giây là `ufw` tạm chặn IP |
| `Permission denied (publickey)` khi cloud-init đã xong | `ssh -v airguard` xem SSH đang thử khóa nào. Khóa dán lúc tạo máy phải khớp `~/.ssh/airguard_vps.pub` |
| Đăng nhập thấy dòng "CẢNH BÁO: devops chưa có khóa SSH" | cloud-init không tìm thấy khóa. Đăng nhập bằng user nhà cung cấp tạo (root hoặc ubuntu), xem `/var/log/cloud-init-output.log`. Máy mới chưa có gì: xóa và tạo lại nhanh hơn sửa |
| `WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED` sau khi tạo lại máy cùng IP | Máy mới có khóa máy mới: `ssh-keygen -R <IP>` rồi SSH lại |
| Không vào được nữa (SSH hỏng, quên mật khẩu sudo) | Dùng Console web của nhà cung cấp (có nơi phải đặt lại mật khẩu root trước), hoặc khôi phục snapshot gần nhất |
| Tự chặn IP mình vì gõ sai nhiều lần | fail2ban mở lại sau 1 giờ. Hoặc từ Console web: `sudo fail2ban-client set sshd unbanip <IP của bạn>` |
| SSH, `scp` hay VS Code Remote-SSH chập chờn, `Connection timed out` khi mở nhiều kết nối liền nhau | `ufw limit` chặn tạm một IP mở từ 6 kết nối trong 30 giây. Nhiều người dùng chung wifi (cùng IP) cũng tính chung. Chờ 30 giây; chạy `scp` một lần cho cả thư mục thay vì từng file |
| Console web không đăng nhập được | Trước bước 4 của giai đoạn 1, `devops` chưa có mật khẩu nên chưa đăng nhập Console được. Dùng chức năng đặt lại mật khẩu root của nhà cung cấp; máy mới thì xóa và tạo lại nhanh hơn |

## Các giai đoạn sau

- **3. Đo tự động khi `dev` đổi:** chờ chốt cách nối VPS với GitHub (xem mục "Vì sao VPS chưa gắn runner GitHub").
- **4. Monte Carlo:** workflow chạy tay trên runner GitHub (#5), không cần VPS.
- **5. Demo staging:** cần tên miền trỏ về VPS. Khi mở cổng 80, 443 thì kiểm bằng `sudo bash infra/vps/check.sh 80/tcp 443/tcp`.
