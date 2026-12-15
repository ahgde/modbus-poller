# Modbus Poller

Modbus Poller is a Windows desktop application for monitoring ESL devices through a serial Modbus RTU connection to a compatible access point. It displays live ESL data and provides access-point and train controls through a graphical interface.

## What it does

- Connects to a serial port using configurable communication settings.
- Reads and displays data for up to 20 ESLs.
- Shows access-point monitoring information.
- Provides controls to scan for clients, register discovered clients, deregister a selected client, set the poll period, synchronize a group, and send train start/stop commands.
- Displays application logs, operation status, and errors.

The application is designed for devices that use the register layout and command behavior implemented in `api/api.py`; it is not a generic Modbus client for arbitrary devices.

## How it is structured

The interface is built with PySide6. `ui/main_window.py` connects the configuration, monitoring, settings, log, and live-data views to the application API. `api/api.py` handles Modbus communication and translates register responses into `ESLData` objects from `models/esl.py`.

The Modbus object runs on a `QThread`. The UI sends requests to it and receives results through Qt signals. Timers handle repeated polling and longer-running workflows such as scanning and checking registration progress. This keeps serial communication away from the GUI event loop and allows the interface to reflect connection and operation states.

## Implementation details

- **Non-blocking communication:** Modbus operations run on a worker thread so serial communication does not block the GUI. Connection and read/write errors are handled and reported through signals and application logs.
- **Operation state management:** The application tracks connection, polling, scanning, and train-command states to prevent conflicting operations.
- **Long-running workflows:** Scanning and registration use timers to check device status, with retry and timeout handling. Train start/stop commands are retried when the access point does not accept them immediately.
- **Register handling:** Live ESL data is retrieved through two Modbus read requests (119 and 21 registers), with the combined response decoded into ESL records.

## Concepts applied

- Python and PySide6 for Windows desktop application development.
- Modbus RTU communication using MinimalModbus and pySerial.
- Register reading and decoding into structured ESL data.
- QThread, Qt signals and slots, and QTimer for background communication and scheduling.
- Event-driven UI state management, logging, and error handling.
- PyInstaller and Inno Setup for application packaging.

## Installation

Run Modbus-Poller-Setup-2.0.
