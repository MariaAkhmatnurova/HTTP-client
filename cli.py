import argparse
import os
import sys
from batch import BatchItem, load_batch
from core import DEFAULT_TIMEOUT, HttpClient, build_request, parse_headers, save_body


def build_parser():
    p = argparse.ArgumentParser(description="HTTP(S)-клиент")
    p.add_argument("url", nargs="?", help="URL запроса (http:// или https://)")
    p.add_argument("-X", "--method",
                   help="метод: GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS")
    p.add_argument("-d", "--data",
                   help="тело запроса; '@файл' - взять тело из файла")
    p.add_argument("-H", "--header", action="append", default=[],
                   metavar="'Имя: значение'", help="заголовок запроса")
    p.add_argument("-t", "--timeout", type=float, default=DEFAULT_TIMEOUT,
                   help="таймаут ожидания ответа, сек (по умолчанию %(default)s)")
    p.add_argument("-o", "--output", metavar="ФАЙЛ",
                   help="сохранить тело ответа в файл вместо вывода на экран")
    p.add_argument("-c", "--cookie", action="append", default=[],
                   metavar="имя=значение", help="отправить cookie")
    p.add_argument("-b", "--batch", metavar="ФАЙЛ.json",
                   help="пакетный режим: выполнить запросы из JSON-файла")
    p.add_argument("--debug", action="store_true",
                   help="показывать Traceback при непредвиденных ошибках")
    return p


def same_file(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def report(response, output):
    print(f"{response.status} {response.reason}", file=sys.stderr)
    if output:
        save_body(output, response.body)
        print(f"Сохранено {len(response.body)} байт в {output}", file=sys.stderr)
    else:
        sys.stdout.write(response.body.decode("utf-8", errors="replace"))
        sys.stdout.flush()


def run(args):
    headers = parse_headers(args.header)
    if args.cookie:
        headers["Cookie"] = "; ".join(args.cookie)

    if args.batch:
        items = load_batch(args.batch, headers, args.timeout)
    else:
        items = [BatchItem(
            build_request(args.url, args.method, args.data, headers, args.timeout),
            args.output)]

    client = HttpClient()
    failed = False
    for item in items:
        try:
            report(client.send(item.request), item.output)
        except (ValueError, OSError) as e:
            print(f"Ошибка: {item.request.url}: {e}", file=sys.stderr)
            failed = True
    return 1 if failed else 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if bool(args.url) == bool(args.batch):
        parser.error("укажите либо URL, либо --batch файл")
    try:
        if args.data and args.data.startswith("@") and args.output:
            input_file = args.data[1:]
            if same_file(input_file, args.output):
                raise ValueError("Входной и выходной файлы не должны совпадать")
        return run(args)
    except (ValueError, OSError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        if args.debug:
            raise
        print(f"Непредвиденная ошибка: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
