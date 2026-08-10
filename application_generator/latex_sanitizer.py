import re

def escape_latex(val):
    """
    Recursively escapes TeX special characters in string, dict, or list objects.
    """
    if isinstance(val, dict):
        return {k: escape_latex(v) for k, v in val.items()}
    elif isinstance(val, list):
        return [escape_latex(item) for item in val]
    elif not isinstance(val, str):
        return str(val) if val is not None else ""

    # Replace backslash first to avoid double-escaping
    text = val.replace("\\", r"\textbackslash{}")
    
    # Escape other LaTeX special characters
    replacements = {
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}"
    }

    for char, repr_str in replacements.items():
        text = text.replace(char, repr_str)

    return text
