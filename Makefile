# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
.DEFAULT_GOAL := check
.NOTPARALLEL:
.PHONY: check prepare build run core-up core-down test-core matrix matrix-core ssb ssb-core ssb-list pdcch pdcch-core pdcch-list pdsch pdsch-core pdsch-list pusch pusch-core pusch-list pucch pucch-core pucch-list prach prach-core prach-list csirs csirs-core csirs-list srs srs-core srs-list unit clean
DURATION ?= 10
JOBS ?= 6
CASES ?=
KIND ?=
DIMENSION ?=
CORE ?=
PAYLOAD_DURATION ?= 3
PAYLOAD_TOOL ?= auto
export JOBS DURATION PAYLOAD_DURATION PAYLOAD_TOOL
export PYTHONDONTWRITEBYTECODE := 1
# Readers share the selected build. Staging, building and cleanup take the exclusive lock.
RUN = flock -s Makefile bash src/scripts/verify.sh

check:
	python3 src/scripts/prepare.py --check
prepare:
	flock -x Makefile python3 src/scripts/prepare.py
build:
	bash src/scripts/build.sh
run:
	$(RUN) src/link.py
core-up:
	bash src/scripts/5gc.sh up
core-down:
	bash src/scripts/5gc.sh down
test-core:
	$(RUN) src/link.py --core
matrix:
	$(RUN) src/matrix.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(KIND),--kind $(KIND))
matrix-core:
	$(RUN) src/matrix.py --core $(if $(CASES),--cases $(CASES)) $(if $(KIND),--kind $(KIND))
ssb-list:
	python3 src/ssb_suite.py --list
ssb:
	$(RUN) src/ssb_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
ssb-core:
	$(RUN) src/ssb_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pdcch-list:
	python3 src/pdcch_suite.py --list
pdcch:
	$(RUN) src/pdcch_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pdcch-core:
	$(RUN) src/pdcch_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pdsch-list:
	python3 src/pdsch_suite.py --list
pdsch:
	$(RUN) src/pdsch_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pdsch-core:
	$(RUN) src/pdsch_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pusch-list:
	python3 src/pusch_suite.py --list
pusch:
	$(RUN) src/pusch_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pusch-core:
	$(RUN) src/pusch_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pucch-list:
	python3 src/pucch_suite.py --list
pucch:
	$(RUN) src/pucch_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
pucch-core:
	$(RUN) src/pucch_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
prach-list:
	python3 src/prach_suite.py --list
prach:
	$(RUN) src/prach_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
prach-core:
	$(RUN) src/prach_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
csirs-list:
	python3 src/csirs_suite.py --list
csirs:
	$(RUN) src/csirs_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
csirs-core:
	$(RUN) src/csirs_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
srs-list:
	python3 src/srs_suite.py --list
srs:
	$(RUN) src/srs_suite.py $(if $(CORE),--core) $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
srs-core:
	$(RUN) src/srs_suite.py --core $(if $(CASES),--cases $(CASES)) $(if $(DIMENSION),--dimension $(DIMENSION))
unit:
	python3 -m unittest discover -s src/tests -v
clean:
	flock -x Makefile python3 -c 'from pathlib import Path; import shutil; p=Path("build"); p.exists() and shutil.rmtree(p)'
