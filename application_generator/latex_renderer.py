import os
import subprocess
import logging

def compile_latex(tex_file: str, output_folder: str) -> str:
    """
    Compiles a .tex file to PDF using pdflatex and cleans up auxiliary build files.
    """
    os.makedirs(output_folder, exist_ok=True)
    abs_tex_file = os.path.abspath(tex_file)
    abs_output_folder = os.path.abspath(output_folder)

    command = [
        "pdflatex",
        "-interaction=nonstopmode",
        "-output-directory",
        abs_output_folder,
        abs_tex_file
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False
        )
        
        base_name = os.path.splitext(os.path.basename(tex_file))[0]
        pdf_file = os.path.join(abs_output_folder, f"{base_name}.pdf")

        if not os.path.exists(pdf_file) or os.path.getsize(pdf_file) == 0:
            logging.error(f"LaTeX Compilation Failed for {tex_file}: Output PDF not generated")
            logging.error(result.stdout[-1000:] if result.stdout else "No stdout")
            logging.error(result.stderr[-1000:] if result.stderr else "No stderr")
            return None

        # Clean up auxiliary compilation files
        for ext in [".aux", ".log", ".out", ".toc", ".fls", ".fdb_latexmk"]:
            aux_file = os.path.join(abs_output_folder, f"{base_name}{ext}")
            if os.path.exists(aux_file):
                try:
                    os.remove(aux_file)
                except Exception:
                    pass

        logging.info(f"PDF Generated Successfully: {pdf_file}")
        return pdf_file

    except Exception as e:
        logging.error(f"Failed to execute pdflatex command: {e}")
        return None