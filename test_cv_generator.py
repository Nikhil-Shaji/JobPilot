from application_generator.cv_generator import generate_cv
from application_generator.latex_renderer import compile_latex


cv_data = {

    "name":
    "Nikhil Bindu Shaji",


    "email":
    "your_email@example.com",


    "company":
    "Battery_Test_Company",


    "profile":
    "Mechanical Engineer with experience in battery systems, measurement technology and Python based data analysis.",


    "education":
    "Master's in Electromobility ACES - FAU Erlangen-Nürnberg",


    "skills":
    "Python, Battery Systems, Measurement Technology, Sensor Calibration",


    "experience":
    "Automated Test Bench and Metrological Calibration Setup",


    "projects":
    "Battery testing and sensor calibration projects"

}



# Generate LaTeX CV

tex = generate_cv(
    cv_data
)


print(
    "Generated LaTeX:",
    tex
)



# Compile LaTeX into PDF

pdf_path = compile_latex(

    tex,

    "output/applications/Battery_Test_Company"

)



print(
    "Generated PDF:",
    pdf_path
)