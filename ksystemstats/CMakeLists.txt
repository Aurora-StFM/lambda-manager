# SPDX-License-Identifier: GPL-3.0-or-later
#
# GPU sensors for Plasma (System Monitor, sensor widgets) on Qualcomm
# Adreno GPUs driven by msm. Plasma's own GPU plugin only looks at PCI
# GPUs (AMD, Intel, NVIDIA), so on the Surface Pro X it finds nothing.
#
# This plugin has the same file name as Plasma's (ksystemstats_plugin_gpu)
# and is installed in its own directory, which the drop-in below puts in
# front of Qt's plugin path for the ksystemstats service. KDE's plugin
# loader takes the first plugin with a given name, so ksystemstats loads
# this one instead of the stock one. Sensor names are the stock plugin's
# (gpu/gpu0/usage, gpu/all/usage, ...), so System Monitor's pages and the
# widgets find them.

add_library(ksystemstats_plugin_gpu MODULE adrenogpu.cpp)
target_link_libraries(ksystemstats_plugin_gpu Qt6::Core KF6::CoreAddons KSysGuard::SystemStats)

set(LAMBDA_KSYSTEMSTATS_PLUGIN_DIR ${KDE_INSTALL_FULL_LIBDIR}/lambda-manager/plugins)
install(TARGETS ksystemstats_plugin_gpu DESTINATION ${LAMBDA_KSYSTEMSTATS_PLUGIN_DIR}/ksystemstats)

configure_file(lambda-manager-gpu.conf.in ${CMAKE_CURRENT_BINARY_DIR}/lambda-manager-gpu.conf @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/lambda-manager-gpu.conf
        DESTINATION ${KDE_INSTALL_SYSTEMDUSERUNITDIR}/plasma-ksystemstats.service.d)
