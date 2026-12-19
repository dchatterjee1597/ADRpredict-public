PYTHON ?= python
.PHONY: test demo full check bundle
test:
	$(PYTHON) -m unittest discover -s tests -v
demo full:
	$(PYTHON) scripts/run.py $@
check: test
	$(PYTHON) scripts/run.py check
bundle:
	$(PYTHON) scripts/bundle.py
