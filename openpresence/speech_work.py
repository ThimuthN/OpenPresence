"""Bound CPU speech work without queuing abandoned browser requests."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import threading


class SpeechBusy(RuntimeError):
    """An earlier operation still owns this engine's work slot."""


class SpeechWorker:
    def __init__(self, name):
        self._slot = threading.BoundedSemaphore(1)
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix=name)

    async def run(self, operation, *args):
        # Acquire before submission: no executor backlog. A cancellation of
        # the awaiting coroutine must not release a running native operation.
        if not self._slot.acquire(blocking=False):
            raise SpeechBusy('Voice engine is still busy. Wait for the previous operation to finish, then retry.')
        try:
            future = self._executor.submit(operation, *args)
        except BaseException:
            self._slot.release()
            raise
        future.add_done_callback(lambda _: self._slot.release())
        return await asyncio.wrap_future(future)


synthesis_worker = SpeechWorker('openpresence-tts')
transcription_worker = SpeechWorker('openpresence-stt')
