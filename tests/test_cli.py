from src.cli import main


def test_deploy_returns_zero_when_backend_succeeds(monkeypatch, capsys):
    monkeypatch.setattr(main, "deploy_agent", lambda manifest: True)

    exit_code = main.cli(["deploy", "agent.yaml"])

    assert exit_code == 0


def test_deploy_returns_failure_when_backend_reports_failure(monkeypatch):
    monkeypatch.setattr(main, "deploy_agent", lambda manifest: False)

    exit_code = main.cli(["deploy", "agent.yaml"])

    assert exit_code == 1


def test_deploy_returns_failure_when_backend_raises(monkeypatch, capsys):
    def fail_deploy(manifest):
        raise ConnectionError("orchestrator unavailable")

    monkeypatch.setattr(main, "deploy_agent", fail_deploy)

    exit_code = main.cli(["deploy", "agent.yaml"])

    assert exit_code == 1
    assert "orchestrator unavailable" in capsys.readouterr().err
