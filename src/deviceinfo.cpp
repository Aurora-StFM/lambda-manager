// SPDX-License-Identifier: GPL-3.0-or-later

#include "deviceinfo.h"
#include "sysfs.h"

#include <cmath>

#include <QClipboard>
#include <QGuiApplication>
#include <QRegularExpression>
#include <QSysInfo>

#include <KAuth/Action>
#include <KAuth/ExecuteJob>

namespace
{
// "kernel-spx-6.18.3-20.aarch64" -> "6.18.3-20"; empty if not installed.
QString packageVersion(const QString &name)
{
    const QString v = Sysfs::run(QStringLiteral("rpm"), {QStringLiteral("-q"), QStringLiteral("--qf"), QStringLiteral("%{VERSION}-%{RELEASE}\\n"), name});
    if (v.isEmpty() || v.contains(QStringLiteral("not installed"))) {
        return {};
    }
    return v.split(QLatin1Char('\n')).constFirst();
}

QString osName()
{
    const QString release = Sysfs::read(QStringLiteral("/etc/os-release"));
    static const QRegularExpression re(QStringLiteral("^PRETTY_NAME=\"?([^\"\\n]*)\"?$"), QRegularExpression::MultilineOption);
    const auto m = re.match(release);
    return m.hasMatch() ? m.captured(1) : QSysInfo::prettyProductName();
}
}

DeviceInfo::DeviceInfo(QObject *parent)
    : QObject(parent)
{
    refresh();
}

void DeviceInfo::refresh()
{
    const QString dmi = QStringLiteral("/sys/class/dmi/id/");
    m_model = Sysfs::read(dmi + QStringLiteral("product_name"));
    if (m_model.isEmpty()) {
        m_model = Sysfs::read(QStringLiteral("/sys/firmware/devicetree/base/model")).remove(QChar(0));
    }
    m_sku = Sysfs::read(dmi + QStringLiteral("product_sku"));
    m_uefiVersion = Sysfs::read(dmi + QStringLiteral("bios_version"));
    m_uefiDate = Sysfs::read(dmi + QStringLiteral("bios_date"));

    // The SQ1 and SQ2 differ in the fast cores' top clock (2.99 vs 3.15 GHz).
    const QString policy4 = QStringLiteral("/sys/devices/system/cpu/cpufreq/policy4/cpuinfo_max_freq");
    const QString policy0 = QStringLiteral("/sys/devices/system/cpu/cpufreq/policy0/cpuinfo_max_freq");
    const double bigGHz = Sysfs::read(policy4).toDouble() / 1e6;
    const double littleGHz = Sysfs::read(policy0).toDouble() / 1e6;
    if (bigGHz > 0) {
        const QString chip = bigGHz > 3.05 ? QStringLiteral("Microsoft SQ2") : QStringLiteral("Microsoft SQ1");
        m_processor = QStringLiteral("%1 (4 × %2 GHz + 4 × %3 GHz)").arg(chip).arg(bigGHz, 0, 'f', 2).arg(littleGHz, 0, 'f', 2);
    } else {
        m_processor = QSysInfo::currentCpuArchitecture();
    }

    const QString meminfo = Sysfs::read(QStringLiteral("/proc/meminfo"));
    static const QRegularExpression memRe(QStringLiteral("^MemTotal:\\s+(\\d+) kB"), QRegularExpression::MultilineOption);
    const auto mem = memRe.match(meminfo);
    if (mem.hasMatch()) {
        // MemTotal leaves out what firmware and the DSPs reserve, so it's a
        // little below the installed RAM (15.2 GiB on a 16 GB Surface):
        // round up to the next whole 4 GB, as the RAM comes in 8 or 16 GB.
        const double gib = mem.captured(1).toDouble() / 1024 / 1024;
        m_memory = QStringLiteral("%1 GB").arg(int(std::ceil(gib / 4)) * 4);
    }

    // The EC (SAM) reports its firmware version in the "sam" attribute
    // group of its serial device (.../serial1-0/sam/firmware_version).
    for (const QString &dev : Sysfs::glob(QStringLiteral("/sys/bus/serial/devices/*"))) {
        const QString v = Sysfs::read(dev + QStringLiteral("/sam/firmware_version"));
        if (!v.isEmpty()) {
            m_ecFirmware = v;
            break;
        }
    }

    m_kernel = QSysInfo::kernelVersion();
    m_supportPackage = packageVersion(QStringLiteral("surface-pro-x-support"));
    m_firmwarePackage = packageVersion(QStringLiteral("surface-pro-x-firmware"));
    m_os = osName();

    Q_EMIT changed();
}

void DeviceInfo::revealSerial()
{
    KAuth::Action action(QStringLiteral(LAMBDA_HELPER_ID ".readserial"));
    action.setHelperId(QStringLiteral(LAMBDA_HELPER_ID));
    KAuth::ExecuteJob *job = action.execute();
    connect(job, &KJob::result, this, [this, job] {
        if (job->error()) {
            m_serialError = job->errorString();
        } else {
            m_serialNumber = job->data().value(QStringLiteral("serial")).toString();
            m_serialError.clear();
        }
        Q_EMIT changed();
    });
    job->start();
}

void DeviceInfo::copyReport() const
{
    QStringList lines;
    auto add = [&lines](const QString &key, const QString &value) {
        if (!value.isEmpty()) {
            lines << key + QStringLiteral(": ") + value;
        }
    };
    add(QStringLiteral("Model"), m_model);
    add(QStringLiteral("SKU"), m_sku);
    add(QStringLiteral("Processor"), m_processor);
    add(QStringLiteral("Memory"), m_memory);
    add(QStringLiteral("UEFI"), m_uefiVersion + QStringLiteral(" (") + m_uefiDate + QLatin1Char(')'));
    add(QStringLiteral("EC firmware"), m_ecFirmware);
    add(QStringLiteral("Operating system"), m_os);
    add(QStringLiteral("Kernel"), m_kernel);
    add(QStringLiteral("surface-pro-x-support"), m_supportPackage);
    add(QStringLiteral("surface-pro-x-firmware"), m_firmwarePackage);
    QGuiApplication::clipboard()->setText(lines.join(QLatin1Char('\n')));
}
