# MCS4-Twin - touch version, main component
# Version: P1V3R63 | Magic: MCS4TWIN-P1V3R63-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
# The emulator core and the ROM images are the twin's own (cpp/), shared with the host and Arduino builds.
idf_component_register(SRCS "main.cpp" "ui.cpp" "leds.cpp" "sound.cpp" "font_keys_30.c" "font_keys_22.c" "font_paper_18.c" "font_ui_14.c" "font_gold_14.c" "font_sup_22.c" "img_splash.c" "zoom.cpp" "chart.cpp" "board_ws28b.cpp" "emu.cpp" "memlog.cpp"
                       INCLUDE_DIRS "." "../../../../cpp"
                       REQUIRES esp_lcd esp_driver_i2c esp_driver_spi esp_driver_ledc esp_driver_gpio esp_driver_usb_serial_jtag
                                esp_timer esp_app_format app_update bootloader_support spi_flash esp_psram lvgl)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wno-missing-field-initializers -Werror=format)   # a format that does not match its arguments stops the build
