from datetime import datetime

from application_generator.cover_letter_generator import generate_cover_letter
from application_generator.latex_renderer import compile_latex



data = {


    "name":
    "Nikhil Bindu Shaji",


    "email":
    "your.email@example.com",


    "date":
    str(datetime.now().date()),


    "company":
    "Battery_Test_Company",


    "position":
    "Working Student Battery Testing Engineer",



    "opening":
    """
    I am applying for the Working Student Battery Testing Engineer position.
    My background in Electromobility and engineering measurement systems
    aligns well with your requirements.
    """,



    "experience_paragraph":
    """
    During my engineering projects, I developed measurement setups,
    performed sensor calibration activities and created Python workflows
    for analysing experimental data.
    """,



    "skills_paragraph":
    """
    My technical experience includes Python, battery systems,
    measurement technology, sensor validation and data analysis.
    """,



    "motivation":
    """
    I am particularly interested in contributing to battery testing
    and validation activities while expanding my practical engineering
    experience.
    """

}



# Generate cover letter LaTeX

tex = generate_cover_letter(
    data
)



print(
    "Generated TEX:",
    tex
)



# Compile LaTeX into PDF

pdf = compile_latex(
    tex,
    "output/applications/Battery_Test_Company"
)



print(
    "Generated PDF:",
    pdf
)