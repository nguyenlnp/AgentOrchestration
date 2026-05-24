from pathlib import Path


WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"


def test_worker_image_scan_matrix_is_validated_in_ci():
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert "build-worker-images:" in workflow
    assert "scan-worker-images:" in workflow
    assert "needs: build-worker-images" in workflow
    assert "python scripts/validate_image_scan_matrix.py" in workflow
    assert "scan-results/${{ matrix.image }}.sarif" in workflow
