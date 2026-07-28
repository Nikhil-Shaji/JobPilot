from collectors.base_collector import BaseCollector
from collectors.greenhouse_collector import collect_greenhouse_jobs


class GreenhouseCollector(BaseCollector):

    def collect(self):

        jobs = collect_greenhouse_jobs()

        return jobs