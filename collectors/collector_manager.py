from collectors.greenhouse_plugin import GreenhouseCollector
from collectors.university_plugin import UniversityCollector

from normalization.deduplicator import clean_jobs



class CollectorManager:


    def __init__(self):

        self.collectors = [

            GreenhouseCollector(),

            UniversityCollector()

        ]



    def collect_all(self):


        jobs = []



        for collector in self.collectors:


            print(
                f"Running {collector.__class__.__name__}"
            )


            try:


                result = collector.collect()


                print(
                    "RAW RETURN:",
                    type(result),
                    result is None
                )


                collected_jobs = result or []



                print(
                    "DEBUG collected jobs:"
                )


                print(
                    len(collected_jobs)
                )



                if collected_jobs:

                    print(
                        collected_jobs[0]
                    )



                jobs.extend(
                    collected_jobs
                )



            except Exception as e:


                print(
                    f"Collector failed: {collector.__class__.__name__}"
                )


                print(
                    e
                )



        print(
            f"Total jobs collected: {len(jobs)}"
        )



        cleaned_count = clean_jobs()



        print(
            f"Clean jobs available: {cleaned_count}"
        )



        return jobs





    def run_all(self):


        return self.collect_all()