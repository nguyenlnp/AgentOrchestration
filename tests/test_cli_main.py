from src.cli import main


def test_status_prints_once(capsys):
    assert main.run_status() == 0

    captured = capsys.readouterr()
    assert "Checking agent status..." in captured.out


def test_status_watch_handles_keyboard_interrupt(monkeypatch, capsys):
    def interrupt(_interval):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)

    assert main.run_status(watch=True, interval=0) == main.INTERRUPTED_EXIT_CODE

    captured = capsys.readouterr()
    assert "Checking agent status..." in captured.out
    assert "Status watch interrupted. Exiting cleanly." in captured.out
