from providers.gemini_provider import GeminiProvider


class ProviderFactory:


    @staticmethod
    def create(provider_name):

        if provider_name.lower() == "gemini":

            return GeminiProvider()


        raise ValueError(
            "Unknown AI provider"
        )