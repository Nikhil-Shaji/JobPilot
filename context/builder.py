import os


def build_context(selected_context):

    context_data = {
        "experiences": [],
        "content": []
    }


    for module in selected_context:

        file_path = (
            f"knowledge/experience/{module}.md"
        )


        if os.path.exists(file_path):

            with open(
                file_path,
                "r",
                encoding="utf-8"
            ) as file:

                content = file.read()


            context_data["experiences"].append(
                module
            )

            context_data["content"].append(
                {
                    "module": module,
                    "text": content
                }
            )


    return context_data