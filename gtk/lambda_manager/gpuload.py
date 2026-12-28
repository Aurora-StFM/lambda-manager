# SPDX-License-Identifier: GPL-3.0-or-later
"""GPU load from the DRM per-client counters in /proc/*/fdinfo.

The msm driver reports, for every open DRM file, the GPU time its client has
used ("drm-engine-gpu: <ns> ns"). The busy share between two samples is the
sum of the increases over the time between them.
"""

import os
import time

from . import sysfs


class GpuLoad:
    def __init__(self):
        self._last = {}
        self._clock = None

    def sample(self):
        """Percent busy since the last call; -1 until there is a baseline."""
        now = {}
        proc = sysfs.path("/proc")
        try:
            pids = [p for p in os.listdir(proc) if p.isdigit()]
        except OSError:
            pids = []
        for pid in pids:
            fd_dir = os.path.join(proc, pid, "fd")
            try:
                fds = os.listdir(fd_dir)
            except OSError:
                continue
            for fd in fds:
                try:
                    if not os.readlink(os.path.join(fd_dir, fd)).startswith("/dev/dri/"):
                        continue
                    with open(os.path.join(proc, pid, "fdinfo", fd), "rb") as f:
                        info = f.read().decode("ascii", "replace")
                except OSError:
                    continue
                fields = {}
                for line in info.splitlines():
                    key, sep, value = line.partition(":")
                    if sep:
                        fields[key.strip()] = value.strip()
                if fields.get("drm-driver") != "msm":
                    continue
                try:
                    client = int(fields["drm-client-id"])
                    ns = int(fields["drm-engine-gpu"].split()[0])
                except (KeyError, ValueError, IndexError):
                    continue
                # One client can be open through several file descriptors.
                now[client] = ns

        t = time.monotonic_ns()
        elapsed = t - self._clock if self._clock is not None else 0
        self._clock = t

        busy = 0
        any_client = False
        for client, ns in now.items():
            last = self._last.get(client)
            if last is not None and ns >= last:
                busy += ns - last
                any_client = True
        self._last = now

        if elapsed <= 0:
            return -1
        if not any_client:
            return -1 if not now else 0
        return max(0, min(100, busy * 100 // elapsed))
