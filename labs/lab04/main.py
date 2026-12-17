import argparse
import json
import re
import sys
from pathlib import Path

from labs.lab04 import analysis, api_client
from shared.student import VARIANT_NUMBER


def load_response(path: str | Path) -> object:
    """Завантажує локальну відповідь NVD із JSON-файла."""
    try:
        with Path(path).open(encoding="utf-8") as file:
            return json.load(file)

    except json.JSONDecodeError:
        raise ValueError("Некоректний JSON-файл.") from None

    except UnicodeError:
        raise ValueError("Файл повинен мати кодування UTF-8.") from None

    except OSError:
        raise ValueError("Не вдалося прочитати файл.") from None


def main(argv: list[str] | None = None) -> int:
    """Отримує аргументи, аналізує дані та виводить звіт."""
    parser = argparse.ArgumentParser(description="Аналіз вразливостей NVD")

    parser.add_argument(
        "--cve",
        required=True,
        help="Ідентифікатор вразливості CVE",
    )

    parser.add_argument(
        "--input",
        type=Path,
        help="Шлях до локального JSON-файла",
    )

    args = parser.parse_args(argv)

    # Перевірка номера варіанта.
    if (
        isinstance(VARIANT_NUMBER, bool)
        or not isinstance(VARIANT_NUMBER, int)
        or not 1 <= VARIANT_NUMBER <= 15
    ):
        print("Некоректний номер варіанта.", file=sys.stderr)
        return 2

    # Перевірка формату CVE.
    if not re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,}", args.cve):
        parser.error("Некоректний формат CVE")

    try:
        # Вибір джерела даних.
        if args.input is not None:
            payload = load_response(args.input)
        else:
            payload = api_client.fetch_response(args.cve)

        # Перевірка та аналіз отриманих даних.
        record = analysis.extract_record(payload, args.cve)

        report = analysis.build_report(
            record,
            args.cve,
            VARIANT_NUMBER,
        )

    except ValueError as error:
        print(f"Помилка: {error}", file=sys.stderr)
        return 1

    # Виведення JSON-звіту.
    print(json.dumps(report, indent=4, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
