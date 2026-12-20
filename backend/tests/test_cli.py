import io
import sys
from functools import partial

from aiact_rag import cli, evaluation


def test_eval_output_works_on_a_legacy_windows_encoding(monkeypatch, tmp_path):
    """Piped output on Windows defaults to cp1252, which cannot encode "→"."""
    grid = tmp_path / "grid.yaml"
    grid.write_text("experiments:\n  - {chunker: unit, retriever: bm25}\n", encoding="utf-8")
    # keep the test from overwriting data/results/
    monkeypatch.setattr(evaluation, "run_experiments", partial(evaluation.run_experiments, out_dir=tmp_path))
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))

    cli.main(["eval", "--grid", str(grid), "--limit", "1", "--provider", "none"])

    sys.stdout.flush()
    assert "→ unit/bm25" in raw.getvalue().decode("utf-8")
