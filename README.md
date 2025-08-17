# IoTCoreHomeSensing

This project is an application to detect whether a door is open and to send sensor readings.

## Features
- Language: MicroPython
- Sends door open/close state and temperature/humidity sensor readings to IoTCore
- Abstracts hardware differences between ESP32-C3 and RP2040

## Dependencies
Install as needed:

1. For temperature/humidity sensor support, use ahtx0.py  
    https://github.com/targetblank/micropython_ahtx0/blob/master/ahtx0.py
2. For MQTT send/receive, use simple.py  
    https://github.com/micropython/micropython-lib/blob/master/micropython/umqtt.simple/umqtt/simple.py

