# Mỗi lệnh chỉ gọi `uv run ...`; xem README nếu máy không có make.
UV       ?= uv
SCENARIO ?= S1
SEED     ?= 7
SCENARIOS ?= S1 S2 S3 S4
IMAGE    ?= airguard-poc

.DEFAULT_GOAL := help
.PHONY: help setup lock test cov lint fmt check run mock app docker clean

help:
	@echo "make setup   - cai Python 3.11, thu vien (uv.lock) va hook pre-commit"
	@echo "make test    - chay pytest"
	@echo "make cov     - pytest kem bao cao do phu"
	@echo "make lint    - chay toan bo kiem tra nhu CI (ruff, tep lon, yaml...)"
	@echo "make fmt     - tu sua loi lint va dinh dang code"
	@echo "make check   - lint + test + chay S1..S4 (truoc khi mo PR sua pipeline/config)"
	@echo "make run     - chay pipeline: make run SCENARIO=S1 SEED=7"
	@echo "make mock    - sinh mock run cho giao dien vao results/mock (docs/data-contract.md)"
	@echo "make app     - chay Streamlit tai http://localhost:8501"
	@echo "make lock    - cap nhat uv.lock sau khi sua pyproject.toml"
	@echo "make docker  - build va chay app trong Docker"
	@echo "make clean   - xoa cache va ket qua chay"

setup:
	$(UV) sync --all-groups
	$(UV) run pre-commit install

lock:
	$(UV) lock

test:
	$(UV) run pytest

cov:
	$(UV) run pytest --cov --cov-report=term-missing --cov-report=xml

lint:
	$(UV) run pre-commit run --all-files --show-diff-on-failure

fmt:
	$(UV) run ruff check --fix .
	$(UV) run ruff format .

# `&&` chạy được cả trong sh lẫn cmd của Windows
check: lint test
	$(foreach s,$(SCENARIOS),$(UV) run python -m airguard --scenario $(s) --seed $(SEED) &&) echo check OK

run:
	$(UV) run python -m airguard --scenario $(SCENARIO) --seed $(SEED)

mock:
	$(UV) run python -m airguard.io.mock

app:
	$(UV) run --group app streamlit run app/streamlit_app.py

docker:
	docker build -t $(IMAGE) .
	docker run --rm -p 8501:8501 $(IMAGE)

clean:
	$(UV) run python -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('results', '.pytest_cache', '.ruff_cache', 'htmlcov')]"
