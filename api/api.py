from PySide6.QtCore import QObject, Signal, QTimer, QThread, Slot, Qt
from datetime import datetime
import minimalmodbus

from models.esl import ESLData

class API(QObject):
    _connect_requested = Signal(dict)
    _disconnect_requested = Signal()
    _poll_interval_changed = Signal(object)
    _start_polling_requested = Signal()
    _stop_polling_requested = Signal()
    _shutdown_requested = Signal()

    connection_changed = Signal(bool)
    polling_changed = Signal(bool)
    error_occurred = Signal(str)
    configuration_changed = Signal(dict)
    shutdown_complete = Signal()
    data_received = Signal(list)

    def __init__(self):
        super().__init__()
        self._connected = False
        self._polling = False
        self._configuration = {}

        self._thread = QThread(self)
        self._modbus = Modbus()

        self._modbus.moveToThread(self._thread)
        self._modbus.connection_changed.connect(self._handle_connection_changed)
        self._modbus.polling_changed.connect(self._handle_polling_changed)
        self._modbus.error_occurred.connect(self.error_occurred)
        self._modbus.data_received.connect(self._handle_data_received)
        self._connect_requested.connect(self._modbus.connect, Qt.ConnectionType.QueuedConnection)
        self._poll_interval_changed.connect(self._modbus.set_poll_interval, Qt.ConnectionType.QueuedConnection)
        self._disconnect_requested.connect(self._modbus.disconnect, Qt.ConnectionType.QueuedConnection)
        self._start_polling_requested.connect(self._modbus.start_polling, Qt.ConnectionType.QueuedConnection)
        self._stop_polling_requested.connect(self._modbus.stop_polling, Qt.ConnectionType.QueuedConnection)
        self._shutdown_requested.connect(self._modbus.shutdown, Qt.ConnectionType.QueuedConnection)
        self._modbus.shutdown_complete.connect(self._thread.quit, Qt.ConnectionType.DirectConnection)
        self._thread.finished.connect(self._modbus.deleteLater)
        self._thread.start()

    def connect(self, configuration):
        self._configuration = configuration
        self.configuration_changed.emit(self._configuration)
        self._connect_requested.emit(self._configuration)

    def disconnect(self):
        self._disconnect_requested.emit()

    def start_polling(self):
        self._start_polling_requested.emit()

    def stop_polling(self):
        self._stop_polling_requested.emit()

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
                rfid = bytes(rfid_raw).decode("ascii", errors="replace")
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
                last_update = last_update
            ))
        return esls

    def shutdown(self):
        if self._thread.isRunning():
            self._shutdown_requested.emit()

    def _on_thread_finished(self):
        self.shutdown_complete.emit()


class Modbus(QObject):
    connection_changed = Signal(bool)
    polling_changed = Signal(bool)
    error_occurred = Signal(str)    
    data_received = Signal(list)
    shutdown_complete = Signal()

    def __init__(self):
        super().__init__()
        self._client = None
        self._configuration = {}
        self._connected = False
        self._poll_interval = 1000
        self._polling = False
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
            self.connection_changed.emit(True)
            print(f"Connected to port: {port}")
        except (OSError, IOError, ValueError, minimalmodbus.ModbusException) as error:
            self._client = None
            self._connected = False
            self.connection_changed.emit(False)
            self.error_occurred.emit(f"Failed to connect to the Modbus device: {error}")

    @Slot()
    def disconnect(self):
        self.stop_polling()
        if self._client is not None:
            try:
                if self._client.serial.is_open:
                    self._client.serial.close()
            except (OSError, IOError) as error:
                self.error_occurred.emit(f"Error closing COM port: {error}")
            finally:
                self._client = None
        self._connected = False
        self.connection_changed.emit(False)

    @Slot(int)
    def set_poll_interval(self, poll_interval):
        self._poll_interval = poll_interval
        print(f"New poll interval = {self._poll_interval}ms")

    @Slot()
    def start_polling(self):
        if not self._connected or self._client is None:
            return
        if self._poll_timer is None:
            self._poll_timer = QTimer(self)
            self._poll_timer.timeout.connect(self._poll)
        print("Polling started...")
        self._polling = True
        self.polling_changed.emit(True)
        self._poll_timer.start(self._poll_interval)
        print(f"Timer started, interval = {self._poll_interval} ms")
        self._poll()

    @Slot()
    def _poll(self):
        if not self._connected or self._client is None:
            return
        try:
            print("\nRead 1 started.")
            registers = self._client.read_registers(
                registeraddress=0,
                number_of_registers=119,
                functioncode=3)
            print(f"Response 1 received")
            print(f"Read 2 started")
            registers_2 = self._client.read_registers(
                registeraddress=119,
                number_of_registers=21,
                functioncode=3)
            print(f"Response 2 received")
            registers.extend(registers_2)
            print(f"{registers}\n")
            self.data_received.emit(registers)
        except (minimalmodbus.ModbusException, OSError, IOError, ValueError) as error:
            print(f"Read error: {error}")
            pass

    @Slot()
    def stop_polling(self):
        if self._poll_timer is not None:
            self._polling = False
            self.polling_changed.emit(False)
            self._poll_timer.stop()
            print("Polling stopped.")

    @Slot()
    def shutdown(self):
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

    