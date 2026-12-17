// SPDX-License-Identifier: GPL-3.0-or-later
//
// ksystemstats plugin: GPU sensors for Qualcomm Adreno GPUs (msm driver).
//
// - usage: the share of time the GPU was busy, from the per-client GPU time
//   msm reports in /proc/<pid>/fdinfo (drm-engine-gpu), summed over all
//   programs that have the GPU open. ksystemstats runs as the user, so this
//   sees the user's programs (KWin, browsers, games), which is where the GPU
//   time goes.
// - coreFrequency: devfreq's current GPU clock.
// - temperature: the hottest of the GPU's thermal zones.
// There's no VRAM: the GPU uses system memory.

#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QFileInfo>
#include <QHash>
#include <QRegularExpression>

#include <KPluginFactory>

#include <systemstats/AggregateSensor.h>
#include <systemstats/SensorContainer.h>
#include <systemstats/SensorObject.h>
#include <systemstats/SensorPlugin.h>
#include <systemstats/SensorProperty.h>

#include <algorithm>

namespace
{
QByteArray readFile(const QString &path)
{
    QFile f(path);
    return f.open(QIODevice::ReadOnly) ? f.readAll() : QByteArray();
}

// The msm GPU's devfreq directory, e.g. /sys/class/devfreq/2c00000.gpu.
QString findDevfreq()
{
    const QDir dir(QStringLiteral("/sys/class/devfreq"));
    for (const QString &name : dir.entryList(QDir::Dirs | QDir::NoDotAndDotDot)) {
        const QString path = dir.filePath(name);
        if (name.endsWith(QLatin1String(".gpu")) && readFile(path + QStringLiteral("/device/of_node/compatible")).contains("qcom,adreno")) {
            return path;
        }
    }
    return {};
}

// "qcom,adreno-680.1\0qcom,adreno" -> "Adreno 680"
QString gpuName(const QString &devfreq)
{
    const QByteArray compatible = readFile(devfreq + QStringLiteral("/device/of_node/compatible"));
    static const QRegularExpression re(QStringLiteral("qcom,adreno-(\\d+)"));
    const auto match = re.match(QString::fromLatin1(compatible.split('\0').value(0)));
    return match.hasMatch() ? QStringLiteral("Adreno %1").arg(match.captured(1)) : QStringLiteral("Adreno");
}

// Thermal zones whose type starts with "gpu" (gpu-top, gpu-bottom, ...).
QStringList findThermalZones()
{
    QStringList zones;
    const QDir dir(QStringLiteral("/sys/class/thermal"));
    for (const QString &name : dir.entryList({QStringLiteral("thermal_zone*")}, QDir::Dirs)) {
        const QString path = dir.filePath(name);
        if (readFile(path + QStringLiteral("/type")).trimmed().startsWith("gpu")) {
            zones << path + QStringLiteral("/temp");
        }
    }
    return zones;
}
}

class AdrenoGpu : public KSysGuard::SensorObject
{
public:
    AdrenoGpu(const QString &devfreq, KSysGuard::SensorContainer *parent)
        : SensorObject(QStringLiteral("gpu0"), gpuName(devfreq), parent)
        , m_devfreq(devfreq)
        , m_thermalZones(findThermalZones())
    {
        auto nameProperty = new KSysGuard::SensorProperty(QStringLiteral("name"), QStringLiteral("Name"), name(), this);
        nameProperty->setPrefix(name());

        m_usage = new KSysGuard::SensorProperty(QStringLiteral("usage"), QStringLiteral("Usage"), 0, this);
        m_usage->setPrefix(name());
        m_usage->setMin(0);
        m_usage->setMax(100);
        m_usage->setUnit(KSysGuard::UnitPercent);

        m_frequency = new KSysGuard::SensorProperty(QStringLiteral("coreFrequency"), QStringLiteral("Frequency"), 0, this);
        m_frequency->setPrefix(name());
        m_frequency->setMin(0);
        m_frequency->setMax(readFile(m_devfreq + QStringLiteral("/max_freq")).trimmed().toDouble() / 1e6);
        m_frequency->setUnit(KSysGuard::UnitMegaHertz);

        if (!m_thermalZones.isEmpty()) {
            m_temperature = new KSysGuard::SensorProperty(QStringLiteral("temperature"), QStringLiteral("Temperature"), 0, this);
            m_temperature->setPrefix(name());
            m_temperature->setUnit(KSysGuard::UnitCelsius);
        }
    }

    void update(bool usageWanted)
    {
        m_frequency->setValue(readFile(m_devfreq + QStringLiteral("/cur_freq")).trimmed().toDouble() / 1e6);

        if (m_temperature) {
            double hottest = 0;
            for (const QString &zone : std::as_const(m_thermalZones)) {
                hottest = std::max(hottest, readFile(zone).trimmed().toDouble() / 1000.0);
            }
            m_temperature->setValue(hottest);
        }

        // Reading every program's file descriptors costs a little CPU, so only
        // do it when someone shows the usage, and at most once a second.
        if (!usageWanted) {
            m_lastNs.clear();
            m_clock.invalidate();
            return;
        }
        if (m_clock.isValid() && m_clock.elapsed() < 1000) {
            return;
        }
        const int usage = sampleUsage();
        if (usage >= 0) {
            m_usage->setValue(usage);
        }
    }

private:
    // Busy share since the last call, 0-100; -1 on the first call.
    int sampleUsage()
    {
        QHash<quint64, quint64> now;
        const QDir proc(QStringLiteral("/proc"));
        const QStringList pids = proc.entryList({QStringLiteral("[0-9]*")}, QDir::Dirs | QDir::NoDotAndDotDot);
        for (const QString &pid : pids) {
            const QString fdDir = QStringLiteral("/proc/%1/fd").arg(pid);
            const QStringList fds = QDir(fdDir).entryList(QDir::AllEntries | QDir::System | QDir::NoDotAndDotDot);
            for (const QString &fd : fds) {
                if (!QFileInfo(fdDir + QLatin1Char('/') + fd).symLinkTarget().startsWith(QLatin1String("/dev/dri/"))) {
                    continue;
                }
                bool msm = false, haveClient = false, haveNs = false;
                quint64 client = 0, ns = 0;
                const QByteArray info = readFile(QStringLiteral("/proc/%1/fdinfo/%2").arg(pid, fd));
                for (const QByteArray &line : info.split('\n')) {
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
        for (auto it = now.cbegin(); it != now.cend(); ++it) {
            // Clients that appeared since the last sample only set a baseline.
            const auto last = m_lastNs.constFind(it.key());
            if (last != m_lastNs.cend() && it.value() >= last.value()) {
                busy += it.value() - last.value();
            }
        }
        m_lastNs = now;

        if (elapsedNs <= 0) {
            return -1;
        }
        return std::clamp(int(busy * 100 / quint64(elapsedNs)), 0, 100);
    }

    const QString m_devfreq;
    const QStringList m_thermalZones;
    KSysGuard::SensorProperty *m_usage = nullptr;
    KSysGuard::SensorProperty *m_frequency = nullptr;
    KSysGuard::SensorProperty *m_temperature = nullptr;
    QHash<quint64, quint64> m_lastNs;
    QElapsedTimer m_clock;
};

// "All GPUs", as in Plasma's plugin; System Monitor's overview uses it.
class AllGpus : public KSysGuard::SensorObject
{
public:
    explicit AllGpus(KSysGuard::SensorContainer *parent)
        : SensorObject(QStringLiteral("all"), QStringLiteral("All GPUs"), parent)
    {
        auto usage = new KSysGuard::AggregateSensor(this, QStringLiteral("usage"), QStringLiteral("All GPUs Usage"), 0);
        usage->setShortName(QStringLiteral("Usage"));
        usage->setMatchSensors(QRegularExpression(QStringLiteral("^(?!all).*$")), QStringLiteral("usage"));
        usage->setAggregateFunction([usage](const QVariant &first, const QVariant &second) {
            return QVariant::fromValue(first.toDouble() + second.toDouble() / std::max(1, usage->matchCount()));
        });
        usage->setUnit(KSysGuard::UnitPercent);
        usage->setMax(100);
    }
};

class AdrenoGpuPlugin : public KSysGuard::SensorPlugin
{
    Q_OBJECT

public:
    AdrenoGpuPlugin(QObject *parent, const QVariantList &args)
        : SensorPlugin(parent, args)
    {
        auto container = new KSysGuard::SensorContainer(QStringLiteral("gpu"), QStringLiteral("GPU"), this);
        const QString devfreq = findDevfreq();
        if (devfreq.isEmpty()) {
            return; // not an Adreno system: an empty GPU section, like the stock plugin without GPUs
        }
        m_gpu = new AdrenoGpu(devfreq, container);
        m_all = new AllGpus(container);
    }

    QString providerName() const override
    {
        return QStringLiteral("gpu");
    }

    void update() override
    {
        if (m_gpu) {
            m_gpu->update(m_gpu->isSubscribed() || m_all->isSubscribed());
        }
    }

private:
    AdrenoGpu *m_gpu = nullptr;
    AllGpus *m_all = nullptr;
};

K_PLUGIN_CLASS_WITH_JSON(AdrenoGpuPlugin, "metadata.json")

#include "adrenogpu.moc"
