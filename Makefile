PYTHON := .venv/bin/python
PIO := ../../../.venv/bin/platformio
PIO_CORE := ../../../.platformio
FIRMWARE_DIR := backend/esp/firmware

.PHONY: install test broker-up broker-stop api simulator firmware-build firmware-build-usb-bench firmware-ports firmware-upload-verify firmware-monitor verify-sim

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install -e '.[dev,firmware]'

test:
	$(PYTHON) -m compileall -q backend scripts
	$(PYTHON) -m pytest -q

broker-up:
	docker compose up -d mqtt

broker-stop:
	docker compose stop mqtt

api:
	$(PYTHON) -m uvicorn backend.api.app:app --host 0.0.0.0 --port 8000

simulator:
	$(PYTHON) -m scripts.simulate_esp32 --interval 1

firmware-build:
	cd $(FIRMWARE_DIR) && PLATFORMIO_CORE_DIR=$(PIO_CORE) $(PIO) run -e esp32-s3-cam -e esp32-s3-cam-verify

firmware-build-usb-bench:
	cd $(FIRMWARE_DIR) && PLATFORMIO_CORE_DIR=$(PIO_CORE) $(PIO) run -e esp32-s3-cam-usb-bench

firmware-ports:
	cd $(FIRMWARE_DIR) && PLATFORMIO_CORE_DIR=$(PIO_CORE) $(PIO) device list

firmware-upload-verify:
	cd $(FIRMWARE_DIR) && PLATFORMIO_CORE_DIR=$(PIO_CORE) $(PIO) run -e esp32-s3-cam-verify --target upload

firmware-monitor:
	cd $(FIRMWARE_DIR) && PLATFORMIO_CORE_DIR=$(PIO_CORE) $(PIO) device monitor --baud 115200

verify-sim:
	$(PYTHON) -m scripts.verify_m0 --allow-actuation --timeout 10
