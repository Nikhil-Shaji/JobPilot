import os
import sys
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from application_generator.latex_sanitizer import escape_latex

def generate_cover_letter(data: dict, output_folder: str = None) -> str:
    template_path = os.path.join(PROJECT_ROOT, "application_generator", "templates", "cover_letter_template.tex")
    if not os.path.exists(template_path):
        template_path = "application_generator/templates/cover_letter_template.tex"

    with open(template_path, "r", encoding="utf-8") as file:
        template = file.read()

    # Apply LaTeX escaping to all values in data
    sanitized_data = {k: escape_latex(v) for k, v in data.items()}

    for key, value in sanitized_data.items():
        placeholder = "{{" + key + "}}"
        template = template.replace(placeholder, str(value))

    if not output_folder:
        company_clean = data.get("company", "Company").replace(" ", "_")
        output_folder = os.path.join(PROJECT_ROOT, "output", "applications", company_clean)

    os.makedirs(output_folder, exist_ok=True)
    tex_file = os.path.join(output_folder, "Cover_Letter.tex")

    with open(tex_file, "w", encoding="utf-8") as file:
        file.write(template)

    return tex_file