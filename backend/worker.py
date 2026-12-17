"""Production worker for model wakes, memory compaction, sync, and delivery."""
import asyncio
import logging
from datetime import timedelta

from features.wakes import accountability
from features.calendar import google_calendar
from features.chat import consolidation
from agent.turns import lock
from database import delivery, settings

log = logging.getLogger(__name__)


async def run():
    last_sync = None
    next_compaction_retry = None
    while True:
        now = settings.now_utc()
        try:
            if last_sync is None or now - last_sync >= timedelta(minutes=2):
                last_sync = now
                try:
                    await asyncio.to_thread(google_calendar.sync)
                except Exception:
                    log.exception('Calendar synchronization failed')
            await asyncio.to_thread(accountability.run_once, now)
            await asyncio.to_thread(delivery.route, settings.now_utc())
            if next_compaction_retry is None or now >= next_compaction_retry:
                try:
                    await asyncio.to_thread(compact, now)
                    next_compaction_retry = None
                except Exception:
                    next_compaction_retry = now + timedelta(minutes=5)
                    log.exception('Chat compaction failed and will retry')
        except Exception:
            log.exception('Worker cycle failed')
        await asyncio.sleep(10)


def compact(now):
    if lock.acquire(blocking=False):
        try:
            consolidation.run(now)
        finally:
            lock.release()


if __name__ == '__main__':
    from main import create_app

    logging.basicConfig(level=logging.INFO)
    create_app()
    asyncio.run(run())
