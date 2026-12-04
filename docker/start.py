"""Supervise the three local services and stop them together on exit."""
import os
import signal
import subprocess
import sys
import time


def commands(device):
    return [
        ['muscriptor', 'serve', '--model', 'medium', '--device', device, '--port', '8222'],
        [sys.executable, '/app/prototype/techniques/server.py'],
        ['node', '/app/prototype/muscriptor-server.cjs'],
    ]


def main():
    import torch
    device = os.environ.get('MUSIC_DEVICE', 'cuda')
    if device == 'cuda' and not torch.cuda.is_available():
        print('NVIDIA GPU unavailable. Enable Docker Desktop WSL2 and update the NVIDIA driver.', flush=True)
        return 1
    if device not in ('cpu', 'cuda'):
        print('Unsupported device; this package targets NVIDIA CUDA.', flush=True)
        return 1
    os.environ['TECHNIQUE_DEVICE'] = device
    children = []
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        for command in commands(device):
            children.append(subprocess.Popen(command))
        print('Open http://127.0.0.1:4181 after model initialization. First startup may download weights.', flush=True)
        while not stopping:
            for child in children:
                if child.poll() is not None:
                    print('A local service exited; stopping the container. Check logs and model access.', flush=True)
                    return 1
            time.sleep(0.5)
        return 0
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        deadline = time.monotonic() + 30
        for child in children:
            try:
                child.wait(timeout=max(0.1, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == '__main__':
    sys.exit(main())
