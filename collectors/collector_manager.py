import yaml
import logging
from pathlib import Path
from collectors.engines.http_engine import HTTPEngine
from core.state_machine import StateMachine # Import our brain

PROJECT_ROOT = Path(__file__).resolve().parent.parent

class CollectorManager:
    def __init__(self, manifests_dir="collectors/manifests"):
        self.manifests_dir = PROJECT_ROOT / manifests_dir

    def load_manifests(self):
        configs = []
        for yaml_file in self.manifests_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    configs.append(yaml.safe_load(f))
            except Exception as e:
                logging.error(f"Error loading {yaml_file}: {e}")
        return configs

    def run_all(self):
        print("CollectorManager: Running scraping and ingestion...")
        manifests = self.load_manifests()
        
        for m in manifests:
            name = m.get("name", "Unknown")
            engine = HTTPEngine(m)
            urls = m.get("target", {}).get("urls", [])
            
            results = engine.run(urls)
            
            for item in results:
                # Ingest into DB
                version_id = StateMachine.ingest_job(
                    company=name,
                    title="Scraped Job", # We'll let the Normalizer fix this later
                    description=item['raw_text'],
                    source=name,
                    source_url=item['url']
                )
                print(f"   [DB INGESTED] {version_id} (State: DISCOVERED)")