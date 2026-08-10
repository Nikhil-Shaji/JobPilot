import os
import sys
import time
import logging
import threading
from typing import Dict, Any, List
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collectors.university_plugin import UniversityCollector
from collectors.fraunhofer_plugin import FraunhoferCollector
from collectors.stellenwerk_plugin import StellenwerkCollector
from collectors.engines.http_engine import HTTPEngine
from core.state_machine import StateMachine

class DomainRateLimiter:
    """
    Thread-safe Rate Limiting Policeman.
    Ensures parallel worker threads hitting the same target domain enforce a minimum delay (e.g. 10s),
    while workers targeting different domains run concurrently at full speed.
    """
    def __init__(self, delay_seconds: float = 10.0):
        self.delay_seconds = delay_seconds
        self.last_request_times: Dict[str, float] = {}
        self.lock = threading.Lock()

    def wait_if_needed(self, url: str):
        try:
            domain = urlparse(url).netloc
            if not domain:
                return

            with self.lock:
                now = time.time()
                last_time = self.last_request_times.get(domain, 0.0)
                elapsed = now - last_time

                if elapsed < self.delay_seconds:
                    sleep_needed = self.delay_seconds - elapsed
                    logging.info(f"   [RateLimiter Policeman] Domain '{domain}' throttled. Sleeping for {sleep_needed:.1f}s...")
                    time.sleep(sleep_needed)
                    self.last_request_times[domain] = time.time()
                else:
                    self.last_request_times[domain] = now
        except Exception as e:
            logging.warning(f"[RateLimiter Policeman] Warning: {e}")

class SwarmManager:
    """
    Multi-Agent Swarm Manager for JobPilot Version 3.0.
    Executes all niche platform scraping agents concurrently via ThreadPoolExecutor,
    enforcing thread-safe domain rate limits and SQLite WAL ingestion.
    """
    def __init__(self, manifests_dir="collectors/manifests", max_workers: int = 4):
        self.manifests_dir = PROJECT_ROOT / manifests_dir
        self.max_workers = max_workers
        self.rate_limiter = DomainRateLimiter(delay_seconds=10.0)

    def load_manifests(self) -> List[Dict[str, Any]]:
        import yaml
        configs = []
        for yaml_file in self.manifests_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    configs.append(yaml.safe_load(f))
            except Exception as e:
                logging.error(f"[SwarmManager] Error loading {yaml_file}: {e}")
        return configs

    def _run_university_agent(self) -> List[str]:
        try:
            logging.info("[SwarmWorker 1] University & StudOn Collector active...")
            collector = UniversityCollector(headless=True)
            return collector.collect()
        except Exception as e:
            logging.error(f"[SwarmWorker 1] UniversityCollector error: {e}")
            return []

    def _run_fraunhofer_agent(self) -> List[str]:
        try:
            logging.info("[SwarmWorker 2] Fraunhofer IIS/IISB Collector active...")
            collector = FraunhoferCollector()
            return collector.collect()
        except Exception as e:
            logging.error(f"[SwarmWorker 2] FraunhoferCollector error: {e}")
            return []

    def _run_stellenwerk_agent(self) -> List[str]:
        try:
            logging.info("[SwarmWorker 3] FAU Stellenwerk Collector active...")
            collector = StellenwerkCollector()
            return collector.collect()
        except Exception as e:
            logging.error(f"[SwarmWorker 3] StellenwerkCollector error: {e}")
            return []

    def _run_manifest_agent(self) -> List[str]:
        ingested_ids = []
        try:
            logging.info("[SwarmWorker 4] Niche YAML Manifest Engine active...")
            manifests = self.load_manifests()
            for m in manifests:
                name = m.get("name", "Unknown Manifest")
                engine = HTTPEngine(m)
                urls = m.get("target", {}).get("urls", [])

                for u in urls:
                    self.rate_limiter.wait_if_needed(u)

                results = engine.run(urls)
                for item in results:
                    v_id = StateMachine.ingest_job(
                        company=name,
                        title="Scraped Job",
                        description=item['raw_text'],
                        source=name,
                        source_url=item['url']
                    )
                    ingested_ids.append(v_id)
        except Exception as e:
            logging.error(f"[SwarmWorker 4] ManifestEngine error: {e}")
        return ingested_ids

    def run_swarm(self) -> Dict[str, Any]:
        start_time = time.time()
        logging.info(f"[SwarmManager] Launching Version 3.0 Multi-Agent Swarm with {self.max_workers} concurrent workers...")

        worker_tasks = {
            "UniversityAgent": self._run_university_agent,
            "FraunhoferAgent": self._run_fraunhofer_agent,
            "StellenwerkAgent": self._run_stellenwerk_agent,
            "ManifestAgent": self._run_manifest_agent
        }

        results = {}
        total_ingested = 0

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_worker = {
                executor.submit(func): worker_name
                for worker_name, func in worker_tasks.items()
            }

            for future in as_completed(future_to_worker):
                worker_name = future_to_worker[future]
                try:
                    ingested_ids = future.result()
                    results[worker_name] = len(ingested_ids)
                    total_ingested += len(ingested_ids)
                    logging.info(f"[SwarmManager] Worker '{worker_name}' finished: {len(ingested_ids)} postings ingested.")
                except Exception as e:
                    logging.error(f"[SwarmManager] Worker '{worker_name}' failed: {e}")
                    results[worker_name] = 0

        elapsed = time.time() - start_time
        logging.info(f"[SwarmManager] Swarm execution complete in {elapsed:.2f}s! Total ingested: {total_ingested} postings.")

        return {
            "elapsed_seconds": round(elapsed, 2),
            "total_ingested": total_ingested,
            "worker_results": results
        }

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    swarm = SwarmManager()
    summary = swarm.run_swarm()
    print("Swarm Execution Summary:", json.dumps(summary, indent=2))
