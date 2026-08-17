# RAGAS Eval

Faithfulness and context precision on retrieved policy chunks vs the cited clause.

Mock/CI uses a deterministic checker (cited `POL-*` ID must appear in retrieved chunks). Optional `pip install -r requirements-eval.txt` enables the RAGAS package as a backend when an LLM judge is configured.
