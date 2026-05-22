import pytest

from scripts.validate_image_scan_matrix import validate_scan_coverage


def test_scan_matrix_covers_every_built_image():
    build_images = {"executor", "scheduler", "sidecar"}
    scan_images = {"executor", "scheduler", "sidecar"}

    validate_scan_coverage(build_images, scan_images)


def test_scan_matrix_rejects_missing_built_images():
    with pytest.raises(ValueError, match="missing scan targets: scheduler"):
        validate_scan_coverage({"executor", "scheduler"}, {"executor"})


def test_scan_matrix_rejects_unsupported_scan_images():
    with pytest.raises(ValueError, match="unsupported scan targets: debug"):
        validate_scan_coverage({"executor"}, {"executor", "debug"})
