// SPDX-License-Identifier: GPL-3.0-or-later
// lambda-manager-pen: runs a command for each press of the Surface pen's top
// button. Started with the Plasma session (XDG autostart).
//
// The pen's top button is a Bluetooth keyboard ("Surface ... Pen Keyboard")
// that sends Win+F20 (click), Win+F19 (double click) and Win+F18 (press and
// hold). The device node only exists while the pen is connected. This program
// watches for it, grabs it (EVIOCGRAB, so the desktop never sees those keys,
// Meta included) and runs the command set in Lambda Manager's Pen page. A udev
// rule installed with Lambda Manager gives the logged-in user access to that
// one device.

#include <QCoreApplication>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusReply>
#include <QDBusVariant>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileSystemWatcher>
#include <QProcess>
#include <QRegularExpression>
#include <QSettings>
#include <QSocketNotifier>
#include <QTimer>

#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include <linux/input.h>
#include <sys/ioctl.h>
#include <unistd.h>

namespace
{
QString readFile(const QString &path)
{
    QFile f(path);
    return f.open(QIODevice::ReadOnly) ? QString::fromUtf8(f.readAll()).trimmed() : QString();
}

QString readName(const QString &eventDir)
{
    return readFile(eventDir + QStringLiteral("/device/name"));
}
}

class PenButtons : public QObject
{
public:
    PenButtons()
    {
        // New device nodes appear in /dev/input when the pen connects. The
        // user's access (udev "uaccess") can follow a moment later, so try
        // at once and a few more times shortly after; every few seconds as
        // a fallback. The node goes away while the pen sleeps: BlueZ only
        // keeps disconnected devices it counts as keyboards (by icon), and
        // the Slim Pen's appearance 0x03c7 (digital pen) maps to none, so
        // UserspaceHID=persist doesn't apply. A press that wakes the pen
        // recreates the node, and the report follows once BlueZ has
        // re-subscribed; opening the node at once wins that race in
        // practice (tested with the Surface Slim Pen, 13 Dec 2026).
        m_watcher.addPath(QStringLiteral("/dev/input"));
        connect(&m_watcher, &QFileSystemWatcher::directoryChanged, this, [this] {
            for (int ms : {0, 100, 300, 800}) {
                QTimer::singleShot(ms, this, &PenButtons::scan);
            }
        });
        m_rescan.setInterval(10000);
        connect(&m_rescan, &QTimer::timeout, this, &PenButtons::scan);
        m_rescan.start();
        scan();
    }

private:
    void scan()
    {
        if (m_fd >= 0) {
            return;
        }
        static const QRegularExpression penKeyboard(QStringLiteral("^Surface.*Pen.*Keyboard$"));
        const QDir sys(QStringLiteral("/sys/class/input"));
        const QStringList events = sys.entryList({QStringLiteral("event*")}, QDir::AllEntries | QDir::System);
        for (const QString &event : events) {
            if (!penKeyboard.match(readName(sys.filePath(event))).hasMatch()) {
                continue;
            }
            const QByteArray node = QStringLiteral("/dev/input/%1").arg(event).toLocal8Bit();
            const int fd = ::open(node.constData(), O_RDONLY | O_NONBLOCK | O_CLOEXEC);
            if (fd < 0) {
                qWarning("can't open %s: %s (is the udev rule installed?)", node.constData(), strerror(errno));
                continue;
            }
            if (::ioctl(fd, EVIOCGRAB, 1) < 0) {
                qWarning("can't grab %s: %s", node.constData(), strerror(errno));
            }
            m_fd = fd;
            m_notifier = new QSocketNotifier(fd, QSocketNotifier::Read, this);
            connect(m_notifier, &QSocketNotifier::activated, this, &PenButtons::readEvents);
            qInfo("listening to %s (%s)", node.constData(), qPrintable(readName(sys.filePath(event))));

            // The pen only reports its battery while connected: note it for
            // Lambda Manager's Pen page. BlueZ reads it shortly after the
            // connection, so ask after a moment, and again a bit later.
            const QString address = readFile(sys.filePath(event) + QStringLiteral("/device/uniq"));
            for (int ms : {3000, 8000}) {
                QTimer::singleShot(ms, this, [address] {
                    recordBattery(address);
                });
            }
            return;
        }
    }

    void readEvents()
    {
        input_event ev;
        for (;;) {
            const ssize_t n = ::read(m_fd, &ev, sizeof(ev));
            if (n == sizeof(ev)) {
                if (ev.type == EV_KEY && ev.value == 1) {
                    switch (ev.code) {
                    case KEY_F20:
                        run(QStringLiteral("click"));
                        break;
                    case KEY_F19:
                        run(QStringLiteral("doubleclick"));
                        break;
                    case KEY_F18:
                        run(QStringLiteral("hold"));
                        break;
                    default:
                        break;
                    }
                }
                continue;
            }
            if (n < 0 && errno == EAGAIN) {
                return;
            }
            // ENODEV: the pen disconnected (it sleeps a few seconds after
            // being put down) and its device node went away.
            closeDevice();
            return;
        }
    }

    void closeDevice()
    {
        delete m_notifier;
        m_notifier = nullptr;
        ::close(m_fd);
        m_fd = -1;
        qInfo("pen disconnected");
    }

    static void recordBattery(const QString &address)
    {
        if (address.isEmpty()) {
            return;
        }
        // BlueZ object path: /org/bluez/hci0/dev_FA_5B_76_C7_64_B8
        const QString path = QStringLiteral("/org/bluez/hci0/dev_") + address.toUpper().replace(QLatin1Char(':'), QLatin1Char('_'));
        QDBusMessage get = QDBusMessage::createMethodCall(QStringLiteral("org.bluez"), path, QStringLiteral("org.freedesktop.DBus.Properties"),
                                                          QStringLiteral("Get"));
        get << QStringLiteral("org.bluez.Battery1") << QStringLiteral("Percentage");
        const QDBusReply<QDBusVariant> reply = QDBusConnection::systemBus().call(get, QDBus::Block, 2000);
        if (!reply.isValid()) {
            return;
        }
        const int percent = reply.value().variant().toInt();
        QSettings settings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager"));
        settings.setValue(QStringLiteral("Pen/lastBattery"), percent);
        settings.setValue(QStringLiteral("Pen/lastBatteryTime"), QDateTime::currentDateTimeUtc().toString(Qt::ISODate));
        qInfo("pen battery: %d %%", percent);
    }

    static void run(const QString &press)
    {
        // Read the setting on every press, so changes in Lambda Manager
        // apply at once.
        QSettings settings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager"));
        const QString command = settings.value(QStringLiteral("Pen/") + press).toString().trimmed();
        qInfo("top button: %s -> %s", qPrintable(press), command.isEmpty() ? "(nothing set)" : qPrintable(command));
        if (!command.isEmpty()) {
            QProcess::startDetached(QStringLiteral("/bin/sh"), {QStringLiteral("-c"), command});
        }
    }

    QFileSystemWatcher m_watcher;
    QTimer m_rescan;
    QSocketNotifier *m_notifier = nullptr;
    int m_fd = -1;
};

int main(int argc, char *argv[])
{
    QCoreApplication app(argc, argv);
    PenButtons buttons;
    return app.exec();
}
