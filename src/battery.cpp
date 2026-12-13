// SPDX-License-Identifier: GPL-3.0-or-later

#include "battery.h"
#include "sysfs.h"

#include <QtMath>

namespace
{
double number(const QString &dir, const char *name)
{
    return Sysfs::read(dir + QLatin1Char('/') + QLatin1String(name)).toDouble();
}

QString hoursMinutes(double hours)
{
    const int minutes = qRound(hours * 60);
    return QStringLiteral("%1 h %2 min").arg(minutes / 60).arg(minutes % 60, 2, 10, QLatin1Char('0'));
}
}

Battery::Battery(QObject *parent)
    : QObject(parent)
{
    m_timer.setInterval(5000);
    connect(&m_timer, &QTimer::timeout, this, &Battery::refresh);
    m_timer.start();
    refresh();
}

void Battery::refresh()
{
    const QString bat = Sysfs::powerSupply(QStringLiteral("Battery"));
    m_present = !bat.isEmpty() && Sysfs::read(bat + QStringLiteral("/present")) != QStringLiteral("0");

    // The Surface charger (Surface Connect) shows up as "Mains", USB-C
    // charging as "USB".
    m_chargerConnected = false;
    for (const char *type : {"Mains", "USB"}) {
        const QString supply = Sysfs::powerSupply(QLatin1String(type));
        if (!supply.isEmpty() && Sysfs::read(supply + QStringLiteral("/online")) == QStringLiteral("1")) {
            m_chargerConnected = true;
        }
    }

    if (!m_present) {
        Q_EMIT changed();
        return;
    }

    m_percent = Sysfs::read(bat + QStringLiteral("/capacity")).toInt();
    m_status = Sysfs::read(bat + QStringLiteral("/status"));
    m_charging = m_status == QStringLiteral("Charging");
    m_cycleCount = Sysfs::read(bat + QStringLiteral("/cycle_count")).isEmpty() ? -1 : int(number(bat, "cycle_count"));
    m_manufacturer = Sysfs::read(bat + QStringLiteral("/manufacturer"));
    m_modelName = Sysfs::read(bat + QStringLiteral("/model_name"));
    m_technology = Sysfs::read(bat + QStringLiteral("/technology"));

    // The driver reports energy (uWh, power in uW) or charge (uAh, current
    // in uA) depending on the battery's units; convert charge with the
    // design voltage.
    const double voltNow = number(bat, "voltage_now") / 1e6;
    if (!Sysfs::read(bat + QStringLiteral("/energy_full")).isEmpty()) {
        m_energyNowWh = number(bat, "energy_now") / 1e6;
        m_energyFullWh = number(bat, "energy_full") / 1e6;
        m_energyDesignWh = number(bat, "energy_full_design") / 1e6;
        m_powerW = qAbs(number(bat, "power_now")) / 1e6;
    } else {
        double volt = number(bat, "voltage_min_design") / 1e6;
        if (volt <= 0) {
            volt = voltNow;
        }
        m_energyNowWh = number(bat, "charge_now") / 1e6 * volt;
        m_energyFullWh = number(bat, "charge_full") / 1e6 * volt;
        m_energyDesignWh = number(bat, "charge_full_design") / 1e6 * volt;
        m_powerW = qAbs(number(bat, "current_now")) / 1e6 * voltNow;
    }
    m_healthPercent = m_energyDesignWh > 0 ? qRound(100 * m_energyFullWh / m_energyDesignWh) : 0;

    m_timeRemaining.clear();
    if (m_powerW > 0.5) {
        if (m_status == QStringLiteral("Discharging")) {
            m_timeRemaining = hoursMinutes(m_energyNowWh / m_powerW) + QStringLiteral(" left");
        } else if (m_charging && m_energyFullWh > m_energyNowWh) {
            m_timeRemaining = hoursMinutes((m_energyFullWh - m_energyNowWh) / m_powerW) + QStringLiteral(" until full");
        }
    }

    Q_EMIT changed();
}
