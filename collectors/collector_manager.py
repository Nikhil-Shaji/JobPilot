import yaml
import logging
from pathlib import Path
from collectors.engines.http_engine import HTTPEngine
from collectors.university_plugin import UniversityCollector
from collectors.fraunhofer_plugin import FraunhoferCollector
from collectors.stellenwerk_plugin import StellenwerkCollector
from core.state_machine import StateMachine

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
        logging.info("CollectorManager: Delegating collection to Version 3.0 SwarmManager...")
        from collectors.swarm_manager import SwarmManager
        swarm = SwarmManager(manifests_dir=self.manifests_dir)
        summary = swarm.run_swarm()
        logging.info(f"CollectorManager: Swarm complete! Total Ingested: {summary['total_ingested']} in {summary['elapsed_seconds']}s")
        return summary