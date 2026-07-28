from google import genai

from providers.base_provider import AIProvider
from config.settings import GEMINI_API_KEY



class GeminiProvider(AIProvider):

    def __init__(self):

        self.client = genai.Client(
            api_key=GEMINI_API_KEY
        )


    def generate(self, prompt):

        response = self.client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )

        return response.text