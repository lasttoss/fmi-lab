.PHONY: verify
verify:            ## preflight + test gate (chạy trước khi báo done)
	@bash scripts/verify.sh

.PHONY: fmus test demo api
fmus:
	python3 tools/fetch_fmus.py
test: fmus
	python3 -m unittest discover -s tests -v
demo: fmus
	python3 examples/swap_models.py
api: fmus
	python3 -m fmilab.api
