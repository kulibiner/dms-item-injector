import sys
import pyiec61850.pyiec61850 as iec61850
from pyiec61850.mms.utils import LinkedListGuard
import time


def _err(result) -> int:
    """IedClientError code, whether the binding returns an int or a tuple like (None, 0)."""
    return result[-1] if isinstance(result, tuple) else result


class IEDViewer:
    def __init__(self):
        self.ip: str | None = None
        self.port: int | None = None
        self.logicalDevice: list[str] = []
        self.logicalNodeMatrix: dict[str, list[str]] = {}

    def __connect(self):
        host, port = self.ip, self.port
        con = iec61850.IedConnection_create()

        try:
            err = _err(iec61850.IedConnection_connect(con, host, port))

            return con
        except RuntimeError as e:
            pass

    def init(self, host: str, port: int):
        """
        Initialize communication and get Logical Device, Logical Node

        Args:
            host: IP Address IED
            port: Port IED

        Raises:
            RuntimeError: when fail to connect or get logical device/node
        """
        self.ip, self.port = host, port
        con = iec61850.IedConnection_create()

        try:
            err = _err(iec61850.IedConnection_connect(con, host, port))
            if err != iec61850.IED_ERROR_OK:
                raise RuntimeError(f"connect failed, error code {err}")

            device_list, err = iec61850.IedConnection_getLogicalDeviceList(con)
            if err != iec61850.IED_ERROR_OK:
                raise RuntimeError(f"getLogicalDeviceList failed, error code {err}")

            with LinkedListGuard(device_list) as guard:
                self.logicalDevice = [name for name in guard]

            for ld in self.logicalDevice:

                ln_list, err = iec61850.IedConnection_getLogicalDeviceDirectory(con, ld)

                if err != iec61850.IED_ERROR_OK:
                    raise RuntimeError(f"getLogicalDeviceDirectory({ld}) failed, error code {err}")
                
                with LinkedListGuard(ln_list) as guard:
                    self.logicalNodeMatrix[ld] = [name for name in guard]
        finally:
            iec61850.IedConnection_close(con)
            iec61850.IedConnection_destroy(con)


    def getLogicalNode(self):
        if not self.ip and not self.port:
            raise RuntimeError(f"Error, koneksi belum diinisiasi")

        

    def read_value(self, logicalDevice:str, logicalNode:str, dataObject:str):

        host, port = self.ip, self.port
        con = iec61850.IedConnection_create()

        dir = f"{logicalDevice}/{logicalNode}.{dataObject}"

        try:
            err = _err(iec61850.IedConnection_connect(con, host, port))
            if err != iec61850.IED_ERROR_OK:
                raise RuntimeError(f"connect failed, error code {err}")

            value, err = iec61850.IedConnection_readFloatValue(con, dir, iec61850.IEC61850_FC_MX)

            if err != iec61850.IED_ERROR_OK:
                raise RuntimeError(f"Read failed {err}")

            return value

        finally:
            iec61850.IedConnection_close(con)
            iec61850.IedConnection_destroy(con)





if __name__ == "__main__":
    try:
        ied = IEDViewer()
        ied.init("127.0.0.1", 102)

        # print(ied.logicalDevice)
        # for ld, nodes in ied.logicalNodeMatrix.items():
        #     print(ld, nodes)


        # print(f"{ied.logicalDevice}")
        # print(f"{ied.logicalNodeMatrix["B1Q32FN4Measurements"]}")

        while True:
            val = ied.read_value("B1Q32FN4Measurements", "PriFouMMXU1", "PPV.phsAB.cVal.mag.f")
            print(val)
            time.sleep(3)
            

    except RuntimeError as e:
        print(e)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(1)