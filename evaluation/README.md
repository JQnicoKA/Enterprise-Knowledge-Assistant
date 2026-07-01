# Evaluation

Measures RAG quality + operational cost over a dataset of questions.

## Metrics

| Metric | Meaning |
|--------|---------|
| `answer_relevancy` | Is the answer on-topic with the question? |
| `faithfulness` | Is the answer grounded in the retrieved context? |
| `context_precision` | Are the retrieved contexts relevant (needs ground truth)? |
| `context_recall` | Do the contexts cover the ground-truth answer? |
| `latency_ms` | Mean answer latency |
| `cost_usd_total` | Total estimated LLM cost |

The default metrics are **deterministic token-overlap heuristics** (no LLM, runs
offline/CI). For LLM-as-judge fidelity, install the optional backend and swap the
scoring in (extension point: `eka.evaluation.metrics`):

```bash
pip install -e ".[eval]"   # ragas + deepeval
```

## Run

```bash
# Offline (extractive LLM, in-memory not available via CLI — needs services):
python -m eka.evaluation --dataset evaluation/sample_dataset.json --output ./eval-out
# Outputs: report.json, report.md, report.html (dashboard)
```

## Dataset format

A JSON list; each item needs `question` and may include `ground_truth_answer`,
`relevant_sources`, `top_k`, `rerank_top_k`, `filters`.
