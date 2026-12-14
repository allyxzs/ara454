.PHONY: demo test serve grafico assets check

demo:
	./bin/ara454 demo

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

serve:
	./bin/ara454 serve

grafico:
	./bin/ara454 grafico

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara454 grafico /tmp/ara454-grafico.svg
	diff assets/grafico.svg /tmp/ara454-grafico.svg
	./bin/ara454 demo > /dev/null
