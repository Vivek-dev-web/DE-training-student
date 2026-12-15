"""Day 49: replay one day of clickstream into a Fabric eventstream (custom endpoint, Event Hub protocol).

    pip install azure-eventhub
    python labs/day49/replay.py --file data/cartwise_data/clickstream/events_2026-09-28.jsonl \
        --connection-string "$EVENTSTREAM_CONN" --speed 50

The connection string comes from the eventstream's custom endpoint source (Keys tab, Event Hub protocol).
Keep it in an environment variable; never commit it.
--speed 50 plays 50 seconds of event time per real second.
--dry-run prints what would be sent without connecting.
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime


def read_events(path: str) -> tuple[list[dict], int]:
    events, bad = [], 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                bad += 1  # the same malformed lines the week 1 validator reports
    events.sort(key=lambda e: e["event_ts"])
    return events, bad


def ts(event: dict) -> float:
    return datetime.fromisoformat(event["event_ts"].replace("Z", "+00:00")).timestamp()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", required=True)
    p.add_argument("--connection-string", default=os.environ.get("EVENTSTREAM_CONN"))
    p.add_argument("--eventhub-name", default=None, help="EntityPath, if not in the connection string")
    p.add_argument("--speed", type=float, default=50.0)
    p.add_argument("--batch-seconds", type=float, default=1.0, help="send one batch per this much real time")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)

    events, bad = read_events(args.file)
    print(f"{len(events)} valid events, {bad} malformed lines skipped")
    if not events:
        return 1

    producer = None
    if not args.dry_run:
        if not args.connection_string:
            print("Set --connection-string or EVENTSTREAM_CONN", file=sys.stderr)
            return 2
        from azure.eventhub import EventData, EventHubProducerClient

        producer = EventHubProducerClient.from_connection_string(
            args.connection_string, eventhub_name=args.eventhub_name
        )

    start_event, start_real = ts(events[0]), time.monotonic()
    sent, i = 0, 0
    try:
        while i < len(events):
            horizon = (time.monotonic() - start_real + args.batch_seconds) * args.speed
            due = []
            while i < len(events) and ts(events[i]) - start_event <= horizon:
                due.append(events[i])
                i += 1
            if due and producer is not None:
                batch = producer.create_batch()
                for e in due:
                    try:
                        batch.add(EventData(json.dumps(e)))
                    except ValueError:  # batch full: send it and start a new one
                        producer.send_batch(batch)
                        batch = producer.create_batch()
                        batch.add(EventData(json.dumps(e)))
                producer.send_batch(batch)
            sent += len(due)
            if due:
                print(f"sent {sent:>6}/{len(events)}  event time {due[-1]['event_ts']}")
            if not args.dry_run:
                time.sleep(args.batch_seconds)
            elif not due:
                start_real -= args.batch_seconds  # dry run: jump ahead instead of waiting
    finally:
        if producer is not None:
            producer.close()
    print(f"done: {sent} events sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
