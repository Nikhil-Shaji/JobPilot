import unicodedata


def normalize_text(text):

    text = text.lower()

    replacements = {
        "ä":"ae",
        "ö":"oe",
        "ü":"ue",
        "ß":"ss"
    }

    for old,new in replacements.items():
        text=text.replace(old,new)

    text=text.replace("_"," ")
    text=text.replace("-"," ")

    return text