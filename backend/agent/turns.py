"""Serialize foreground/background turns across threads and WSGI/worker processes."""
import fcntl
from pathlib import Path
from threading import Lock

import config


class TurnLock:
    def __init__(self):
        self._thread_lock = Lock()
        self._file = None

    def acquire(self, blocking=True):
        if not self._thread_lock.acquire(blocking=blocking):
            return False
        handle = None
        try:
            handle = Path(str(config.DATABASE) + '.agent.lock').open('a')
            flags = fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB)
            try:
                fcntl.flock(handle, flags)
            except BlockingIOError:
                handle.close()
                self._thread_lock.release()
                return False
            self._file = handle
            return True
        except BaseException:
            if handle is not None:
                handle.close()
            self._thread_lock.release()
            raise

    def release(self):
        try:
            self._file.close()  # Closing releases flock, including on process exit.
            self._file = None
        finally:
            self._thread_lock.release()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *args):
        self.release()


lock = TurnLock()
