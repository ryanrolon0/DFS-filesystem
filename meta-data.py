###############################################################################
#
# Filename: meta-data.py
# Author: Jose R. Ortiz and ... (hopefully some students contribution)
#
# Description:
#   MySQL support library for the DFS project. Database info for the
#   metadata server.
#

from mds_db import *
from Packet import *
import sys
import socketserver

DEBUG = 0

# Predefined function
def usage():
    print("Usage: python {} <port, default=8000>".format(sys.argv[0]))
    sys.exit(0)


class MetadataTCPHandler(socketserver.BaseRequestHandler):

    def handle_reg(self, db, p):
        """
        Register a new DFS client.
        ACK if successfully registered, NAK on error, or DUP if the IP
        address and port are already registered.
        """
        try:
            id = db.AddDataNode(p.getAddr(), p.getPort())
            if id:
                self.request.sendall(b"ACK")
            else:
                self.request.sendall(b"DUP")
        except Exception:
            self.request.sendall(b"NAK")

    def handle_list(self, db):
        # Get the file list from the database and send it to the client.
        try:
            filesArr = db.GetFiles()
            p = Packet()
            p.BuildListResponse(filesArr)
            self.request.sendall(p.getEncodedPacket())

        # Return NAK on error
        except Exception:
            self.request.sendall(b"NAK")

    def handle_put(self, db, p):
        """Insert a new file into the database and return data nodes."""
        info = p.getFileInfo()
        nodes = db.GetDataNodes()

        # Makes sure that no copy is allowed if total amount of data nodes is odd
        if len(nodes) % 2 == 1:
            self.request.sendall(b"NOP")
            return

        # Return error something went wrong
        if info is None:
            self.request.sendall(b"NAK")
            return

        # Insert the file's inode to the database and send the response with the
        # data nodes
        if db.InsertFile(info[0], info[1]):
            pk = Packet()
            pk.BuildPutResponse(db.GetDataNodes())
            self.request.sendall(pk.getEncodedPacket())
        # Return DUP if the file's inode is already in the database
        else:
            self.request.sendall(b"DUP")

    def handle_get(self, db, p):
        """Return the data nodes containing a requested file."""
        fsize = None
        file = p.getFileName()

        # Fetch the requested file's inode
        fsize, blocks = db.GetFileInode(file)

        # If file exists send the response
        if fsize:
            p.BuildGetResponse(blocks, fsize)
            self.request.sendall(p.getEncodedPacket())
        # If not, send a not found flag
        else:
            self.request.sendall(b"NFOUND")

    def handle_blocks(self, db, p):
        """Add data blocks to the file inode."""
        blocks = p.getDataBlocks()
        file = p.getFileName()

        # If inode insertion is successful return ACK else NAK
        if db.AddBlockToInode(file, blocks):
            self.request.sendall(b"ACK")
        else:
            self.request.sendall(b"NAK")

    # Predefined skeleton
    def handle(self):
        # Establish a connection with the local database.
        db = mds_db("dfs.db")
        db.Connect()

        try:
            # Define a packet object to decode incoming messages.
            p = Packet()

            # Receive a message from a list, data-node, or copy client.
            msg = self.request.recv(1024)
            if DEBUG:
                print(msg, type(msg))

            # Decode the received packet.
            p.DecodePacket(msg)

            # Extract the command from the packet.
            cmd = p.getCommand()

            # Invoke the appropriate action.
            if cmd == "reg":
                self.handle_reg(db, p)
            elif cmd == "list":
                self.handle_list(db)
            elif cmd == "put":
                self.handle_put(db, p)
            elif cmd == "get":
                self.handle_get(db, p)
            elif cmd == "dblks":
                self.handle_blocks(db, p)
        finally:
            db.Close()


if __name__ == "__main__":
    HOST, PORT = "", 8000

    if len(sys.argv) > 1:
        try:
            PORT = int(sys.argv[1])
        except ValueError:
            usage()

    server = socketserver.TCPServer((HOST, PORT), MetadataTCPHandler)

    # Activate the server; this runs until interrupted with Ctrl-C.
    server.serve_forever()