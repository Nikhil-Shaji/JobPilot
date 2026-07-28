import json
import os


class KnowledgeLoader:

    def __init__(self, knowledge_path="knowledge"):
        self.knowledge_path = knowledge_path


    def load_json(self, filename):

        file_path = os.path.join(
            self.knowledge_path,
            filename
        )

        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)


    def load_markdown(self, filename):

        file_path = os.path.join(
            self.knowledge_path,
            "experience",
            filename
        )

        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()


    def load_all(self):

        knowledge = {}

        # Load structured data

        knowledge["profile"] = self.load_json(
            "profile.json"
        )

        knowledge["education"] = self.load_json(
            "education.json"
        )

        knowledge["skills"] = self.load_json(
            "skills.json"
        )

        knowledge["projects"] = self.load_json(
            "projects.json"
        )

        knowledge["preferences"] = self.load_json(
            "preferences.json"
        )


        # Load experience files

        knowledge["experience"] = {

            "engineering": self.load_markdown(
                "engineering.md"
            ),

            "logistics": self.load_markdown(
                "logistics.md"
            ),

            "management": self.load_markdown(
                "management.md"
            )
        }


        return knowledge