import logging
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))  # permet "python mlflow_tracking/scheduler.py"

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from models.train_xgboost import train_and_track
from mlflow_tracking.experiments import (sync_runs_to_sql)

LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True,exist_ok=True)

LOG_PATH = LOG_DIR / "scheduler.log"

logging.basicConfig(

    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    ),

    handlers=[
        logging.FileHandler(LOG_PATH,encoding="utf-8"),
        logging.StreamHandler()

    ]

)

logger = logging.getLogger(__name__)
def run_training_job():
    start_time = datetime.now()
    logger.info("======================================")
    logger.info("Début du réentraînement XGBoost")

    try:
        model, metrics = train_and_track(
            experiment_name="td20-energy",
            test_size=0.2)

        logger.info("Entraînement terminé.")

        for metric_name, metric_value in metrics.items():
            logger.info(
                "%s : %s",
                metric_name,
                metric_value
            )

        sync_runs_to_sql(experiment_name="td20-energy")
        duration = (
            datetime.now() - start_time).total_seconds()

        logger.info("Durée totale : %.2f secondes",duration)

        logger.info("Réentraînement réussi.")
        return model, metrics

    except Exception:

        logger.exception("Erreur pendant le réentraînement.")
        raise

def create_scheduler():
    scheduler = BlockingScheduler(
        timezone="Europe/Paris",
        job_defaults={
            "coalesce": True,
            "max_instances": 1,
            "misfire_grace_time": 3600})
    scheduler.add_job(
        run_training_job,
        trigger=CronTrigger(
            hour=3,
            minute=0,
            timezone="Europe/Paris"),

        id="daily_xgboost_training",
        name="Réentraînement quotidien XGBoost",
        replace_existing=True)

    return scheduler

def start_scheduler():
    scheduler = create_scheduler()
    logger.info("Scheduler démarré.")
    logger.info("Prochain entraînement : tous les jours à 03:00.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Arrêt du scheduler.")
        scheduler.shutdown()


if __name__ == "__main__":

    start_scheduler()