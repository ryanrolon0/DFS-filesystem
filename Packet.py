###############################################################################
#
# Filename: Packet.py
# Author: Jose R. Ortiz and ... (hopefully some students contribution)
#
# Description:
#   Packet creation support library for the DFS project.
#

import json


class Packet:
    def __init__(self):
        self.commands = ["reg", "list", "put", "get", "dblks"]
        self.packet = {}

    def getEncodedPacket(self):
        """Return a JSON-serialized packet as bytes, ready for socket.sendall()."""
        return json.dumps(self.packet).encode("utf-8")

    def getCommand(self):
        """Return the command type of a packet."""
        return self.packet.get("command")

    def getAddr(self):
        """Return the IP address of a server."""
        return self.packet.get("addr")

    def getPort(self):
        """Return the port number of a server."""
        return self.packet.get("port")

    def DecodePacket(self, packet):
        """Decode a serialized message into this packet object."""
        if isinstance(packet, bytes):
            packet = packet.decode("utf-8")
        self.packet = json.loads(packet)

    def BuildRegPacket(self, addr, port):
        """Build a registration packet."""
        self.packet = {"command": "reg", "addr": addr, "port": port}

    def BuildListPacket(self):
        """Build a list packet for file listing."""
        self.BuildCommand("list")

    def BuildListResponse(self, lfiles):
        """Build a list response packet."""
        self.packet = {"files": lfiles}

    def getFileArray(self):
        """Return the file list from a response packet."""
        return self.packet.get("files")

    def BuildGetPacket(self, fname):
        """Build a get packet to get fname."""
        self.BuildCommand("get")
        self.packet["fname"] = fname

    def BuildPutPacket(self, fname, fsize):
        """Build a put packet to put fname and its file size."""
        self.BuildCommand("put")
        self.packet["fname"] = fname
        self.packet["fsize"] = fsize

    def BuildDataBlockPacket(self, fname, block_list):
        """Build a data block packet containing a file name and its blocks."""
        self.BuildCommand("dblks")
        self.packet["blocks"] = block_list
        self.packet["fname"] = fname

    def BuildGetDataBlockPacket(self, blockid):
        """Build a request packet for a data block."""
        self.BuildCommand("get")
        self.packet["blockid"] = blockid

    def getBlockID(self):
        """Return the block ID from a packet."""
        return self.packet.get("blockid")

    def getFileInfo(self):
        """Return the file name and size from a packet."""
        if "fname" in self.packet and "fsize" in self.packet:
            return self.packet["fname"], self.packet["fsize"]
        return None

    def getFileName(self):
        """Return the file name from a packet."""
        return self.packet.get("fname")

    def BuildGetResponse(self, metalist, fsize):
        """Build a response containing data-node servers and file size."""
        self.packet["servers"] = metalist
        self.packet["fsize"] = fsize

    def BuildPutResponse(self, metalist):
        """Build a response containing available data-node servers."""
        self.packet["servers"] = metalist

    def getDataNodes(self):
        """Return the list of data servers."""
        return self.packet.get("servers")

    # My defined function for fetching file size
    def getFileSize(self):
        return self.packet.get("fsize")

    def getDataBlocks(self):
        """Return the list of data blocks."""
        return self.packet.get("blocks")

    def BuildCommand(self, cmd):
        """Build a packet of the specified command type."""
        if cmd in self.commands:
            self.packet = {"command": cmd}
