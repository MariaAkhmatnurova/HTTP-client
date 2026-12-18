import http.client
import http.cookiejar
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse


METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
DEFAULT_TIMEOUT = 30.0


@dataclass
class Request:
    url: str
    method: str = "GET"
    body: Optional[bytes] = None
    headers: Dict[str, str] = field(default_factory=dict)
    timeout: float = DEFAULT_TIMEOUT


@dataclass
class Response:
    status: int
    reason: str
    headers: List[Tuple[str, str]]
    body: bytes
    url: str


def parse_headers(lines):
    result = {}
    for line in lines or []:
        name, sep, value = line.partition(":")
        if not sep or not name.strip():
            raise ValueError(f"Неверный заголовок '{line}', ожидается 'Имя: значение'")
        result[name.strip()] = value.strip()
    return result


def read_body(data):
    if data is None:
        return None
    if data.startswith("@"):
        try:
            with open(data[1:], "rb") as f:
                return f.read()
        except OSError as e:
            raise OSError(f"Не удалось прочитать файл тела: {e}")
    return data.encode("utf-8")


def validate_request(request):
    parsed = urlparse(request.url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Неверный URL '{request.url}': нужен http:// или https://")
    if request.method not in METHODS:
        raise ValueError(f"Неподдерживаемый метод '{request.method}'. "
                              f"Доступны: {', '.join(METHODS)}")
    if request.timeout <= 0:
        raise ValueError("Таймаут должен быть больше нуля")


def build_request(url, method=None, data=None,
                  headers=None, timeout=DEFAULT_TIMEOUT):
    body = read_body(data)
    if method is None:
        method = "POST" if body is not None else "GET"
    request = Request(url, method.upper(), body, dict(headers or {}), timeout)
    validate_request(request)
    return request


def save_body(path, body):
    try:
        with open(path, "wb") as f:
            f.write(body)
    except OSError as e:
        raise OSError(f"Не удалось сохранить ответ в файл: {e}")


class HttpClient:
    def __init__(self):
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookie_jar))

    def send(self, request):
        validate_request(request)
        req = urllib.request.Request(
            request.url, data=request.body, method=request.method,
            headers=request.headers)
        try:
            with self.opener.open(req, timeout=request.timeout) as resp:
                return Response(resp.status, resp.reason,
                                list(resp.headers.items()), resp.read(),
                                resp.geturl())
        except urllib.error.HTTPError as e:
            return Response(e.code, e.reason, list(e.headers.items()),
                            e.read(), e.url)
        except urllib.error.URLError as e:
            if isinstance(e.reason, TimeoutError):
                raise TimeoutError(f"Таймаут ожидания ответа ({request.timeout} с)")
            raise ConnectionError(f"Ошибка соединения: {e.reason}")
        except TimeoutError:
            raise TimeoutError(
                f"Таймаут ожидания ответа ({request.timeout} с)")
        except (OSError, http.client.HTTPException) as e:
            raise ConnectionError(f"Ошибка запроса: {e}")