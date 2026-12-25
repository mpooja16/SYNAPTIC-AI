"""Run research intent and causal stages against a remote coordinator."""
import argparse
import json
import logging
from threading import Event, Thread
from time import perf_counter, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .agents import IntentAgent, CausalAgent
from .models import Proposal

log = logging.getLogger(__name__)


def post(base, path, payload=None):
    request = Request(base.rstrip("/") + "/api/remote/" + path,
                      data=json.dumps(payload or {}).encode("utf8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def process_one(base):
    job = post(base, "claim")
    if job is None:
        return False
    stop = Event()
    def heartbeat():
        while not stop.wait(15):
            try:
                post(base, job["id"] + "/renew", {"token": job["token"]})
            except (OSError, ValueError):
                log.exception("Remote lease renewal failed")
                return
    thread = Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        proposal = Proposal.model_validate(job["proposal"])
        start = perf_counter()
        intent = IntentAgent().run(proposal)
        intent_ms = (perf_counter() - start) * 1000
        start = perf_counter()
        causal = CausalAgent().run(proposal)
        causal_ms = (perf_counter() - start) * 1000
        post(base, job["id"] + "/complete", {"token": job["token"], "intent": intent,
             "causal": causal, "intent_ms": intent_ms, "causal_ms": causal_ms})
    finally:
        stop.set()
        thread.join(timeout=2)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coordinator", required=True, help="Coordinator base URL")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--poll", type=float, default=2)
    args = parser.parse_args()
    if args.poll <= 0:
        parser.error("--poll must be positive")
    logging.basicConfig(level=logging.INFO)
    try:
        while True:
            try:
                worked = process_one(args.coordinator)
            except (OSError, ValueError, KeyError):
                log.exception("Remote worker cycle failed")
                if args.once:
                    raise
                worked = False
            if args.once:
                return
            if not worked:
                sleep(args.poll)
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
