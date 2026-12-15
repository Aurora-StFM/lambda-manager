// SPDX-License-Identifier: GPL-3.0-or-later

#include "gpuload.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>

#include <algorithm>

int GpuLoad::sample()
{
    QHash<quint64, quint64> now;
    const QDir proc(QStringLiteral("/proc"));
    const QStringList pids = proc.entryList({QStringLiteral("[0-9]*")}, QDir::Dirs | QDir::NoDotAndDotDot);
    for (const QString &pid : pids) {
        const QString fdDir = QStringLiteral("/proc/%1/fd").arg(pid);
        const QStringList fds = QDir(fdDir).entryList(QDir::AllEntries | QDir::System | QDir::NoDotAndDotDot);
        for (const QString &fd : fds) {
            // Only DRM device files (/dev/dri/card0, /dev/dri/renderD128).
            if (!QFileInfo(fdDir + QLatin1Char('/') + fd).symLinkTarget().startsWith(QStringLiteral("/dev/dri/"))) {
                continue;
            }
            QFile info(QStringLiteral("/proc/%1/fdinfo/%2").arg(pid, fd));
            if (!info.open(QIODevice::ReadOnly)) {
                continue;
            }
            bool msm = false;
            quint64 client = 0, ns = 0;
            bool haveClient = false, haveNs = false;
            for (const QByteArray &line : info.readAll().split('\n')) {
                const int colon = line.indexOf(':');
                if (colon < 0) {
                    continue;
                }
                const QByteArray key = line.left(colon);
                const QByteArray value = line.mid(colon + 1).trimmed();
                if (key == "drm-driver") {
                    msm = value == "msm";
                } else if (key == "drm-client-id") {
                    client = value.toULongLong(&haveClient);
                } else if (key == "drm-engine-gpu") {
                    ns = value.split(' ').value(0).toULongLong(&haveNs);
                }
            }
            // One client can be open through several file descriptors.
            if (msm && haveClient && haveNs) {
                now.insert(client, ns);
            }
        }
    }

    const qint64 elapsedNs = m_clock.isValid() ? m_clock.nsecsElapsed() : 0;
    m_clock.restart();

    quint64 busy = 0;
    bool any = false;
    for (auto it = now.cbegin(); it != now.cend(); ++it) {
        // Clients that appeared since the last sample only set a baseline.
        const auto last = m_lastNs.constFind(it.key());
        if (last != m_lastNs.cend() && it.value() >= last.value()) {
            busy += it.value() - last.value();
            any = true;
        }
    }
    m_lastNs = now;

    if (!any || elapsedNs <= 0) {
        return now.isEmpty() || elapsedNs <= 0 ? -1 : 0;
    }
    return std::clamp(int(busy * 100 / quint64(elapsedNs)), 0, 100);
}
