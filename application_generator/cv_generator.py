import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from application_generator.latex_sanitizer import escape_latex

def format_cv_data(raw_data: dict) -> dict:
    """
    Helper to convert raw candidate knowledge and generated bullet points
    into sanitized TeX string blocks for each section of cv_template.tex.
    """
    data = {}
    
    # Header info
    data["name"] = escape_latex(raw_data.get("name", "Nikhil Bindu Shaji"))
    data["email"] = escape_latex(raw_data.get("email", "nikhil.shaji@example.com"))

    # Profile summary
    profile_summary = raw_data.get("profile_summary", 
        "Mechanical Engineer specializing in Electromobility (ACES), battery storage systems, "
        "sensor calibration, and Python-based data analysis."
    )
    data["profile"] = escape_latex(profile_summary)

    # Education block
    edu_list = raw_data.get("education_items", [
        "M.Sc. Electromobility (ACES) -- Friedrich-Alexander-Universität Erlangen-Nürnberg (FAU)",
        "B.Tech. Mechanical Engineering"
    ])
    edu_tex = "\n\\begin{itemize}\n"
    for item in edu_list:
        edu_tex += f"  \\item {escape_latex(item)}\n"
    edu_tex += "\\end{itemize}"
    data["education"] = edu_tex

    # Technical Skills block
    skills_list = raw_data.get("skills_items", [
        "Programming & Automation: Python (Pandas, NumPy, Matplotlib), MATLAB",
        "CAD & Prototyping: Siemens NX, SolidWorks, Autodesk Fusion 360",
        "Testing & Measurement: Sensor Calibration, Hardware Test Benches, Battery Systems"
    ])
    skills_tex = "\n\\begin{itemize}\n"
    for skill in skills_list:
        skills_tex += f"  \\item {escape_latex(skill)}\n"
    skills_tex += "\\end{itemize}"
    data["skills"] = skills_tex

    # Experience block (incorporating tailored bullet points)
    cv_bullets = raw_data.get("cv_bullet_points", [
        "Designed and developed an automated calibration setup and experimental hardware test bench.",
        "Created Python workflows utilizing Pandas, NumPy, and Matplotlib for experimental data analysis.",
        "Evaluated sensor behavior through controlled experiments to improve measurement repeatability."
    ])
    exp_tex = "\\textbf{Engineering & Testing Projects}\n\\begin{itemize}\n"
    for bullet in cv_bullets:
        exp_tex += f"  \\item {escape_latex(bullet)}\n"
    exp_tex += "\\end{itemize}"
    data["experience"] = exp_tex

    # Projects block
    projects_list = raw_data.get("project_items", [
        "Automated Test Bench and Calibration Setup for Sensor Measurement",
        "Solar Desiccant Air Cooling System Evaluation"
    ])
    proj_tex = "\n\\begin{itemize}\n"
    for proj in projects_list:
        proj_tex += f"  \\item {escape_latex(proj)}\n"
    proj_tex += "\\end{itemize}"
    data["projects"] = proj_tex

    return data


def generate_cv(data: dict, output_folder: str = None) -> str:
    template_path = os.path.join(PROJECT_ROOT, "application_generator", "templates", "cv_template.tex")
    if not os.path.exists(template_path):
        template_path = "application_generator/templates/cv_template.tex"

    with open(template_path, "r", encoding="utf-8") as file:
        template = file.read()

    formatted = format_cv_data(data)

    for key, value in formatted.items():
        placeholder = "{{" + key + "}}"
        template = template.replace(placeholder, str(value))

    if not output_folder:
        company_clean = data.get("company", "Company").replace(" ", "_")
        output_folder = os.path.join(PROJECT_ROOT, "output", "applications", company_clean)

    os.makedirs(output_folder, exist_ok=True)
    tex_file = os.path.join(output_folder, "Nikhil_Shaji_CV.tex")

    with open(tex_file, "w", encoding="utf-8") as file:
        file.write(template)

    return tex_file