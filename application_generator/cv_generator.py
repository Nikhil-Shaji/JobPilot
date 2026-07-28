import os



def escape_latex(text):

    replacements = {

        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}"

    }


    for char, replacement in replacements.items():

        text = text.replace(
            char,
            replacement
        )


    return text





def generate_cv(data):

    template_path = (
        "application_generator/templates/cv_template.tex"
    )


    with open(
        template_path,
        "r",
        encoding="utf-8"
    ) as file:

        template = file.read()



    for key, value in data.items():


        placeholder = (
            "\\VAR{" + key + "}"
        )


        value = escape_latex(
            str(value)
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
        "/Nikhil_Shaji_CV.tex"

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