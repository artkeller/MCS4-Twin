# MCS4-Twin - touch version for the Waveshare ESP32-S3-Touch-LCD-2.8B (ESP-IDF project)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
cmake_minimum_required(VERSION 3.16)
# LVGL is fetched by build_touch.sh into ../deps (pinned version, not kept in the repository)
set(EXTRA_COMPONENT_DIRS ${CMAKE_CURRENT_LIST_DIR}/../deps)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(mcs4_touch_28b)
# Reproducible image: ESP-IDF maps its own and the project's paths; LVGL (../deps) and the twin's core
# (cpp/) lie outside the project, so the repository root is mapped as well. The image embeds the SHA-256
# of the ELF file, whose debug data would otherwise carry the path of the checkout.
get_filename_component(MCS4_REPO_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../.." ABSOLUTE)
idf_build_set_property(COMPILE_OPTIONS "-ffile-prefix-map=${MCS4_REPO_ROOT}=/mcs4-twin" APPEND)
