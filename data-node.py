###############################################################################
#
# Filename: data-node.py
# Author: Jose R. Ortiz and ... (hopefully some students contribution)
#
# Description:
# 	data node server for the DFS
#

from Packet import *

import sys
import socket
import socketserver
import uuid
import os.path

DEBUG = 0

# Predefined function
def usage():
	print(f"Usage: python {sys.argv[0]} <server> <port> <data path> <metadata port,default=8000>") 
	sys.exit(0)

# Register the data node to the metadata server
def register(meta_ip, meta_port, data_ip, data_port):
    sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM);
    sock.connect((meta_ip, meta_port))

    try:
        response = "NAK"
        sp = Packet()
        while response == "NAK":
            # Sends the IP and port to the metadata server
            sp.BuildRegPacket(data_ip, data_port)
            sock.sendall(sp.getEncodedPacket())
            response = sock.recv(1024)

            # Accept the connection even if the data node is already registered
            if response == b"ACK":
                print("Accepted")

            if response == b"DUP":
                print("Duplicate Registration")

            # Reject the connection on an error
            if response == b"NAK":
                print("Registratation ERROR")
                return

    finally:
        sock.close()
	

class DataNodeTCPHandler(socketserver.BaseRequestHandler):

    def handle_put(self, p):
        """Receives a block of data from a copy client, and 
            saves it with an unique ID.  The ID is sent back to the
            copy client.
        """
        # Gets the file size and sends a message to send the file stripe content
        fname, fsize = p.getFileInfo()
        self.request.send("OK".encode())

        # Generates an unique block id.
        blockid = str(uuid.uuid1())

        # Receive the file stripe content
        stripe = self.request.recvfrom(fsize)

        # Add a slash if the path to the node's directory does not include one
        # so that the node's path + slash + uuid create a valid file name
        slash = '/' if DATA_PATH[-1] != '/' else ''

        # Writes the stripe content to a new file
        with open(DATA_PATH + slash + blockid, "wb") as block:
            block.write(stripe[0])

        # Return the uuid
        self.request.sendall(blockid.encode())

    def handle_get(self, p):

        # Get the block id from the packet
        blockid = p.getBlockID()

        slash = '/' if DATA_PATH[-1] != '/' else ''

        # Read the content of the stripe and send to copy
        with open(DATA_PATH + slash + blockid, "rb") as block:
            self.request.sendall(block.read())

    # Predefined skeleton
    def handle(self):
        msg = self.request.recv(1024)
        if DEBUG:
            print(msg, type(msg))

        p = Packet()
        p.DecodePacket(msg)

        cmd = p.getCommand()
        if cmd == "put":
            self.handle_put(p)

        elif cmd == "get":
            self.handle_get(p)
		

if __name__ == "__main__":
    META_PORT = 8000
    if len(sys.argv) < 4:
        usage()

    try:
        HOST = sys.argv[1]
        PORT = int(sys.argv[2])
        DATA_PATH = sys.argv[3]

        if len(sys.argv) > 4:
            META_PORT = int(sys.argv[4])

        if not os.path.isdir(DATA_PATH):
            print(f"Error: Data path {DATA_PATH} is not a directory.")
            usage()
    except:
        usage()


    register("localhost", META_PORT, HOST, PORT)
    server = socketserver.TCPServer((HOST, PORT), DataNodeTCPHandler)

    # Activate the server; this will keep running until you
    # interrupt the program with Ctrl-C
    server.serve_forever()