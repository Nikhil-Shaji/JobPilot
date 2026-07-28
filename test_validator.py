from application_manager.validator import validate_application_package



folder = (
    "output/applications/"
    "Battery_Test_Company"
)



result = validate_application_package(
    folder
)



print("\n===== APPLICATION VALIDATION =====")



for key,value in result.items():

    print(
        key,
        ":",
        value
    )