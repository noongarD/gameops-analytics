.PHONY: setup run test clean

setup:
	python -m pip install --upgrade pip
	python -m pip install -e .

run:
	python -m gameops_analytics run --players 800 --days 90 --seed 42

test:
	python -m unittest discover -s tests

clean:
	rm -rf data/raw data/*.sqlite reports/tables/*.csv reports/summary.md
