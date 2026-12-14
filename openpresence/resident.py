"""Optional Windows worker. One request at a time, isolated binary pipes, no listener."""
import asyncio
import codecs
from contextlib import aclosing
import os
import struct
import subprocess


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


class Resident:
    def __init__(self):
        self.process = None
        self.lock = asyncio.Lock()
        self.extended = False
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
                    self.extended = hello == b'ready-v2'
                    if not self.extended and hello != b'ready':
                        raise RuntimeError('Local model did not confirm startup.')
                self.state = 'ready'
            finally:
                if self.state != 'ready':
                    self.close()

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
                decoder = codecs.getincrementaldecoder('utf-8')('replace')
                for _ in range(385):
                    part = await asyncio.to_thread(read_packet, proc.stdout)
                    text = decoder.decode(part, final=not part)
                    if text:
                        yield text
                    if not part:
                        complete = True
                        return
                raise RuntimeError('Local reply exceeded its limit.')
            finally:
                # Never let an abandoned response become the next user's answer.
                if not complete:
                    self.close()
