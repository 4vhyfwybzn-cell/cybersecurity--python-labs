from pathlib import Path

from bs4 import BeautifulSoup


def get_text(card, selector):
    element = card.select_one(selector)

    if element is None:
        return ""

    return element.get_text(" ", strip=True)


def parse_page(html, source_file):
    soup = BeautifulSoup(html, "html.parser")

    cards = soup.select("main#measurements article.measurement")

    if not cards:
        raise ValueError(f"У файлі {source_file} відсутні картки")

    records = []

    for index, card in enumerate(cards, start=1):
        time_element = card.select_one("time")

        observed_at = (
            time_element.get("datetime", "") if time_element is not None else ""
        )

        record = {
            "source_file": source_file,
            "card_index": index,
            "record_id": card.get("data-id", ""),
            "observed_at": observed_at,
            "group": get_text(card, ".group"),
            "x": get_text(card, ".x"),
            "y": get_text(card, ".y"),
        }

        records.append(record)

    return records


def read_pages(input_dir):
    input_dir = Path(input_dir)
    records = []

    for filename in ("page_1.html", "page_2.html"):
        path = input_dir / filename

        html = path.read_text(encoding="utf-8")

        records.extend(parse_page(html, filename))

    return records
