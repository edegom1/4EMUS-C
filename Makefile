ARTIST ?= edo-demir
STYLE  ?=
START  ?= 52
END    ?= 67
TITLE  ?= Test
PY = . .venv/bin/activate && cd backend && STORAGE_DIR=$(CURDIR)/storage python

setup:
	bash scripts/setup.sh

setup-ml:
	bash scripts/setup.sh ml

hardware:
	$(PY) -m app.cli hardware

test:
	. .venv/bin/activate && cd backend && STORAGE_DIR=$$(mktemp -d) python -m pytest -q tests/test_engine.py

test-e2e:
	. .venv/bin/activate && python backend/tests/make_test_song.py /tmp/test_song.wav && cd backend && STORAGE_DIR=$$(mktemp -d) TEST_SONG=/tmp/test_song.wav python -m pytest -q tests/test_e2e.py

# 15 second test clip (QC-gated). Usage: make test-clip AUDIO=/path/song.wav ARTIST=edo-demir TITLE="Song" START=52 END=67
test-clip:
	$(PY) -m app.cli test-clip $(ARTIST) "$(AUDIO)" "$(TITLE)" $(START) $(END) $(if $(STYLE),--style $(STYLE),)

# Full song. Refused until a test clip for the same artist+style passed QC.
full-clip:
	$(PY) -m app.cli full-clip $(ARTIST) "$(AUDIO)" "$(TITLE)" $(if $(STYLE),--style $(STYLE),)

serve:
	$(PY) -m uvicorn app.main:app --host 0.0.0.0 --port 8000

.PHONY: setup setup-ml hardware test test-e2e test-clip full-clip serve
