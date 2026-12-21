"""AirGuard 5G PoC: phát hiện, theo dõi mục tiêu bay bằng tín hiệu 5G và cảnh báo vùng cấm."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("airguard")
except PackageNotFoundError:  # chạy từ mã nguồn mà chưa cài package
    __version__ = "0.0.0"

__all__ = ["__version__"]
