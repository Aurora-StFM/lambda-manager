// SPDX-License-Identifier: GPL-3.0-or-later
// GPU load from the DRM per-client usage counters.
//
// The msm driver has no "GPU busy" file in sysfs. Instead every open DRM
// file reports how long its jobs have run on the GPU, in
// /proc/<pid>/fdinfo/<fd>: "drm-engine-gpu: <ns> ns" (with "drm-driver: msm"
// and a "drm-client-id" per open context). nvtop reads the same counters.
// The load is the GPU time all clients used since the last sample, divided
// by the time that passed. Only processes this user can read are counted;
// the compositor (kwin) and the user's apps are, which is nearly all of it.

#pragma once

#include <QElapsedTimer>
#include <QHash>
#include <QString>

class GpuLoad
{
public:
    // Percent busy since the previous call, or -1 when no client was found
    // or on the first call.
    int sample();

private:
    QHash<quint64, quint64> m_lastNs; // drm-client-id -> drm-engine-gpu ns
    QElapsedTimer m_clock;
};
