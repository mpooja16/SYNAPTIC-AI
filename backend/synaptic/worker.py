"""Run a local evaluation worker: python -m synaptic.worker."""
import argparse
import logging
from threading import Event, Thread
import time
from uuid import uuid4

from . import jobs, store
from .agents import evaluate
from .models import Proposal

log = logging.getLogger(__name__)


def process_one(worker_id=None):
    if worker_id:
        jobs.touch_worker(worker_id)
    job = jobs.claim()
    if job is None:
        return False
    stop = Event()

    def heartbeat():
        while not stop.wait(jobs.LEASE_SECONDS / 3):
            try:
                if worker_id:
                    jobs.touch_worker(worker_id)
                if not jobs.renew(job["id"], job["token"]):
                    return
            except Exception:
                log.exception("Lease renewal failed")
                return

    thread = Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        proposal = Proposal.model_validate(job["proposal"])
        result = evaluate(proposal, store.resource_exists(proposal.target_resource))
        if not jobs.complete(job, result):
            log.warning("Discarded result for expired job %s", job["id"])
    except Exception as exc:
        log.exception("Evaluation job failed")
        jobs.fail(job, type(exc).__name__)
    finally:
        stop.set()
        thread.join(timeout=2)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Process at most one job")
    parser.add_argument("--poll", type=float, default=1, help="Idle polling interval in seconds")
    args = parser.parse_args()
    if args.poll <= 0:
        parser.error("--poll must be positive")
    logging.basicConfig(level=logging.INFO)
    worker_id = str(uuid4())
    try:
        while True:
            try:
                worked = process_one(worker_id)
            except Exception:
                log.exception("Worker cycle failed")
                if args.once:
                    raise
                worked = False
            if args.once:
                return
            if not worked:
                time.sleep(args.poll)
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
