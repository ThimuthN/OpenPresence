"""Bound app-owned model work; never queue requests behind an occupied engine."""
from contextlib import contextmanager
from threading import Lock


class ModelBusy(RuntimeError):
    pass


class ModelAdmission:
    """One app-owned upstream workload, including downloads and embeddings.

    A nonblocking, process-wide lock works across HTTP event loops and native
    threads. It is not a reservation of the upstream daemon or its GPU.
    """
    def __init__(self):
        self._lock = Lock()
        self._operation = None

    @contextmanager
    def claim(self, operation):
        if not self._lock.acquire(blocking=False):
            raise ModelBusy('The AI engine is busy with another request. Wait for it to finish or stop it, then retry.')
        try:
            self._operation = operation
            yield
        finally:
            self._operation = None
            self._lock.release()

    def status(self):
        return {'busy': self._lock.locked(), 'operation': self._operation}


model_admission = ModelAdmission()
