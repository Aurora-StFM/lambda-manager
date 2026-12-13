// SPDX-License-Identifier: GPL-3.0-or-later

#include <QApplication>
#include <QIcon>
#include <QQmlApplicationEngine>
#include <QQuickStyle>

#include <KAboutData>

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);

    // KDE's own Qt Quick style, so the app looks like the rest of Plasma.
    if (qEnvironmentVariableIsEmpty("QT_QUICK_CONTROLS_STYLE")) {
        QQuickStyle::setStyle(QStringLiteral("org.kde.desktop"));
    }

    KAboutData about(QStringLiteral("lambda-manager"),
                     QStringLiteral("Lambda Manager"),
                     QStringLiteral(LAMBDA_VERSION),
                     QStringLiteral("Settings and status for the Surface Pro X"),
                     KAboutLicense::GPL_V3,
                     QStringLiteral("© 2026 Aurora-StFM"));
    about.setDesktopFileName(QStringLiteral(LAMBDA_APP_ID));
    KAboutData::setApplicationData(about);
    QGuiApplication::setWindowIcon(QIcon::fromTheme(QStringLiteral(LAMBDA_APP_ID)));

    QQmlApplicationEngine engine;
    engine.loadFromModule("LambdaManager", "Main");
    if (engine.rootObjects().isEmpty()) {
        return 1;
    }
    return app.exec();
}
