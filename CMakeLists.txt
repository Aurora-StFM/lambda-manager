# SPDX-License-Identifier: GPL-3.0-or-later
cmake_minimum_required(VERSION 3.20)

project(lambda-manager VERSION 0.7.0 LANGUAGES CXX)

set(QT_MIN_VERSION 6.6.0)
set(KF_MIN_VERSION 6.0.0)

find_package(ECM ${KF_MIN_VERSION} REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)
include(FeatureSummary)

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED COMPONENTS Core Gui Widgets Qml Quick QuickControls2 DBus)
find_package(KF6 ${KF_MIN_VERSION} REQUIRED COMPONENTS CoreAddons Auth Kirigami BluezQt)

qt_policy(SET QTP0001 NEW)
qt_policy(SET QTP0004 NEW)

# Reverse-DNS ids: the app (desktop file, icon) and the root helper (D-Bus
# name and polkit action prefix; D-Bus names can't contain "-").
set(LAMBDA_APP_ID "io.github.aurora_stfm.LambdaManager")
set(LAMBDA_HELPER_ID "io.github.aurorastfm.lambdamanager")
# polkit action names allow only [0-9a-z.], so no underscore here.

add_subdirectory(src)

# GPU sensors for Plasma's System Monitor (needs libksysguard-devel and lm_sensors-devel).
find_package(KSysGuard QUIET)
set_package_properties(KSysGuard PROPERTIES TYPE OPTIONAL
    PURPOSE "GPU usage, clock and temperature in Plasma's System Monitor and widgets")
option(LAMBDA_KSYSTEMSTATS_PLUGIN "Build the Adreno GPU plugin for Plasma's system statistics" ON)
if(LAMBDA_KSYSTEMSTATS_PLUGIN AND KSysGuard_FOUND)
    add_subdirectory(ksystemstats)
elseif(LAMBDA_KSYSTEMSTATS_PLUGIN)
    message(STATUS "Not building the GPU plugin for Plasma: install libksysguard-devel and lm_sensors-devel")
endif()

install(FILES data/${LAMBDA_APP_ID}.desktop DESTINATION ${KDE_INSTALL_APPDIR})
install(FILES data/${LAMBDA_APP_ID}.metainfo.xml DESTINATION ${KDE_INSTALL_METAINFODIR})
install(FILES data/icons/${LAMBDA_APP_ID}.svg DESTINATION ${KDE_INSTALL_ICONDIR}/hicolor/scalable/apps)

# The pen's top button: started with the session, and access to the pen's
# keyboard device for the logged-in user.
configure_file(data/${LAMBDA_APP_ID}.Pen.desktop.in ${CMAKE_CURRENT_BINARY_DIR}/${LAMBDA_APP_ID}.Pen.desktop @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/${LAMBDA_APP_ID}.Pen.desktop DESTINATION ${KDE_INSTALL_AUTOSTARTDIR})
set(LAMBDA_UDEV_RULES_DIR "lib/udev/rules.d" CACHE STRING "udev rules directory, relative to the prefix")
install(FILES data/70-lambda-manager-pen.rules DESTINATION ${LAMBDA_UDEV_RULES_DIR})

feature_summary(WHAT ALL FATAL_ON_MISSING_REQUIRED_PACKAGES)
