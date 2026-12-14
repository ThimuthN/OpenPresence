"""Optional Windows worker. One request at a time, isolated binary pipes, no listener."""
import asyncio
import codecs
from contextlib import aclosing
import os
import struct
import subprocess

from anyio import CancelScope


def read_packet(pipe):
    header = pipe.read(4)
    if len(header) != 4:
        raise RuntimeError('Local model stopped.')
    size, = struct.unpack('<I', header)
    if size > 4096:
        raise RuntimeError('Invalid local model frame.')
    data = pipe.read(size)
    if len(data) != size:
        raise RuntimeError('Incomplete local model frame.')
    return data


def send_prompt(pipe, prompt):
    pipe.write(struct.pack('<I', len(prompt)) + prompt)
    pipe.flush()


def _drain(pipe):
    for _ in range(385):
        if not read_packet(pipe):
            return True
    return False


class Resident:
    def __init__(self):
        self.process = None
        self.lock = asyncio.Lock()
        self.extended = False
        self.interruptible = False
        self.reset_done = None
        self.state = 'loading'

    def close(self):
        proc, self.process = self.process, None
        self.state = 'off'
        if proc:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdin.close()
            proc.stdout.close()

    async def prepare(self, root, verify, mode):
        async with self.lock:
            if self.process is not None:
                return
            self.state = 'loading'
            try:
                await asyncio.to_thread(verify)
                env = {key: os.environ[key] for key in ('SystemRoot', 'WINDIR', 'TEMP', 'TMP',
                       'LOCALAPPDATA', 'USERPROFILE') if key in os.environ}
                env['PATH'] = os.path.join(env['SystemRoot'], 'System32')
                if mode == 'cpu':
                    env['GGML_VK_VISIBLE_DEVICES'] = ''
                self.process = subprocess.Popen(
                    [root.parent / 'native' / 'bin' / 'op-text.exe', mode], cwd=root, env=env,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                async with asyncio.timeout(180):
                    hello = await asyncio.to_thread(read_packet, self.process.stdout)
                    self.interruptible = hello == b'ready-v3'
                    self.extended = self.interruptible or hello == b'ready-v2'
                    if not self.extended and hello != b'ready':
                        raise RuntimeError('Local model did not confirm startup.')
                self.state = 'ready'
            finally:
                if self.state != 'ready':
                    self.close()

    async def _reset(self, proc, pending):
        # Hold the request lock until the old reply ends AND the subsequent
        # reset is acknowledged. Completion may have raced the stop request.
        with CancelScope(shield=True):
            try:
                async with asyncio.timeout(1.5):
                    await asyncio.to_thread(send_prompt, proc.stdin, b'')
                    if pending is not None and not await pending:
                        ended = True
                    else:
                        ended = await asyncio.to_thread(_drain, proc.stdout)
                    return ended and await asyncio.to_thread(read_packet, proc.stdout) == b'reset'
            except (TimeoutError, OSError, RuntimeError, ValueError):
                return False

    async def stream(self, prompt, fallback):
        # Wait for the one running preload. Larger contexts retain the original runtime.
        async with self.lock:
            proc = self.process
            if proc is None or proc.poll() is not None or len(prompt) > (16384 if self.extended else 3584):
                if proc and proc.poll() is not None:
                    self.close()
                async with aclosing(fallback()) as response:
                    async for token in response:
                        yield token
                return
            complete = False
            decoding = False
            pending = None
            try:
                await asyncio.to_thread(send_prompt, proc.stdin, prompt)
                # v2 acknowledges long prompts after tokenization, before decoding.
                if len(prompt) > 3584:
                    admission = await asyncio.to_thread(read_packet, proc.stdout)
                    if admission == b'overflow':
                        complete = True
                        async with aclosing(fallback()) as response:
                            async for token in response:
                                yield token
                        return
                    if admission != b'fit':
                        raise RuntimeError('Invalid local model admission.')
                decoding = True
                decoder = codecs.getincrementaldecoder('utf-8')('replace')
                for _ in range(385):
                    # A thread already reading a pipe cannot be cancelled. Retain
                    # ownership of that one read so reset never races another reader.
                    pending = asyncio.get_running_loop().run_in_executor(None, read_packet, proc.stdout)
                    part = await asyncio.shield(pending)
                    pending = None
                    complete = not part
                    text = decoder.decode(part, final=complete)
                    if text:
                        yield text
                    if complete:
                        return
                raise RuntimeError('Local reply exceeded its limit.')
            except (GeneratorExit, asyncio.CancelledError):
                if self.interruptible and decoding and not complete:
                    self.reset_done = asyncio.get_running_loop().create_future()
                    try:
                        complete = await self._reset(proc, pending)
                    finally:
                        self.reset_done.set_result(None)
                        self.reset_done = None
                raise
            finally:
                # Never let an abandoned response become the next user's answer.
                if not complete:
                    self.close()
