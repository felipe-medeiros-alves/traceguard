.PHONY: test eval-offline eval-llm

test:
	python -m pytest tests -q

eval-offline:
	traceguard eval --cases-dir cases --mode both --llm off --out eval/results

eval-llm:
	traceguard eval --cases-dir cases --mode both --llm on --out eval/results
