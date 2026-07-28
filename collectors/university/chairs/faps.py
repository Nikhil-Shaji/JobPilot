import requests
from bs4 import BeautifulSoup


class FAPSCollector:


    def __init__(self):

        self.url = (
            "https://www.faps.tf.fau.de/"
            "category/studentische-arbeiten/"
        )


    def collect(self):

        theses = []


        response = requests.get(
            self.url,
            timeout=20
        )


        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )


        for article in soup.find_all("article"):


            title = article.get_text(
                " ",
                strip=True
            )


            if title:

                theses.append({

                    "type": "thesis",

                    "chair": "FAPS",

                    "title": title,

                    "url": self.url,

                    "source": "FAPS"

                })


        return theses