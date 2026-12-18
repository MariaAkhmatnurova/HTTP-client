import json
import pytest
from core import HttpClient, Request, build_request, parse_headers, save_body


def test_parse_headers_ok():
    assert parse_headers(["A: b", "C:d:e"]) == {"A": "b", "C": "d:e"}
    assert parse_headers(None) == {}


@pytest.mark.parametrize("bad", ["nocolon", ": value"])
def test_parse_headers_bad(bad):
    with pytest.raises(ValueError):
        parse_headers([bad])


def test_build_request_default_methods():
    assert build_request("http://x.org").method == "GET"
    req = build_request("http://x.org", data="abc")
    assert (req.method, req.body) == ("POST", b"abc")
    assert build_request("http://x.org", "put").method == "PUT"


def test_build_request_body_from_file(tmp_path):
    f = tmp_path / "body.txt"
    f.write_bytes(b"from file")
    assert build_request("http://x.org", data=f"@{f}").body == b"from file"
    with pytest.raises(OSError):
        build_request("http://x.org", data=f"@{tmp_path}/missing")


@pytest.mark.parametrize("kwargs", [
    {"url": "ftp://x.org"},
    {"url": "not a url"},
    {"url": "http://x.org", "method": "FOO"},
    {"url": "http://x.org", "timeout": 0},
])
def test_build_request_invalid(kwargs):
    with pytest.raises(ValueError):
        build_request(**kwargs)


def test_send_get_and_post(server):
    client = HttpClient()
    resp = client.send(Request(server + "/echo", headers={"X-Test": "1"}))
    data = json.loads(resp.body)
    assert resp.status == 200
    assert data["method"] == "GET" and data["headers"]["x-test"] == "1"

    resp = client.send(build_request(server + "/echo", data="hello"))
    data = json.loads(resp.body)
    assert data["method"] == "POST" and data["body"] == "hello"


def test_error_status_is_response(server):
    resp = HttpClient().send(Request(server + "/missing"))
    assert (resp.status, resp.body) == (404, b"nope")


def test_timeout(server):
    with pytest.raises(TimeoutError, match="Таймаут"):
        HttpClient().send(Request(server + "/slow", timeout=0.1))


def test_send_validates_request():
    with pytest.raises(ValueError):
        HttpClient().send(Request("bad"))


def test_cookies_kept_between_requests(server):
    client = HttpClient()
    client.send(Request(server + "/set-cookie"))
    assert client.send(Request(server + "/whoami")).body == b"sid=abc"


def test_save_body(tmp_path):
    path = tmp_path / "out.bin"
    save_body(str(path), b"\x00\x01")
    assert path.read_bytes() == b"\x00\x01"
    with pytest.raises(OSError):
        save_body(str(tmp_path / "no_dir" / "out.bin"), b"x")
