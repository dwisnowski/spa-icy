# spa-icy — MicroPython deploy helpers for Raspberry Pi Pico 2 W
#
# Works on Windows and macOS hosts. Host Python deps live in .venv (make deps).
#
#   make deps
#   make deploy
#   make PORT=COM5 deploy                         # Windows
#   make PORT=/dev/cu.usbmodem14101 deploy        # macOS

ifeq ($(OS),Windows_NT)
  DETECTED_OS := windows
  PYTHON ?= python
  VENV_PY := .venv/Scripts/python.exe
else
  DETECTED_OS := $(shell uname -s 2>/dev/null || echo unix)
  PYTHON ?= python3
  VENV_PY := .venv/bin/python
endif

ifneq ($(wildcard $(VENV_PY)),)
  HOST_PY := $(VENV_PY)
else
  HOST_PY := $(PYTHON)
endif

# Bootstrap with system Python until .venv exists; then use the venv interpreter.
HOST := $(HOST_PY) tools/pico_host.py
export PORT ?= auto

.PHONY: help setup diagnose status firmware flash info deps clean-venv check devices deploy run reset bootloader repl ls preview clean

help:
	$(HOST) help

setup:
	$(HOST) setup

diagnose:
	$(HOST) diagnose

status:
	$(HOST) status

firmware:
	$(HOST) firmware

flash:
	$(HOST) flash

info:
	$(HOST) info

deps:
	$(PYTHON) tools/pico_host.py deps

clean-venv:
	$(HOST) clean-venv

check:
	$(HOST) check

devices:
	$(HOST) devices

deploy:
	$(HOST) deploy

run: deploy

reset:
	$(HOST) reset

bootloader:
	$(HOST) bootloader

repl:
	$(HOST) repl

ls:
	$(HOST) ls

preview:
	$(HOST) preview

clean:
	$(HOST) clean