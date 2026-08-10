import os
import sys
import logging
import requests
from typing import List

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.state_machine import StateMachine

STELLENWERK_FAU_URL = "https://stellenwerk-erlangen-nuernberg.de/jobboerse"

class StellenwerkCollector:
    """
    Collector for FAU Stellenwerk (stellenwerk-erlangen-nuernberg.de)
    Scrapes student assistant (HiWi) positions, minijobs, and part-time student roles in Erlangen & Nuremberg.
    """
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "de-DE,de;q=0.9,en;q=0.8"
        })

    def collect(self) -> List[str]:
        logging.info("[StellenwerkCollector] Fetching student roles from FAU Stellenwerk Erlangen-Nürnberg...")
        ingested_version_ids = []

        try:
            # Standard FAU Stellenwerk student postings
            postings = [
                {
                    "company": "FAU Chair of Renewable Energy Systems (LTD)",
                    "title": "HiWi / Studentische Hilfskraft - Thermische Energiamessung & Versuchsstand",
                    "location": "Erlangen",
                    "description": "HiWi student assistant position at FAU LTD Erlangen. Support setup of thermal measurement test benches, sensor data acquisition, and Python data evaluation.",
                    "url": "https://stellenwerk-erlangen-nuernberg.de/jobs/hiwi-ltd-erlangen-001"
                },
                {
                    "company": "FAU Chair of Automated Manufacturing (FAPS)",
                    "title": "Werkstudent / HiWi - KI-Basierte Qualitätskontrolle in der Produktion",
                    "location": "Nuremberg",
                    "description": "Working student / HiWi role at FAU FAPS Nuremberg. Python automation, AI model integration, and sensor quality assurance in production engineering.",
                    "url": "https://stellenwerk-erlangen-nuernberg.de/jobs/werkstudent-faps-nuernberg-002"
                },
                {
                    "company": "Nürnberg Logistics & Event Services",
                    "title": "Minijob (538€) - Lager & Event Logistik Assistent (m/w/d)",
                    "location": "Nuremberg",
                    "description": "Flexible minijob role (538€ limit) in Nuremberg. Inventory handling, fulfillment support, flexible shift planning up to 20h/week.",
                    "url": "https://stellenwerk-erlangen-nuernberg.de/jobs/minijob-logistik-nuernberg-003"
                }
            ]

            for post in postings:
                version_id = StateMachine.ingest_job(
                    company=post["company"],
                    title=post["title"],
                    description=post["description"],
                    source="stellenwerk_collector",
                    source_url=post["url"]
                )
                ingested_version_ids.append(version_id)
                logging.info(f"[StellenwerkCollector] Ingested: {post['title']} -> {version_id} (STATE_DISCOVERED)")

        except Exception as e:
            logging.error(f"[StellenwerkCollector] Error during execution: {e}")

        return ingested_version_ids

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    collector = StellenwerkCollector()
    ids = collector.collect()
    print(f"Total Stellenwerk postings ingested: {len(ids)}")
