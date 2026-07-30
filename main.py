import sys
import os
import time
import logging
from typing import Any

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import init_db, execute_query
from core.state_machine import StateMachine, STATE_DISCOVERED
from collectors.collector_manager import CollectorManager
from pipeline.normalizer import Normalizer


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(message)s"
)


def process_discovered_jobs():
    """
    Poll for raw jobs in DISCOVERED state
    and normalize them using Gemini.
    """

    try:
        normalizer = Normalizer()
    except ValueError as e:
        logging.error(e)
        return

    # Fetch jobs currently in DISCOVERED state
    jobs = StateMachine.get_jobs_in_state(
        STATE_DISCOVERED,
        limit=5
    )

    # Ensure jobs is a valid list
    if not isinstance(jobs, list) or not jobs:
        logging.info("No new jobs to normalize.")
        return

    for row in jobs:
        # Help Pylance understand database row usage
        job_row: Any = row

        try:
            version_id = str(job_row["version_id"])

            # Fetch raw description
            job_data: Any = execute_query(
                """
                SELECT raw_description 
                FROM job_versions 
                WHERE version_id = ?
                """,
                (version_id,),
                fetch_one=True
            )

            if not job_data:
                logging.warning(
                    f"No raw description found for {version_id}"
                )
                continue

            desc = str(job_data["raw_description"])

            # Normalize job
            normalizer.normalize(
                version_id,
                desc
            )

            logging.info(
                f"Normalized job version {version_id}"
            )

        except Exception as e:
            logging.exception(
                f"Failed processing job: {e}"
            )


def main_loop():
    """
    Main daemon loop.
    """

    print("Starting JobPilot Daemon...")

    # Initialize database
    init_db()

    # Run collectors once at startup
    try:
        manager = CollectorManager()
        manager.run_all()

    except Exception as e:
        logging.exception(
            f"Collector startup failed: {e}"
        )

    # Continuous processing loop
    try:
        while True:

            # DISCOVERED -> NORMALIZED
            process_discovered_jobs()

            logging.info(
                "Cycle complete. Sleeping for 30 seconds "
                "(Press Ctrl+C to stop)..."
            )

            time.sleep(30)

    except KeyboardInterrupt:
        print("\nDaemon shutting down gracefully.")


if __name__ == "__main__":
    main_loop()