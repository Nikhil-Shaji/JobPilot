import os
from datetime import datetime



def escape_latex(text):

    if not isinstance(text, str):

        return str(text)


    replacements = {

        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}"

    }


    for old, new in replacements.items():

        text = text.replace(
            old,
            new
        )


    return text





def generate_cover_letter(data):


    template_path = (
        "application_generator/templates/"
        "cover_letter_template.tex"
    )


    with open(
        template_path,
        "r",
        encoding="utf-8"
    ) as file:

        template = file.read()



    for key, value in data.items():


        placeholder = (
            "{{" + key + "}}"
        )


        value = escape_latex(
            value
        )


        template = template.replace(
            placeholder,
            value
        )



    output_folder = (

        "output/applications/"
        +
        data["company"].replace(" ", "_")

    )


    os.makedirs(
        output_folder,
        exist_ok=True
    )



    tex_file = (

        output_folder
        +
        "/Cover_Letter.tex"

    )


    with open(
        tex_file,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(
            template
        )



    return tex_file