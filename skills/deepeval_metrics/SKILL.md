# DeepEval Metrics

Custom metrics:

- **Decision correctness** — predicted `approve|deny|escalate` vs ground truth
- **Citation compliance** — cited clause is a real `POL-XXX-NN` handbook ID

Works without the DeepEval package in CI. Optional `pip install -r requirements-eval.txt` registers the same checks as DeepEval `BaseMetric` subclasses when the library is present.
