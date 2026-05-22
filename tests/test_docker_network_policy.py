from pathlib import Path

from scripts.validate_docker_network_policy import validate


def write_dockerfile(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "Dockerfile"
    path.write_text(content)
    return path


def test_accepts_final_stage_with_network_disabled_local_install(tmp_path):
    dockerfile = write_dockerfile(
        tmp_path,
        """
FROM python:3.11 AS dependency-builder
RUN python -m pip wheel --wheel-dir /wheels .
FROM python:3.11 AS final
COPY --from=dependency-builder /wheels /wheels
RUN --network=none python -m pip install --no-index --find-links=/wheels app
""",
    )

    assert validate(dockerfile) == []


def test_rejects_final_stage_network_fetch(tmp_path):
    dockerfile = write_dockerfile(
        tmp_path,
        """
FROM python:3.11 AS final
RUN python -m pip install requests
""",
    )

    errors = validate(dockerfile)

    assert errors
    assert "final stage RUN may fetch" in errors[0]


def test_requires_named_final_packaging_stage(tmp_path):
    dockerfile = write_dockerfile(
        tmp_path,
        """
FROM python:3.11
RUN --network=none python -m pip install --no-index --find-links=/wheels app
""",
    )

    assert validate(dockerfile) == [f"{dockerfile}: missing explicitly named final packaging stage"]
