# Build both language versions, check fr/en parity, run the tests.
PY ?= .venv/bin/python

.PHONY: all check test chapter

all: check test
	$(PY) tools/build.py --all --jobs 8

check:
	$(PY) tools/build.py --check

test:
	$(PY) -m pytest -q tests

# make chapter C=01_introduction
chapter:
	$(PY) tools/build.py src/fr/$(C) --jobs 8
