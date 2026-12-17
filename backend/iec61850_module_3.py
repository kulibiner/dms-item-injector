import sys
import re
import time
from contextlib import contextmanager
import pyiec61850.pyiec61850 as iec61850
from pyiec61850.mms.utils import LinkedListGuard

FC_BY_NAME = {
    "MX": iec61850.IEC61850_FC_MX, "ST": iec61850.IEC61850_FC_ST,
    "CF": iec61850.IEC61850_FC_CF, "DC": iec61850.IEC61850_FC_DC,
    "SP": iec61850.IEC61850_FC_SP, "SV": iec61850.IEC61850_FC_SV,
}

def _err(result) -> int:
    """IedClientError code, whether the binding returns an int or a tuple like (None, 0)."""
    return result[-1] if isinstance(result, tuple) else result

class IEDViewer:
    def __init__(self):
        self.host: str | None = None
        self.port: int | None = None
        self.logicalDevice: list[str] = []
        self.logicalMatrix: dict[str, list[str]] = {}

    @contextmanager
    def _connect(self):
        host, port = self.host, self.port

        if not host and not port:
            raise RuntimeError(f"IP or Port can't be blank")

        con = iec61850.IedConnection_create()

        try:
            err = _err(iec61850.IedConnection_connect(con, host, port))

            if err != iec61850.IED_ERROR_OK:
                raise RuntimeError(f"Failed to connect with IED {err}")

            yield con

        finally:
            iec61850.IedConnection_close(con)
            iec61850.IedConnection_destroy(con)


    def init(self, host:int , port:int):
        """
        Initialize communication with IED and extract all logical device/node

        Args:
            host: IEDs IP Address
            port: IEDs Port
        
        Raises:
            RuntimeErrpr: when failed to getting LD/LN
        """
        self.host, self.port = host, port

        print("Getting data from IEDs ...")

        with self._connect() as con:
            ld_list, err = iec61850.IedConnection_getLogicalDeviceList(con)

            if err != iec61850.IED_ERROR_OK:
                raise RuntimeError(f"Failed to discover logical Device. => {err}")

            # Discover all logical device
            with LinkedListGuard(ld_list) as guard:
                self.logicalDevice = [name for name in guard]

            # Discover logical node in all logical device
            for ld in self.logicalDevice:
                ln_list, err = iec61850.IedConnection_getLogicalDeviceDirectory(con, ld)

                if err != iec61850.IED_ERROR_OK:
                    raise RuntimeError(f"Failed to discover logical node. => {err}")

                with LinkedListGuard(ln_list) as guard:
                    self.logicalMatrix[ld] = [name for name in guard]



    def read_any(self, logical_device, logical_node, refs, fc):
        """
        Read any formatted value from IEDs
        
        Args:
            logical_device: Logical Device from IED
            logical_node: Logical Node from IED

        Returns:
            Value from IED
        
        Raises:
            RuntimeError: when failed to read value
        
        """
        full_refs = f"{logical_device}/{logical_node}.{refs}"
        
        with self._connect() as con:

            # Getting FC


            mms, err = iec61850.IedConnection_readObject(con, full_refs, fc)

            if err != iec61850.IED_ERROR_OK:
                print("Failed to get value from IED. => {err}")

            try:
                t = iec61850.MmsValue_getType(mms)
                if t == iec61850.MMS_BOOLEAN:
                    return iec61850.MmsValue_getBoolean(mms)
                if t == iec61850.MMS_FLOAT:
                    return iec61850.MmsValue_toFloat(mms)
                if t == iec61850.MMS_INTEGER:
                    return iec61850.MmsValue_toInt64(mms)
                if t == iec61850.MMS_UNSIGNED:
                    return iec61850.MmsValue_toUint32(mms)
                if t == iec61850.MMS_VISIBLE_STRING:
                    return iec61850.MmsValue_toString(mms)

                return f"MMS Value not handled. => {t}"
            finally:
                iec61850.MmsValue_delete(mms)

    def get_attribute_fc(self, data_ref: str) -> dict[str, int]:
        """data_ref contoh: 'LD/PriFouMMXU1.PPV' -> {'phsAB': FC_MX, 'q': ..., ...}"""
        with self._connect() as con:

            lst, err = iec61850.IedConnection_getDataDirectoryFC(con, data_ref)
            if err != iec61850.IED_ERROR_OK:
                raise RuntimeError(f"getDataDirectoryFC({data_ref}) failed, error code {err}")

            result: dict[str, list[int]] = {}
            with LinkedListGuard(lst) as guard:
                for entry in guard:
                    print("raw:", entry)                      # sementara, untuk melihat isi mentahnya
                    m = re.fullmatch(r"(.+)\[(\w+)\]", entry)
                    if m and m.group(2) in FC_BY_NAME:
                        result.setdefault(m.group(1), []).append(FC_BY_NAME[m.group(2)])
            return result
            

if __name__ == "__main__":
    ied = IEDViewer()

    ied.init("127.0.0.1", 102)
    # print(ied.logicalDevice)
    # print(ied.logicalMatrix["B1Q32FN4Measurements"])
    print(ied.get_attribute_fc("B1Q32FN4Measurements/PriFouMMXU1.PPV.phsAB.cVal.mag.f"))

    # while True:
    #     time.sleep(1)
    #     val = ied.read_any("B1Q32FN4Measurements", "PriFouMMXU1", "PPV.phsAB.cVal.mag.f", iec61850.IEC61850_FC_MX)    
    #     print(f"Tegangan AB: {val}")