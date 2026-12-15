# SPDX-License-Identifier: GPL-3.0-or-later

# --- the app -----------------------------------------------------------------
qt_add_executable(lambda-manager main.cpp)

qt_add_qml_module(lambda-manager
    URI LambdaManager
    VERSION 1.0
    QML_FILES
        qml/Main.qml
        qml/DevicePage.qml
        qml/BatteryPage.qml
        qml/KitPage.qml
        qml/StatusCard.qml
        qml/PerformancePage.qml
        qml/PenPage.qml
        qml/AccessoriesPage.qml
    SOURCES
        sysfs.cpp sysfs.h
        deviceinfo.cpp deviceinfo.h
        battery.cpp battery.h
        kitcontrols.cpp kitcontrols.h
        performance.cpp performance.h
        pen.cpp pen.h
        accessories.cpp accessories.h
        graphics.cpp graphics.h
        gpuload.cpp gpuload.h
    RESOURCES
        images/device.svg
        images/cover.svg
        images/pen.svg
)

target_compile_definitions(lambda-manager PRIVATE
    LAMBDA_VERSION="${PROJECT_VERSION}"
    LAMBDA_APP_ID="${LAMBDA_APP_ID}"
    LAMBDA_HELPER_ID="${LAMBDA_HELPER_ID}"
    LAMBDA_LIBEXEC_DIR="${KDE_INSTALL_FULL_LIBEXECDIR}"
)

target_link_libraries(lambda-manager PRIVATE
    Qt6::Core Qt6::Gui Qt6::Widgets Qt6::Qml Qt6::Quick Qt6::QuickControls2 Qt6::DBus
    KF6::CoreAddons KF6::AuthCore KF6::BluezQt
)

install(TARGETS lambda-manager ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})

# --- the pen's top button (runs in the background, per user) ----------------
add_executable(lambda-manager-pen pend/pend.cpp)
target_link_libraries(lambda-manager-pen PRIVATE Qt6::Core Qt6::DBus)
install(TARGETS lambda-manager-pen DESTINATION ${KDE_INSTALL_LIBEXECDIR})

# --- the root helper (KAuth) -------------------------------------------------
# Runs as root on demand, started by D-Bus; polkit asks for the password.
add_executable(lambda-manager-helper helper/lambdahelper.cpp helper/lambdahelper.h)
target_compile_definitions(lambda-manager-helper PRIVATE LAMBDA_HELPER_ID="${LAMBDA_HELPER_ID}")
target_link_libraries(lambda-manager-helper PRIVATE Qt6::Core KF6::AuthCore)

install(TARGETS lambda-manager-helper DESTINATION ${KAUTH_HELPER_INSTALL_DIR})
kauth_install_helper_files(lambda-manager-helper ${LAMBDA_HELPER_ID} root)
kauth_install_actions(${LAMBDA_HELPER_ID} helper/${LAMBDA_HELPER_ID}.actions)
