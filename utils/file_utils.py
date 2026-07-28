import re


def clean_filename(text):

    text = text.lower()


    text = re.sub(
        r'[^a-z0-9_-]+',
        '_',
        text
    )


    text = re.sub(
        r'_+',
        '_',
        text
    )


    return text.strip("_")