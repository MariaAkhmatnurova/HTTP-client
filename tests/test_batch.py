import json
import pytest
from batch import load_batch


def write(tmp_path, content):
    p = tmp_path / "batch.json"
    p.write_text(content if isinstance(content, str) else json.dumps(content))
    return str(p)


def test_load_batch_ok(tmp_path):
    path = write(tmp_path, [
        {"url": "http://x.org/a"},
        {"url": "http://x.org/b", "method": "put", "data": "d",
         "headers": {"H": "2"}, "timeout": 5, "output": "o.txt"}])
    items = load_batch(path, {"H": "1", "B": "base"}, 10)
    assert items[0].request.timeout == 10
    assert items[0].request.headers == {"H": "1", "B": "base"}
    assert items[1].request.method == "PUT"
    assert items[1].request.headers["H"] == "2"
    assert items[1].request.timeout == 5
    assert items[1].output == "o.txt"


@pytest.mark.parametrize("content", [
    "not json", "[]", "{}", [1], [{"method": "GET"}],
    [{"url": "http://x.org", "headers": []}],
    [{"url": "http://x.org", "timeout": "5"}],
    [{"url": "ftp://x.org"}],
])
def test_load_batch_invalid(tmp_path, content):
    with pytest.raises(ValueError):
        load_batch(write(tmp_path, content))


def test_load_batch_missing_file(tmp_path):
    with pytest.raises(OSError):
        load_batch(str(tmp_path / "none.json"))
