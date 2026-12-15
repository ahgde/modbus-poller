from PySide6.QtCore import QObject, Signal, QTimer, QThread, Slot, Qt
from datetime import datetime
import minimalmodbus
import logging
logger = logging.getLogger(__name__)
from models.esl import ESLData

class API(QObject):
    _connect_requested = Signal(dict)
    _disconnect_requested = Signal()
    _poll_interval_changed = Signal(object)
    _start_polling_requested = Signal()
    _stop_polling_requested = Signal()
    _monitoring_enabled_requested = Signal(bool)
    _shutdown_requested = Signal()

    _scan_requested = Signal()
    _stop_scan_requested = Signal()
    _register_all_requested = Signal(int)
    _deregister_requested = Signal(int)
    _set_poll_period_requested = Signal(int)
    _sync_group_requested = Signal()
    _start_train_requested = Signal()
    _logical_stop_requested = Signal()
    _full_train_stop_requested = Signal()

    connection_changed = Signal(bool)
    polling_changed = Signal(bool)
    error_occurred = Signal(str)
    configuration_changed = Signal(dict)
    ap_status_changed = Signal(dict)
    shutdown_complete = Signal()
    data_received = Signal(list)
    state_changed = Signal(str, bool)
    scan_status_changed = Signal(str)
    discovered_clients_received = Signal(list)
    register_all_finished = Signal(bool, int)
    operation_failed = Signal(str)

    monitoring_status_received = Signal(dict)
    train_running_changed = Signal(bool)

    def __init__(self):
        super().__init__()
        self._connected = False
        self._polling = False
        self.scanning = False
        self.registered = False
        self.synced = False
        self.train_running = False
        self.train_command_pending = False
        self._configuration = {}
        self._shutdown_requested_once = False

        self._thread = QThread(self)
        self._modbus = Modbus()

        self._modbus.moveToThread(self._thread)
        self._modbus.connection_changed.connect(self._handle_connection_changed)
        self._modbus.polling_changed.connect(self._handle_polling_changed)
        self._modbus.error_occurred.connect(self.error_occurred)
        self._modbus.data_received.connect(self._handle_data_received)
        self._connect_requested.connect(self._modbus.connect, Qt.ConnectionType.QueuedConnection)
        self._modbus.ap_status_changed.connect(self._handle_ap_status_changed)
        self._poll_interval_changed.connect(self._modbus.set_poll_interval, Qt.ConnectionType.QueuedConnection)
        self._disconnect_requested.connect(self._modbus.disconnect, Qt.ConnectionType.QueuedConnection)
        self._start_polling_requested.connect(self._modbus.start_polling, Qt.ConnectionType.QueuedConnection)
        self._stop_polling_requested.connect(self._modbus.stop_polling, Qt.ConnectionType.QueuedConnection)
        self._monitoring_enabled_requested.connect(self._modbus.set_monitoring_enabled, Qt.ConnectionType.QueuedConnection)
        self._shutdown_requested.connect(self._modbus.shutdown, Qt.ConnectionType.QueuedConnection)
        self._modbus.shutdown_complete.connect(self._thread.quit, Qt.ConnectionType.DirectConnection)

        self._modbus.monitoring_status_read.connect(self._handle_monitoring_status_read)
        self._modbus.state_changed.connect(self._handle_state_changed)
        self._scan_requested.connect(self._modbus.request_scan, Qt.ConnectionType.QueuedConnection)
        self._stop_scan_requested.connect(self._modbus.stop_scan, Qt.ConnectionType.QueuedConnection)
        self._register_all_requested.connect(self._modbus.register_all, Qt.ConnectionType.QueuedConnection)
        self._deregister_requested.connect(self._modbus.deregister_client, Qt.ConnectionType.QueuedConnection)
        self._set_poll_period_requested.connect(self._modbus.set_poll_period, Qt.ConnectionType.QueuedConnection)
        self._sync_group_requested.connect(self._modbus.sync_group, Qt.ConnectionType.QueuedConnection)
        self._start_train_requested.connect(self._modbus.start_train, Qt.ConnectionType.QueuedConnection)
        self._logical_stop_requested.connect(self._modbus.logical_stop, Qt.ConnectionType.QueuedConnection)
        self._full_train_stop_requested.connect(self._modbus.full_train_stop, Qt.ConnectionType.QueuedConnection)
        self._modbus.scan_status_changed.connect(self.scan_status_changed)
        self._modbus.discovered_clients_received.connect(self.discovered_clients_received)
        self._modbus.register_all_finished.connect(self.register_all_finished)
        self._modbus.operation_failed.connect(self.operation_failed)

        self._thread.finished.connect(self._modbus.deleteLater)
        self._thread.start()

    def connect(self, configuration):
        self._configuration = configuration
        self.configuration_changed.emit(self._configuration)
        self._connect_requested.emit(self._configuration)

    def _handle_state_changed(self, name, value):
        setattr(self, name, value)
        self.state_changed.emit(name, value)
        if name == "train_running":
            self.train_running_changed.emit(value)

    def disconnect(self):
        self._disconnect_requested.emit()

    def start_polling(self):
        self._start_polling_requested.emit()

    def stop_polling(self):
        self._stop_polling_requested.emit()

    def set_monitoring_enabled(self, enabled):
        self._monitoring_enabled_requested.emit(enabled)

    def set_connected(self, connected):
        self._connected = connected
        self.connection_changed.emit(connected)

    def get_configuration(self):
        return self._configuration.copy()

    def set_poll_interval(self, poll_interval):
        self._poll_interval_changed.emit(poll_interval)

    def _handle_connection_changed(self, connected):
        self._connected = connected
        self.connection_changed.emit(connected)

    @Slot(list)
    def _handle_ap_status_changed(self, registers):
        self.ap_status_changed.emit(registers)

    @Slot(list)
    def _handle_monitoring_status_read(self, registers):
        if len(registers) != 6:
            logger.error("Monitoring read returned an invalid register count.")
            return
        status = {
            "train_running": bool(registers[0]),
            "registered_count": registers[1],
            "synchronized_count": registers[2],
            "clients_with_recent_valid_response": registers[3],
            "unhealthy_count": registers[4],
            "manual_scan_state": registers[5]}
        self.monitoring_status_received.emit(status)

    def request_scan(self):
        self._scan_requested.emit()

    def stop_scan(self):
        self._stop_scan_requested.emit()

    def register_all(self, expected_count):
        self._register_all_requested.emit(expected_count)

    def deregister_client(self, esl_id):
        self._deregister_requested.emit(esl_id)

    def set_poll_period(self, seconds):
        self._set_poll_period_requested.emit(seconds)

    def sync_group(self):
        self._sync_group_requested.emit()

    def start_train(self):
        self._start_train_requested.emit()

    def logical_stop(self):
        self._logical_stop_requested.emit()

    def full_train_stop(self):
        self._full_train_stop_requested.emit()

    def _handle_polling_changed(self, polling):
        self._polling = polling
        self.polling_changed.emit(polling)

    def _handle_data_received(self, registers):
        esls = self._decoder(registers)
        self.data_received.emit(esls)

    def _decoder(self, registers):
        esls = []
        for i in range(20):
            offset = i * 7
            if offset+6 >= len(registers):
                break
            timestamp = int(registers[offset+0]) | int((registers[offset+1]<<16))
            rfid_raw = bytearray()
            for j in range(4):
                register = registers[offset + 2 + j]
                rfid_raw.append(register & 0xFF)
                rfid_raw.append((register >> 8) & 0xFF)
            if bytes(rfid_raw).startswith(b"NO_TAG"):
                rfid = "NO TAG"
            else:
                rfid = bytes(rfid_raw).decode("ascii", errors="replace").rstrip("\x00").strip()
            status = registers[offset+6]
            battery = status & 0xFF
            vibration = (status>>8) & 0xFF
            last_update = datetime.now()
            esls.append(ESLData(
                esl_id = i + 1,
                rfid = rfid,
                battery = battery,
                vibration = vibration,
                timestamp = timestamp,
                last_update = last_update))
        return esls

    def shutdown(self):
        if self._thread.isRunning() and not self._shutdown_requested_once:
            self._shutdown_requested_once = True
            self._shutdown_requested.emit()
        if self._thread.isRunning() and QThread.currentThread() != self._thread:
            self._thread.wait()

    def _on_thread_finished(self):
        self.shutdown_complete.emit()


class Modbus(QObject):
    connection_changed = Signal(bool)
    polling_changed = Signal(bool)
    error_occurred = Signal(str)

    scan_status_changed = Signal(str)
    discovered_clients_received = Signal(list)
    register_all_finished = Signal(bool, int)
    operation_failed = Signal(str)

    data_received = Signal(list)
    shutdown_complete = Signal()
    ap_status_changed = Signal(dict)
    state_changed = Signal(str, bool)

    monitoring_status_read = Signal(list)

    def __init__(self):
        super().__init__()
        self._client = None
        self._configuration = {}
        self._connected = False
        self.connected = False

        self._register_timer = None
        self._workflow_timer = None
        self._workflow = None
        self._workflow_attempts = 0
        self._expected_registered_count = 0
        self._discovered_clients = []

        self._monitor_timer = None
        self._monitor_resume_timer = QTimer(self)
        self._monitor_resume_timer.setSingleShot(True)
        self._monitor_resume_timer.timeout.connect(self._resume_monitoring)
        self._monitoring_enabled = False

        self.scanning = False
        self.registered = False
        self.synced = False
        self.train_running = False
        self.train_command_pending = False
        self._pending_train_command = None
        self._pending_train_state = None
        self._train_command_attempts = 0
        self._train_command_timer = QTimer(self)
        self._train_command_timer.setSingleShot(True)
        self._train_command_timer.timeout.connect(self._attempt_train_command)

        self._poll_interval = 1000
        self._polling = False
        self.polling = False
        self._poll_timer = None

    @Slot(dict)
    def connect(self, configuration):
        self._configuration = configuration.copy()
        try:
            port = configuration.get("port")
            slave_id = int(configuration.get("slave_id", 1))
            baudrate = int(configuration.get("baudrate", 9600))
            parity = int(configuration.get("parity", 0))
            map = {0: minimalmodbus.serial.PARITY_NONE,
                   1: minimalmodbus.serial.PARITY_ODD,
                   2: minimalmodbus.serial.PARITY_EVEN}
            self._client = minimalmodbus.Instrument(
                port,
                slave_id,
                mode=minimalmodbus.MODE_RTU)
            self._client.serial.baudrate = baudrate
            self._client.serial.bytesize = 8
            self._client.serial.parity = map.get(parity)
            self._client.serial.stopbits = 1
            self._client.serial.timeout = 1
            self._client.clear_buffers_before_each_transaction = True
            if not self._client.serial.is_open:
                self._client.serial.open()
            self._connected = True
            self._set_state("connected", True)
            self.connection_changed.emit(True)
            self._read_ap_status()
            if self._monitor_timer is None:
                self._monitor_timer = QTimer(self)
                self._monitor_timer.timeout.connect(self._read_monitoring_status)
            self._monitor_timer.stop()
            self._monitor_resume_timer.stop()
            self._set_state("_monitoring_enabled", False)
            self._monitor_resume_timer.start(3000)
            logger.debug("Monitoring started.")
            logger.info(f"Connected to port: {port}")
        except (OSError, IOError, ValueError, minimalmodbus.ModbusException) as error:
            self._client = None
            self._connected = False
            self._set_state("connected", False)
            self.connection_changed.emit(False)
            self.error_occurred.emit(f"Failed to connect to the Modbus device: {error}")

    def _set_state(self, name, value):
        if getattr(self, name) != value:
            setattr(self, name, value)
            logger.debug(f"State changed. State: {name}:{value}")
            self.state_changed.emit(name, value)

    @Slot()
    def _read_ap_status(self):
        if not self._connected or self._client is None:
            self.ap_status_changed.emit({})
            return
        try:
            registers = self._client.read_registers(registeraddress=1010, number_of_registers=7, functioncode=3)
            status = {
                "last_command": registers[0],
                "submit_result": registers[1],
                "status_flags": registers[2],
                "registered_count": registers[3],
                "polling_state": registers[4],
                "active_group": registers[5],
                "poll_period": registers[6],}
            self.ap_status_changed.emit(status)
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError) as error:
            self.ap_status_changed.emit({})
            logger.error(f"Registers 41011 through 41017 cannot be read. Error: {error}")

    def _send_command(self, command, arg0=0, arg1=0, arg2=0, report_failure=True):
        if not self._connected or self._client is None:
            if report_failure:
                self.operation_failed.emit("Cannot send command: AP is not connected.")
                logger.warning(f"Command {command} failed to send.")
            return False
        try:
            self._client.write_registers(registeraddress=1000, values=[command, arg0, arg1, arg2])
            registers = self._client.read_registers(registeraddress=1010, number_of_registers=7, functioncode=3)
            if registers is None or len(registers) < 2:
                logger.warning(f"Command {command} was not accepted: invalid status response.")
                return False
            curr_command = int(registers[0])
            accepted = curr_command == command and int(registers[1]) == 0
            if accepted:
                if curr_command == 1:
                    self._set_state("scanning", True)
                elif curr_command == 3:
                    self._set_state("scanning", False)
                elif curr_command == 18:
                    self._set_state("registered", True)
                elif curr_command == 48:
                    self._set_state("synced", True)
            logger.info(f"Latest command: {registers[0]} Command status: {'Accepted' if accepted else 'Not accepted'}")
            return accepted
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError, TypeError) as error:
            if report_failure:
                self.operation_failed.emit(f"Command {command} failed: {error}")
            logger.warning(f"Command {command} failed: {error}")
            return False

    def _start_initial_monitoring(self):
        self.set_monitoring_enabled(True)

    @Slot()
    def _read_monitoring_status(self):
        if not self._connected or self._client is None:
            return
        try:
            registers = self._client.read_registers(registeraddress=1030, number_of_registers=6, functioncode=3)
            if registers is None or len(registers) != 6:
                logger.warning("Monitoring read failed: expected exactly 6 registers. Will retry.")
                return
            train_running = bool(registers[0])
            self._set_state("train_running", train_running)
            self.monitoring_status_read.emit(registers)
            if not train_running:
                self.set_monitoring_enabled(False)
                logger.info("Train stopped. Monitoring paused.")
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError, TypeError) as error:
            logger.error(f"Monitoring read error: {error}. Will retry on the next interval.")

    def _resume_monitoring(self):
        self.set_monitoring_enabled(True)

    @Slot(bool)
    def set_monitoring_enabled(self, enabled):
        if not enabled:
            self._monitor_resume_timer.stop()
            self._set_state("_monitoring_enabled", False)
            if self._monitor_timer is not None:
                self._monitor_timer.stop()
            logger.info("Monitoring paused.")
            return
        if not self._connected or self._client is None:
            return
        if self._polling or self._workflow is not None or self._pending_train_command is not None:
            logger.info("Monitoring start ignored while another operation is running.")
            return
        self._set_state("_monitoring_enabled", True)
        if self._monitor_timer is None:
            self._monitor_timer = QTimer(self)
            self._monitor_timer.timeout.connect(self._read_monitoring_status)
        self._monitor_timer.start(3000)
        logger.info("Monitoring resumed.")
        self._read_monitoring_status()

    @Slot()
    def request_scan(self):
        if not self._connected or self._client is None:
            self.operation_failed.emit("Cannot scan: Modbus is not connected.")
            return
        if self._polling or self._workflow is not None or self._pending_train_command is not None:
            self.operation_failed.emit("Another operation is already running.")
            return
        if not self._send_command(1):
            self._set_state("scanning", False)
            return
        self._workflow = "scan"
        self._workflow_attempts = 0
        self.scan_status_changed.emit("Scanning...")
        logger.info("Scanner started.")
        if self._workflow_timer is None:
            self._workflow_timer = QTimer(self)
            self._workflow_timer.timeout.connect(self._scan)
        self._workflow_timer.start(1000)

    @Slot()
    def _scan(self):
        if self._workflow != "scan":
            return
        self._workflow_attempts += 1
        try:
            registers = self._client.read_registers(registeraddress=1030, number_of_registers=6, functioncode=3)
            if registers is None or len(registers) != 6:
                self._finish_workflow("Failed to read scan state: invalid register response.")
                return
            scan_state = registers[5]
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError) as error:
            self._finish_workflow(f"Failed to read scan state: {error}")
            return
        if scan_state == 0:
            self._workflow_timer.stop()
            self._workflow = None
            self._set_state("scanning", False)
            self.scan_status_changed.emit("Scan complete.")
            self._read_discovered_clients()
            return
        if self._workflow_attempts >= 60:
            self._finish_workflow("Scan timed out.")

    @Slot()
    def stop_scan(self):
        if self._workflow != "scan":
            self.operation_failed.emit("No scan is currently running.")
            return
        if not self._send_command(3, 0, 0, 0):
            return
        if self._workflow_timer is not None:
            self._workflow_timer.stop()
        self._workflow = None
        self._set_state("scanning", False)
        self.scan_status_changed.emit("Scan stopped.")
        logger.info("Scanner stopped.")
        self._read_discovered_clients()

    def _read_discovered_clients(self):
        if not self._connected or self._client is None:
            self._finish_workflow("Cannot read clients: AP is not connected.")
            return
        clients = []
        try:
            for i in range(20):
                registers = self._client.read_registers(registeraddress=(1100 + i*8), number_of_registers=8, functioncode=3)
                flags = registers[0]
                if not flags & 0x0001:
                    continue
                rfid_raw = bytearray()
                for register in registers[4:8]:
                    rfid_raw.append((register >> 8) & 0xFF)
                    rfid_raw.append(register & 0xFF)
                clients.append({
                    "flags": flags,
                    "seen_in_latest_scan": bool(flags & 0x0002),
                    "already_registered": bool(flags & 0x0004),
                    "group_id": registers[1],
                    "esl_id": registers[2],
                    "battery": registers[3],
                    "rfid": bytes(rfid_raw).decode("ascii", errors="replace").rstrip("\x00").strip()})
                logger.info(f"Discovered client {i+1}: {registers}")
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError) as error:
            self._finish_workflow(f"Failed to read discovered clients: {error}")
            return
        self._discovered_clients = clients
        self.discovered_clients_received.emit(clients)

    @Slot(int)
    def register_all(self, expected_count):
        if self._polling or self._workflow is not None or self._pending_train_command is not None:
            self.operation_failed.emit("Another operation is already running.")
            return
        if expected_count < 0 or expected_count > 20:
            self.operation_failed.emit("Expected client count must be between 0 and 20.")
            return
        if not self._send_command(18, 0, 0, 0):
            return
        self._expected_registered_count = expected_count
        self._workflow = "register_all"
        self._workflow_attempts = 0
        self.scan_status_changed.emit("Registering clients...")
        logger.info("Registering clients.")
        if self._register_timer is None:
            self._register_timer = QTimer(self)
            self._register_timer.timeout.connect(self._check_register_all)
        self._register_timer.start(1000)

    @Slot(int)
    def deregister_client(self, esl_id):
        if not self._connected or self._client is None:
            self.operation_failed.emit("Cannot deregister client: AP is not connected.")
            return
        if self._polling or self._workflow is not None or self._pending_train_command is not None:
            self.operation_failed.emit("Another operation is already running.")
            return
        if not 1 <= esl_id <= 20:
            self.operation_failed.emit("Invalid ESL ID.")
            return
        if self._send_command(17, 0, esl_id, 0):
            for client in self._discovered_clients:
                if client["esl_id"] == esl_id:
                    client["deregistered"] = True
                    break
            self.discovered_clients_received.emit(self._discovered_clients.copy())
            self.scan_status_changed.emit(f"ESL {esl_id} deregistered.")
            logger.info("Deregistration confirmed.")

    @Slot()
    def _check_register_all(self):
        if self._workflow != "register_all":
            return
        self._workflow_attempts += 1
        try:
            registers = self._client.read_registers(registeraddress=1010, number_of_registers=7, functioncode=3)
            status_flags = registers[2] 
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError) as error:
            self._finish_register_all(False, 0, f"Failed to read registration status: {error}")
            return
        register_all_active = bool(status_flags & (1 << 1))
        if not register_all_active:
            self._finish_register_all(True, registers[3])
            return
        if self._workflow_attempts >= 60:
            self._finish_register_all(False, registers[3], "Register All timed out.")

    def _finish_register_all(self, success, registered_count, message=None):
        if self._register_timer is not None:
            self._register_timer.stop()
        self._workflow = None
        if message:
            self.operation_failed.emit(message)
        self.register_all_finished.emit(success, registered_count)
        self.scan_status_changed.emit(
            f"Registered {registered_count}/{self._expected_registered_count} clients."
            if success else "Register All failed.")
        logger.info(f"Registerd {registered_count}/{self._expected_registered_count} clients")

    @Slot(int)
    def set_poll_period(self, seconds):
        if self._workflow is not None or self._pending_train_command is not None:
            self.operation_failed.emit("Another operation is already running.")
            return
        if self._send_command(256, 0, seconds, 0):
            self.scan_status_changed.emit(f"Poll period set. Poll period:{seconds}s.")
            logger.info(f"Poll period changed, poll period: {seconds}s")

    @Slot()
    def sync_group(self):
        if self._workflow is not None or self._pending_train_command is not None:
            self.operation_failed.emit("Another operation is already running.")
            return
        if self._send_command(48, 0, 0, 0):
            self.scan_status_changed.emit(f"Synced.")
            logger.info("Synchronization complete.")

    @Slot()
    def start_train(self):
        self._begin_train_command(49, True)

    @Slot()
    def logical_stop(self):
        if self._pending_train_command is not None:
            return
        if self._send_command(50, 0, 0, 0):
            self.scan_status_changed.emit("Logical stop command sent.")
            logger.info("Logical stop sent.")

    @Slot()
    def full_train_stop(self):
        self._begin_train_command(51, False)

    def _begin_train_command(self, command, target_running):
        if self._pending_train_command is not None:
            return
        if not self._connected or self._client is None or self._polling or self._workflow is not None:
            self.operation_failed.emit("Cannot change train state while another operation is running.")
            self._set_state("train_command_pending", False)
            if target_running:
                self._set_state("train_running", False)
            return
        self.set_monitoring_enabled(False)
        self._pending_train_command = command
        self._pending_train_state = target_running
        self._train_command_attempts = 0
        self._set_state("train_command_pending", True)
        if target_running:
            self._set_state("train_running", True)
        self._attempt_train_command()

    @Slot()
    def _attempt_train_command(self):
        command = self._pending_train_command
        if command is None:
            return
        self._train_command_attempts += 1
        if self._send_command(command, report_failure=False):
            target_running = self._pending_train_state
            self._pending_train_command = None
            self._pending_train_state = None
            self._set_state("train_running", target_running)
            self._set_state("train_command_pending", False)
            self.scan_status_changed.emit("Train started." if target_running else "Full train stop command accepted.")
            self._monitor_resume_timer.start(3000)
            return
        if self._train_command_attempts == 1:
            action = "start" if self._pending_train_state else "stop"
            self.scan_status_changed.emit(f"Train {action} command not accepted; retrying.")
        self._train_command_timer.start(1000)

    def _finish_workflow(self, message):
        failed_workflow = self._workflow
        if self._workflow_timer is not None:
            self._workflow_timer.stop()
        if self._register_timer is not None:
            self._register_timer.stop()
        self._workflow = None
        if failed_workflow == "scan":
            self._set_state("scanning", False)
        self.operation_failed.emit(message)
        self.scan_status_changed.emit(message)

    @Slot()
    def disconnect(self):
        self._train_command_timer.stop()
        self._pending_train_command = None
        self._pending_train_state = None
        self._set_state("train_command_pending", False)
        self._set_state("train_running", False)
        self.set_monitoring_enabled(False)
        self.stop_polling()
        if self._workflow_timer is not None:
            self._workflow_timer.stop()
        if self._register_timer is not None:
            self._register_timer.stop()
        self._workflow = None
        self._set_state("scanning", False)
        self._set_state("polling", False)
        self._set_state("registered", False)
        self._set_state("synced", False)
        self._discovered_clients = []
        self.discovered_clients_received.emit([])
        if self._client is not None:
            try:
                if self._client.serial.is_open:
                    self._client.serial.close()
            except (OSError, IOError) as error:
                self.error_occurred.emit(f"Error closing COM port: {error}")
            finally:
                self._client = None
        logger.info("Disconnected from COM Port.")
        self._connected = False
        self._set_state("connected", False)
        self.connection_changed.emit(False)

    @Slot(int)
    def set_poll_interval(self, poll_interval):
        self._poll_interval = poll_interval
        logger.info(f"New poll interval = {self._poll_interval}ms")

    @Slot()
    def start_polling(self):
        if not self._connected or self._client is None:
            return
        self._monitor_resume_timer.stop()
        self._set_state("_monitoring_enabled", False)
        if self._monitor_timer is not None:
            self._monitor_timer.stop()
        if self._poll_timer is None:
            self._poll_timer = QTimer(self)
            self._poll_timer.timeout.connect(self._poll)
        logger.info("Polling started...")
        self._polling = True
        self._set_state("polling", True)
        self.polling_changed.emit(True)
        self._poll_timer.start(self._poll_interval)
        logger.info(f"Polling started, interval = {self._poll_interval} ms")
        self._poll()

    @Slot()
    def _poll(self):
        if not self._connected or self._client is None:
            return
        try:
            print(f"\nRead started at {datetime.now()}")
            registers = self._client.read_registers(
                registeraddress=0,
                number_of_registers=119,
                functioncode=3)
            registers_2 = self._client.read_registers(
                registeraddress=119,
                number_of_registers=21,
                functioncode=3)
            print(f"Response received at {datetime.now()}")
            registers.extend(registers_2)
            print(registers)
            self.data_received.emit(registers)
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError) as error:
            print(f"Read error: {error}")
            self.data_received.emit([])

    @Slot()
    def stop_polling(self):
        self._polling = False
        self._set_state("polling", False)
        self.polling_changed.emit(False)
        if self._poll_timer is not None:
            self._poll_timer.stop()
        logger.info("Polling stopped.")

    @Slot()
    def shutdown(self):
        self._train_command_timer.stop()
        self.set_monitoring_enabled(False)
        if self._workflow_timer is not None:
            self._workflow_timer.stop()
        if self._register_timer is not None:
            self._register_timer.stop()
        self._workflow = None
        self._pending_train_command = None
        self._pending_train_state = None
        self._set_state("train_command_pending", False)
        self._set_state("train_running", False)
        self.stop_polling()
        try:
            if self._client is not None:
                if self._client.serial.is_open:
                    self._client.serial.close()
        except (OSError, IOError) as error:
            self.error_occurred.emit(f"Error: {error}")
        finally:
            self._client = None
            self._connected = False
            self._polling = False
            self.shutdown_complete.emit()
