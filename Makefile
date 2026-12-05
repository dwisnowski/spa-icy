# spa-icy — MicroPython deploy helpers for Raspberry Pi Pico 2 W
#
# Works on Windows and macOS hosts. Heavy lifting is in tools/pico_host.py
# so Make only needs a working Python 3 interpreter.
#
#   make deps
#   make deploy
#   make PORT=COM5 deploy                         # Windows
#   make PORT=/dev/cu.usbmodem14101 deploy        # macOS

ifeq ($(OS),Windows_NT)
  DETECTED_OS := windows
  PYTHON ?= python
else
  DETECTED_OS := $(shell uname -s 2>/dev/null || echo unix)
  PYTHON ?= python3
endif

# Allow `py -3` on Windows if desired: make PYTHON="py -3" deploy
HOST := $(PYTHON) tools/pico_host.py
export PORT ?= auto

.PHONY: help info deps check devices deploy run reset bootloader repl ls preview clean

help:
	$(HOST) help

info:
	$(HOST) info

deps:
	$(HOST) deps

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
