"""Hardware-independent replacement for :mod:`sbtse.worm`.

The implementation mirrors the public worm API, but returns synthetic values.
It is intended for application-level tests and must not be used to validate
signatures or the behavior of a real Swissbit TSE.
"""

import base64
import contextlib
import datetime
from collections.abc import Callable
from typing import BinaryIO, List


EMPTY_TAR = b"\0" * 1024
SERIAL_NUMBER_BYTES = bytes.fromhex(
    "2830082da4e1273d8839e46cd22d0029b88884e11ca176ea1793dc05ee72528f"
)
SIGNATURE_BYTES = b"Not a real signature, development only!"
CERTIFICATE = (
    "-----BEGIN CERTIFICATE-----\n"
    "MIIBkTCCATegAwIBAgIGAWzYF5flMAoGCCqGSM49BAMCMBYxFDASBgNVBAMMC1N3\n"
    "aXNzYml0IENBMB4XDTE5MDgyODExNTc1MFoXDTIwMDEzMDIzMDAwMFowEzERMA8G\n"
    "A1UEAwwIU3dpc3NiaXQwejAUBgcqhkjOPQIBBgkrJAMDAggBAQsDYgAEAUDr4gWW\n"
    "Z7CHTUOUZRgPE8+47qkHkYEE0Fuekq36+n6gZ81xUF3W0AECdp7GZwGxSLxP2MTN\n"
    "yEg1sga1dm3zVOp7jY7pChDhhcxbCUDsnjKuPiniBdGvT2T9WZI6laoNo1MwUTAM\n"
    "BgNVHRMBAf8EAjAAMA4GA1UdDwEB/wQEAwIFoDAWBgNVHSUBAf8EDDAKBggrBgEF\n"
    "BQcDATAZBgNVHREEEjAQgQ50ZXN0QHRlc3QudGVzdDAKBggqhkjOPQQDAgNIADBF\n"
    "AiBez72a1IeRrlM8QsvYxUc8iw/zmFQRJxkHAMpR/0T0TQIhAJBjMvO379XMREps\n"
    "fC9gNQASHAmPoPeose+TUjeM0iSk\n"
    "-----END CERTIFICATE-----"
)
PUBLIC_KEY_BYTES = base64.b64decode(
    "BLeuznbtm+K5m+o54L0MWSXR7TG5s0c7fKUdE2TLezRhgamafgOb+T55Hc2OXJlsH6c1F"
    "dmR6DplsFz1F6Z+TsvjgbO0vL2iIiST8sXEkXsZYzDP7tVX2rQE8eTbw1wzXg=="
)


def get_version() -> str:
    return "mock"


def is_online_sdk() -> bool:
    return False


def signature_algorithm() -> str:
    return "ecdsa-plain-SHA384"


def log_time_format() -> str:
    return "unixTime"


class BaseWormContext:
    USER_ADMIN = 1
    USER_TIME_ADMIN = 2
    USER_LOGGER = 3

    def __init__(self):
        self._closed = False
        self._initialized = True
        self._registered_clients = ["TEST"]
        self._started_transactions = {}
        self._next_transaction_id = 1
        self._last_transaction = None
        self._ctss_enabled = True
        self._export_on_csp_failure = True

    def close(self):
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def keepalive_configure(self, seconds: int):
        pass

    def keepalive_disable(self):
        pass

    def info(self) -> dict:
        return {
            "isDevelopmentFirmware": True,
            "capacity": 1_000_000,
            "size": 1_000_000,
            "hasValidTime": True,
            "hasPassedSelfTest": True,
            "isCtssInterfaceActive": self._ctss_enabled,
            "isExportEnabledIfCspTestFails": self._export_on_csp_failure,
            "initializationState": (
                "WORM_INIT_INITIALIZED"
                if self._initialized
                else "WORM_INIT_UNINITIALIZED"
            ),
            "hasChangedAdminPuk": True,
            "hasChangedAdminPin": True,
            "hasChangedTimeAdminPuk": True,
            "hasChangedTimeAdminPin": True,
            "hasChangedLoggerPuk": True,
            "hasChangedLoggerPin": True,
            "timeUntilNextSelfTest": 1_000_000,
            "startedTransactions": len(self._started_transactions),
            "maxStartedTransactions": 128,
            "createdSignatures": 12_345,
            "maxSignatures": 10_000_000,
            "remainingSignatures": 9_987_655,
            "maxTimeSynchronizationDelay": 1_000,
            "maxUpdateDelay": 1_000,
            "tsePublicKey": PUBLIC_KEY_BYTES,
            "timeUntilNextTimeSynchronization": 100,
            "tseSerialNumberBytes": SERIAL_NUMBER_BYTES,
            "tseSerialNumberHex": SERIAL_NUMBER_BYTES.hex(),
            "tseCertificationId": "MOCK-CERTIFICATION-12345",
            "registeredClients": len(self._registered_clients),
            "maxRegisteredClients": 128,
            "certificateExpirationDate": datetime.datetime(
                datetime.date.today().year + 1,
                12,
                31,
                12,
                tzinfo=datetime.timezone.utc,
            ),
            "tarExportSizeInSectors": 2,
            "tarExportSize": len(EMPTY_TAR),
            "hardwareVersion": 1,
            "softwareVersion": 1,
            "formFactor": "USB",
        }

    def flash_health(self) -> dict:
        return {
            "uncorrectableEccErrors": 0,
            "percentageRemainingSpareBlocks": 100,
            "percentageRemainingEraseCounts": 0,
            "percentageRemainingTenYearsDataRetention": 99,
            "needsReplacement": False,
        }

    def run_self_test(self, client_id):
        pass

    def factory_reset(self):
        self._initialized = False
        self._registered_clients = []
        self._started_transactions = {}
        self._last_transaction = None

    def needs_setup(self):
        return not self._initialized

    def startup(self, client_id: str, admin_pin: str, autopilot: bool = True):
        self._initialized = True
        self._registered_clients = list(
            dict.fromkeys([*self._registered_clients, client_id])
        )

    def setup(
        self,
        client_id: str,
        admin_pin: str,
        admin_puk: str,
        time_admin_pin: str,
        credential_seed="SwissbitSwissbit",
    ):
        assert len(admin_pin) == 5
        assert len(admin_puk) == 6
        assert len(time_admin_pin) == 5
        self._initialized = True
        self._registered_clients = [client_id]

    def setup_ext(
        self,
        client_id: str,
        admin_pin: str,
        admin_puk: str,
        time_admin_pin: str,
        credential_seed="SwissbitSwissbit",
        enable_autopilot: bool = True,
    ):
        self.setup(
            client_id,
            admin_pin,
            admin_puk,
            time_admin_pin,
            credential_seed,
        )

    def ctss_enable(self):
        self._ctss_enabled = True

    def ctss_disable(self):
        self._ctss_enabled = False

    def initialize(self):
        self._initialized = True

    def decommission(self):
        self._initialized = False

    def update_time(self, time=None):
        pass

    def bundled_firmware_update_available(self) -> bool:
        return False

    def bundled_firmware_update_apply(self):
        pass

    def enable_export_if_csp_test_fails(self):
        self._export_on_csp_failure = True

    def disable_export_if_csp_test_fails(self):
        self._export_on_csp_failure = False

    def register_client(self, client_id: str):
        if client_id not in self._registered_clients:
            self._registered_clients.append(client_id)

    def deregister_client(self, client_id: str):
        if client_id in self._registered_clients:
            self._registered_clients.remove(client_id)

    def list_registered_clients(self) -> List[str]:
        return list(self._registered_clients)

    def login_as_admin(self, pin: str):
        pass

    def login_as_time_admin(self, pin: str):
        pass

    def logout_as_admin(self):
        pass

    def logout_as_time_admin(self):
        pass

    def unblock(self, user: int, puk: str, new_pin: str):
        assert len(new_pin) == 5
        assert len(puk) == 6

    def change_puk(self, user: int, puk: str, new_puk: str):
        assert len(puk) == 6
        assert len(new_puk) == 6

    def change_pin(self, user: int, pin: str, new_pin: str):
        assert len(new_pin) == 5
        assert len(pin) == 5

    def change_time_admin_pin(self, pin: str, new_pin: str):
        self.change_pin(self.USER_TIME_ADMIN, pin, new_pin)

    def derive_initial_credentials(self, credential_seed="SwissbitSwissbit") -> dict:
        return {
            "adminPuk": "123456",
            "adminPin": "12345",
            "timeAdminPin": "12345",
            "timeAdminPuk": "123456",
            "loggerPin": "12345",
            "loggerPuk": "123456",
        }

    def _transaction_response(self, transaction_number):
        return {
            "logTime": int(datetime.datetime.now().timestamp()),
            "serialNumberHex": SERIAL_NUMBER_BYTES.hex(),
            "serialNumberBytes": SERIAL_NUMBER_BYTES,
            "signatureCounter": transaction_number * 2,
            "transactionNumber": transaction_number,
            "signatureBytes": SIGNATURE_BYTES,
            "signatureBase64": base64.b64encode(SIGNATURE_BYTES).decode(),
        }

    def transaction_start(self, client_id: str, process_data: str, process_type: str):
        transaction_number = self._next_transaction_id
        self._next_transaction_id += 1
        self._started_transactions[transaction_number] = client_id
        response = self._transaction_response(transaction_number)
        self._last_transaction = response
        return response

    def transaction_update(
        self, client_id: str, transaction_id: int, process_data: str, process_type: str
    ):
        self._started_transactions.setdefault(transaction_id, client_id)
        response = self._transaction_response(transaction_id)
        self._last_transaction = response
        return response

    def transaction_finish(
        self, client_id: str, transaction_id: int, process_data: str, process_type: str
    ):
        self._started_transactions.pop(transaction_id, None)
        response = self._transaction_response(transaction_id)
        self._last_transaction = response
        return response

    def last_transaction(self, client_id: str = None):
        return self._last_transaction or self._transaction_response(1)

    def list_started_transactions(self, client_id: str = None):
        return [
            transaction_id
            for transaction_id, owner in self._started_transactions.items()
            if client_id is None or owner == client_id
        ]

    def _entry(self, entry_id: int = 1) -> dict:
        return {
            "isValid": True,
            "id": entry_id,
            "type": "WORM_ENTRY_TYPE_TRANSACTION",
            "message": b"mock-log-message",
            "processData": b"mock-process-data",
        }

    def first_entry(self) -> dict:
        return self._entry(1)

    def last_entry(self) -> dict:
        return self._entry(1)

    def entry_by_id(self, entry_id: int) -> dict:
        return self._entry(entry_id)

    def iterate_entries(self, start_at: int = 0):
        yield self._entry(start_at or 1)

    def get_log_message_certificate(self) -> str:
        return CERTIFICATE

    def export_tar(
        self,
        target: BinaryIO,
        start_date: datetime.datetime = None,
        end_date: datetime.datetime = None,
        client_id: str = None,
        start_transaction: int = None,
        end_transaction: int = None,
    ):
        if (start_date is not None or end_date is not None) and (
            start_transaction is not None or end_transaction is not None
        ):
            raise ValueError("You can either filter by date or transaction")
        target.write(EMPTY_TAR)

    def export_tar_incremental(
        self,
        last_state: bytes | None = None,
        max_export_size: int = 0,
        callback: Callable[[bytes, int, int, int, None], int] = None,
        target: BinaryIO = None,
    ):
        if callback:
            callback(EMPTY_TAR, len(EMPTY_TAR), 2, 2, None)
        elif target:
            target.write(EMPTY_TAR)
        else:
            raise ValueError(
                "must give callback or target file object to "
                "export_tar_incremental"
            )
        return b"mock-incremental-state", True, 1, 2

    def worm_export_tar_incremental_size(self, last_state: bytes | None = None):
        return len(EMPTY_TAR)

    def delete_stored_data(self):
        self._last_transaction = None
        self._started_transactions = {}


class LocalWormContext(BaseWormContext):
    def __init__(self, mount_point: str):
        super().__init__()
        self.mount_point = mount_point


class LANWormContext(BaseWormContext):
    def __init__(self, url: str, api_token: str):
        super().__init__()
        self.url = url
        self.api_token = api_token
        self.selected_tse = None

    def select_tse(self, serial_number: str):
        self.selected_tse = serial_number

    @contextlib.contextmanager
    def lock_tse(self):
        yield

    def list_connected_tses(self) -> List[str]:
        return [SERIAL_NUMBER_BYTES.hex()]
