import json
import pytest
from cli import main


def test_help(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "--timeout" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [[], ["http://x.org", "-b", "f.json"]])
def test_needs_url_or_batch(argv, capsys):
    with pytest.raises(SystemExit) as e:
        main(argv)
    assert e.value.code == 2


def test_get_prints_body(server, capsys):
    assert main([server + "/echo", "-H", "X-A: 1", "-c", "k=v"]) == 0
    out, err = capsys.readouterr()
    data = json.loads(out)
    assert data["headers"]["x-a"] == "1" and data["headers"]["cookie"] == "k=v"
    assert err.startswith("200")


def test_post_with_data(server, capsys):
    assert main([server + "/echo", "-X", "post", "-d", "hi"]) == 0
    assert json.loads(capsys.readouterr().out)["body"] == "hi"


def test_save_to_file(server, tmp_path, capsys):
    out = tmp_path / "r.txt"
    assert main([server + "/whoami", "-c", "a=b", "-o", str(out)]) == 0
    assert out.read_text() == "a=b"
    assert capsys.readouterr().out == ""


def test_http_error_status_not_failure(server, capsys):
    assert main([server + "/missing"]) == 0
    assert "404" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [
    ["ftp://x.org"],
    ["http://x.org", "-H", "bad"],
    ["http://x.org", "-t", "-1"],
    ["http://x.org", "-d", "@/no/such/file"],
])
def test_user_errors_without_traceback(argv, capsys):
    assert main(argv) == 1
    err = capsys.readouterr().err
    assert err.startswith("Ошибка") and "Traceback" not in err


def test_timeout_error(server, capsys):
    assert main([server + "/slow", "-t", "0.1"]) == 1
    assert "Таймаут" in capsys.readouterr().err


def test_batch_shares_cookies_and_continues_on_error(server, tmp_path, capsys):
    out = tmp_path / "who.txt"
    batch = tmp_path / "b.json"
    batch.write_text(json.dumps([
        {"url": server + "/set-cookie"},
        {"url": server + "/slow", "timeout": 0.1},
        {"url": server + "/whoami", "output": str(out)}]))
    assert main(["-b", str(batch)]) == 1
    assert out.read_text() == "sid=abc"
    assert "Таймаут" in capsys.readouterr().err


def test_bad_batch_file(tmp_path, capsys):
    assert main(["-b", str(tmp_path / "none.json")]) == 1
    assert "Ошибка" in capsys.readouterr().err