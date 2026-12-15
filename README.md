# Modbus Poller

Modbus Poller is a Windows desktop application for monitoring ESL devices through a serial Modbus RTU connection to a compatible access point. It displays live ESL data and exposes access-point and train controls in a graphical interface.

## What it does

- Connects to a serial port.
- Reads and displays data for up to 20 ESLs.
- Shows access-point monitoring information.
- Provides controls to scan for clients, register all discovered clients, deregister a selected client, set the poll period, synchronize a group, and send train start/stop commands.
- Shows application logs in the UI and reports operation status and errors.

The application expects a device with the register layout and command behavior implemented in `api/api.py`; it is not a generic Modbus client for arbitrary devices.

## How it is structured

The interface is built with PySide6. `ui/main_window.py` connects the configuration, monitoring, settings, log, and live-data views to the application API. `api/api.py` owns the Modbus communication and translates register responses into `ESLData` objects from `models/esl.py`.

The Modbus object runs on a `QThread`. The UI sends requests to it and receives results through Qt signals. Timers schedule repeated polling and longer workflows such as scanning and checking registration progress. This keeps serial communication work away from the GUI event loop and lets the interface reflect connection and operation state.

## Development approach and implementation challenges

The Git history shows the app developed in stages: an initial release, a UI/data-grid overhaul, and then the addition of PaWR configuration and device-control workflows. The current structure separates the UI, Modbus operations, logging, and ESL data model.

Some concrete engineering constraints addressed in the implementation:

- **Serial communication can block or fail.** Modbus operations are handled by an object on a worker thread. Connection and read/write errors are caught and surfaced through signals and the log.
- **Polling and control workflows must not conflict.** The app tracks connection, polling, scan, and train-command state, and enables or rejects actions according to that state.
- **Workflows take time and need a completion check.** Scanning and register-all use timers to check device status and have finite retry/timeout behavior. Train start/stop commands are retried when the access point does not accept them immediately.
- **The live data response is larger than one read used by this implementation.** Polling reads the register block in two requests (119 and 21 registers), then decodes the combined response into ESL records.

These are implementation choices visible in the code, not a claim that the repository documents every original bug or incident that led to them.

## Setup and run

Python dependencies are pinned in `requirements.txt`.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py main.py
```

Connect compatible hardware and select its COM port and serial settings in the app. The configured slave ID, serial parameters, and device register map must match the access point. No hardware simulator or sample data source is included in this repository.

## Build and installer

The repository includes a PyInstaller spec file and an Inno Setup script. With the application dependencies installed, install PyInstaller and build the app:

```powershell
py -m pip install pyinstaller
pyinstaller "Modbus Poller.spec"
```

The Inno Setup script, `installer.iss`, expects the PyInstaller output under `dist\Modbus Poller`. Open that script with Inno Setup to create the Windows installer.

## Testing and verification

There is no automated test suite or test-runner configuration in the current repository. I therefore cannot report automated pass results, or verify from these files whether manual tests against hardware were performed. The checked-in executable and installer/build artifacts show that packaging outputs exist, but by themselves they do not establish that the app or hardware workflows were tested successfully.

For a reproducible manual check with compatible hardware, verify connection and disconnect; polling at a chosen interval; decoded ESL values and empty slots; monitoring status; scan and stop-scan; registration and deregistration; poll-period and synchronization commands; train start/stop; and visible behavior when the device is unavailable or returns an error. Record which of these were actually run before describing them as completed tests.

## Concepts included

- Modbus RTU and serial-port configuration using MinimalModbus and pySerial.
- Reading and decoding register blocks into a typed data model.
- Qt signals, slots, timers, and worker-thread communication.
- Event-driven UI state management for long-running hardware operations.
- Logging, error reporting, and retry/timeout handling.
- Windows desktop packaging with PyInstaller and Inno Setup.

The concrete learning outcome supported by the code is experience connecting a device protocol to a desktop UI while coordinating asynchronous UI state and hardware operations. Personal takeaways beyond that should be added only if they match what you actually learned.
