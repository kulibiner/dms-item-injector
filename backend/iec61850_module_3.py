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
        """
        Initiate connection to IED Device

        Raises:
            RuntimeError: when failed to connect
        """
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


    def init(self, host:str , port:int):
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


    def get_logical_dn(self):
        pass


    def _read_ref(self, con, full_ref: str):
        """
        Read single value from IED and need to initiate con
        
        Args:
            con: connection object 
            full_ref: Fullpath data object, e.g. "IED/Measurement.PPV.phsAB.cVal.mag.f"

        Returns:
            Value from IED (bool / float / int / str)
        
        Raises:
            RuntimeError: when failed to read value
        
        """
        parent_ref, name = full_ref.rsplit(".", 1)

        # Getting FC
        lst, err = iec61850.IedConnection_getDataDirectoryFC(con, parent_ref)

        if err != iec61850.IED_ERROR_OK:
            raise RuntimeError(f"Failed to get FC from IED {parent_ref}. {err}")

        fc = None

        with LinkedListGuard(lst) as guard:
            for entry in guard:
                m = re.fullmatch(r"(.+)\[(\w+)\]", entry)
                if m and m.group(1) == name:
                    fc = getattr(iec61850, f"IEC61850_FC_{m.group(2)}")
                    # return fc
        
        # Reading Value
        mms, err = iec61850.IedConnection_readObject(con, full_ref, fc)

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


    def read_any(self, logical_device:str, logical_node:str, refs: str | list[str]):
        """
        Read single or multiple value from IED

        Args:
            logical_device: Logical Device/LD from IED
            logical_node: Logical Node/LN from IED
            refs: Single data attribute path ("PPV.phsAB.cVal.mag.f"). or a list of them

        Returns:
            Single value from IED if ``refs`` is str. or list of values

        Raises:
            RuntimeError: when failed to read any value from IED
        """
        if isinstance(refs, str):
            single = True
            ref_list = [refs]
        else:
            single = False
            ref_list = list(refs)

        prefix = f"{logical_device}/{logical_node}"

        values = []
        with self._connect() as con:
            for ref in ref_list:
                value = self._read_ref(con, f"{prefix}.{ref}")
                values.append(value)

        if single:
            return values[0]

        return values


# For testing only !!
#  Comment the code below

if __name__ == "__main__":
    ied = IEDViewer()

    ied.init("127.0.0.1", 102)
    # print(ied.logicalDevice)
    # print(ied.logicalMatrix["B1Q32FN4Measurements"])
    # print(ied.get_attribute_fc("B1Q32FN4Measurements/PriFouMMXU1.PPV.phsAB.cVal.mag.f"))

    listVal = [
        "PPV.phsAB.cVal.mag.f",
        "PPV.phsBC.cVal.mag.f",
        "PPV.phsCA.cVal.mag.f",
        "PhV.phsA.cVal.mag.f",
        "PhV.phsB.cVal.mag.f",
        "PhV.phsC.cVal.mag.f",
        "Hz.mag.f",
    ]

    singleVal = "PPV.phsAB.cVal.mag.f"

    # while True:
    #     time.sleep(0.5)
    #     timeStart = time.perf_counter()
    #     val = ied.read_any("B1Q32FN4Measurements", "PriFouMMXU1", singleVal)    
    #     elapsed = time.perf_counter() - timeStart
    #     print(f"Read Values: {val}, Waktu polling: {elapsed * 1000:.1f} ms")