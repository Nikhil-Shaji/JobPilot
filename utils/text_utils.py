import html
from bs4 import BeautifulSoup


def clean_html(text):

    if not text:
        return ""

    # Decode HTML entities
    text = html.unescape(text)

    # Remove HTML tags
    soup = BeautifulSoup(
        text,
        "html.parser"
    )

    clean_text = soup.get_text(
        separator="\n"
    )

    # Remove empty lines
    lines = [
        line.strip()
        for line in clean_text.splitlines()
        if line.strip()
    ]

    return "\n".join(lines)