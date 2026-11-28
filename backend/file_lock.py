"""Persistent OS-backed file locks shared by local writers."""

import errno
import os
import time
from pathlib import Path


class FileLock:
    def __init__(self, path):
        self.path = Path(path)
        self._file = None

    def acquire(self, blocking=True):
        if self._file is not None:
            return self
        self.path.parent.mkdir(parents=True, exist_ok=True)
        stream = self.path.open("a+b")
        try:
            if os.fstat(stream.fileno()).st_size == 0:
                stream.write(b"\0")
                stream.flush()
            if os.name == "nt":
                import msvcrt

                while True:
                    stream.seek(0)
                    try:
                        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                        break
                    except OSError as error:
                        if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                            raise
                        if not blocking:
                            raise BlockingIOError(error.errno, "File is locked", str(self.path)) from error
                        time.sleep(0.05)
            else:
                import fcntl

                flags = fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB)
                fcntl.flock(stream.fileno(), flags)
        except BaseException:
            stream.close()
            raise
        self._file = stream
        return self

    def release(self):
        if self._file is not None:
            # Closing the descriptor releases the OS lock, even after an error.
            self._file.close()
            self._file = None

    def __enter__(self):
        return self.acquire()

    def __exit__(self, exc_type, exc_value, traceback):
        self.release()
