import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def build_context(selected_context: list) -> dict:
    context_data = {
        "experiences": [],
        "content": []
    }

    for module in selected_context:
        file_path = os.path.join(PROJECT_ROOT, "knowledge", "experience", f"{module}.md")
        if not os.path.exists(file_path):
            file_path = f"knowledge/experience/{module}.md"

        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()

            context_data["experiences"].append(module)
            context_data["content"].append({
                "module": module,
                "text": content
            })

    return context_data