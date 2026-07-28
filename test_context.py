from context.selector import select_context
from context.builder import build_context


test_job = {

    "position": {
        "title": "Working Student Battery Testing Engineer"
    },

    "description":
        """
        Support battery testing,
        measurement systems,
        Python data analysis,
        sensor calibration
        """,

    "responsibilities": [

        "Analyze measurement data",
        "Perform battery tests",
        "Develop Python scripts"

    ],

    "required_skills": [

        "Python",
        "Battery Systems",
        "Measurement Technology"

    ]

}



print("\n===== CONTEXT SELECTOR TEST =====")


result = select_context(
    test_job
)


print("\nSelection Result:")
print(result)



print("\n===== CONTEXT BUILDER TEST =====")


context = build_context(
    result["selected_context"]
)


print("\nGenerated Context:")
print(context)