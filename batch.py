import json
from dataclasses import dataclass
from core import DEFAULT_TIMEOUT, Request, build_request


@dataclass
class BatchItem:
    request: Request
    output: None


def load_batch(path, base_headers=None, default_timeout=DEFAULT_TIMEOUT):
    try:
        with open(path, encoding="utf-8") as f:
            items = json.load(f)
    except OSError as e:
        raise OSError(f"Не удалось прочитать файл: {e}")
    except ValueError as e:
        raise ValueError(f"Файл не является корректным JSON: {e}")
    if not isinstance(items, list) or not items:
        raise ValueError("Файл должен содержать непустой список")

    result = []
    for number, item in enumerate(items, 1):
        try:
            result.append(make_item(item, base_headers or {}, default_timeout))
        except ValueError as e:
            raise ValueError(f"Запрос №{number}: {e}")
    return result


def make_item(item, base_headers, default_timeout):
    if not isinstance(item, dict) or not isinstance(item.get("url"), str):
        raise ValueError("нужен объект с полем 'url'")
    headers = item.get("headers", {})
    if not isinstance(headers, dict):
        raise ValueError("'headers' должен быть объектом")
    timeout = item.get("timeout", default_timeout)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("'timeout' должен быть числом")
    request = build_request(
        item["url"], item.get("method"), item.get("data"),
        {**base_headers, **headers}, float(timeout))
    return BatchItem(request, item.get("output"))
