from pyiec61850.mms import MMSClient, MMSError

class IEDViewer:
    def __init__(self):
        self.ip:str = None
        self.port:int = None
        self.client: MMSClient | None = None

    def init(self, IPAddress:str, port:int = 102):
        """
        Initialize communication to IEDs

        Args:
            IPAddress: IP Address of IED
            port: port of IED (default = 102)

        Raises:
            MMSError: When connection failed
        """
        self.ip = IPAddress
        self.port = port

        self.client = MMSClient(host = self.ip, port = self.port)

        if not self.client.connect():
            self.client = None
            raise MMSError(f"Error while connecting to {self.ip}:{self.port}")

        print(f"Connected to {self.ip}:{self.port}")


    def getLogicalDevice(self):
        """
        Get Logical Device from IED

        Returns:
            List of logical device
        """
        if not self.client:
            raise MMSError(f"Communication not initiliazed yet")

        with self.client as client:
            print(f"Loading data from IED...")
            return client.get_logical_devices()


    def getLogicalNode(self, LogicalDevice:str):
        """
        Get Logical Node from IED

        Args:
            LogicalDevice: Logical Device from IED

        Returns:
            List of logical node from selected Logical Device
        """
        if not self.client:
            raise MMSError(f"Communication not initiliazed yet")

        with self.client as client:
            print(f"Loading data from /{LogicalDevice}...")
            return client.get_logical_nodes(LogicalDevice)


    def getDataObject(self, LogicalDevice:str, LogicalNode:str):
        """
        Get Data Object from IED

        Args:
            LogicalNode: Logical Node from IED

        Returns:
            List of data object from selected Logical Node
        """
        if not self.client:
            raise MMSError(f"Communication not initiliazed yet")

        with self.client as client:

            print(f"Loading data from /{LogicalDevice}/{LogicalNode}...")
            return client.get_data_objects(LogicalDevice, LogicalNode)


    def getVendorName(self):
        """
        Get IED Vendor Name

        Returns:
            Vendor name

        Raises:
            MSError
        """
        try:
            client = self.client

            identity = client.get_server_identity()

            return identity.vendor
        except MMSError as e:
            return e

        
    def getIEDModel(self):
        """
        Get IED Model name

        Returns:
            IED name
        
        Raises:
            MSError
        """
        try:
            client = self.client

            identity = client.get_server_identity()

            return identity.model
        except MMSError as e:
            return e



if __name__ == "__main__":
    IEDs = IEDViewer()

    try:
        IEDs.init("127.0.0.1", 102)

        # # Vendorname
        # vendorName = IEDs.getVendorName()
        # print(f"{vendorName}")

        # # IED Model
        # Model = IEDs.getIEDModel()
        # print(f"{Model}")

        # # Get Logical Device
        # LD = IEDs.getLogicalDevice()
        # print(f"{LD}")

        # # Get Logical Node
        # LN = IEDs.getLogicalNode("B1Q32FN4Measurements")
        # print(f"{LN}")

        # Get Data Object
        DO = IEDs.getDataObject("B1Q32FN4Measurements", "PriFouMMXU1")
        print(f"{DO}")

    except MMSError as e:
        print(f"Error : {e}")

    except KeyboardInterrupt:
        pass