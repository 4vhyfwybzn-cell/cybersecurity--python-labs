import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from labs.lab05.analysis import (
    clean_data,
    correlation_summary,
    group_summary,
    numpy_summary,
)
from labs.lab05.parsing import read_pages
from shared.student import VARIANT_NUMBER

THRESHOLD = 50


def main():

    parser = argparse.ArgumentParser(description="Аналіз даних ринку праці")

    parser.add_argument(
        "--input-dir",
        type=Path,
        required=True,
        help="Каталог із HTML-файлами",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Каталог для результатів",
    )

    args = parser.parse_args()

    try:
        if VARIANT_NUMBER != 5:
            raise ValueError("Програма розрахована на варіант 5")

        records = read_pages(args.input_dir)
        raw = pd.DataFrame(records)

        clean, rejected, quality = clean_data(raw)

        if clean.empty:
            raise ValueError("Немає придатних записів")

        groups = group_summary(clean, THRESHOLD)
        statistics = numpy_summary(clean)
        correlation = correlation_summary(clean)

        summary = {
            "variant": VARIANT_NUMBER,
            "threshold": THRESHOLD,
            "quality": quality,
            "numpy_summary": statistics,
            "correlation": correlation,
        }

        json_text = json.dumps(
            summary,
            ensure_ascii=False,
            indent=4,
            allow_nan=False,
        )

        if args.output_dir.exists() and any(args.output_dir.iterdir()):
            raise ValueError(f"Каталог не порожній: {args.output_dir}")

        args.output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    except (OSError, ValueError) as error:
        print(f"Помилка: {error}", file=sys.stderr)
        return 1

    try:
        clean.to_csv(
            args.output_dir / "clean.csv",
            index=False,
            encoding="utf-8",
            date_format="%Y-%m-%d",
        )

        rejected.to_csv(
            args.output_dir / "rejected.csv",
            index=False,
            encoding="utf-8",
        )

        groups.to_csv(
            args.output_dir / "group_summary.csv",
            index=False,
            encoding="utf-8",
        )

        (args.output_dir / "summary.json").write_text(
            json_text + "\n",
            encoding="utf-8",
        )

    except (OSError, ValueError) as error:
        print(
            f"Помилка запису: {error}. Результати неповні.",
            file=sys.stderr,
        )
        return 1

    print("Лабораторна робота №5")
    print(f"Варіант: {VARIANT_NUMBER}")
    print("Предметна область: Ринок праці")
    print(f"Поріг зарплати: {THRESHOLD} тис. грн")

    print("\nЯкість даних:")

    for key, value in quality.items():
        print(f"{key}: {value}")

    print("\nСтатистика за групами:")
    print(groups.to_string(index=False))

    print("\nСтатистика NumPy:")
    print(statistics)

    print("\nКореляція Пірсона:")
    print(json.dumps(correlation, indent=4))

    print(f"\nРезультати збережено: {args.output_dir}")
    print("Програму успішно виконано!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
