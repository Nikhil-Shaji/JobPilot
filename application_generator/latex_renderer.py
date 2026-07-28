import os
import subprocess


def compile_latex(
        tex_file,
        output_folder
):

    os.makedirs(
        output_folder,
        exist_ok=True
    )


    command = [

        "pdflatex",

        "-interaction=nonstopmode",

        "-output-directory",

        output_folder,

        tex_file

    ]


    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )


    if "Fatal error" in result.stdout or result.returncode != 0:

        print("LATEX COMPILATION FAILED")

        print(result.stdout)

        print(result.stderr)

        return None


    pdf_file = os.path.join(

        output_folder,

        os.path.splitext(
            os.path.basename(tex_file)
        )[0] + ".pdf"

    )


    print(
        "PDF GENERATED SUCCESSFULLY:"
    )

    print(pdf_file)


    return pdf_file