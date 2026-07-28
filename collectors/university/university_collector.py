from collectors.university.chairs.faps import FAPSCollector


class UniversityCollector:


    def __init__(self):

        self.chairs = [
            FAPSCollector()
        ]


    def collect(self):

        theses = []


        for chair in self.chairs:

            print(
                f"Running {chair.__class__.__name__}"
            )


            results = chair.collect()

            theses.extend(results)


        return theses