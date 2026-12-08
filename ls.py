###############################################################################
#
# Filename: ls.py
# Description: List client for the DFS
#

import sys
import socket

from Packet import *

# Predefined
def usage():
    print("Usage: python {} <server>:<port, default=8000>".format(sys.argv[0]))
    sys.exit(0)


def client(ip, port):
    sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
    sock.connect((ip, port))

    try:
        # Send message to metadata server to fetch the list of files
        pk = Packet()
        pk.BuildListPacket()
        sock.sendall(pk.getEncodedPacket())
        response = sock.recv(1024)

        # Exit if something is wrong
        if response == b"NAK":
            print("Something went wrong")
            return

        # Extract the list of files and print the names and file size
        pk.DecodePacket(response)
        filesArr = pk.getFileArray()
        for files in filesArr:
            print(f"{files[0]} {files[1]} bytes")

    finally:
        sock.close()

# Predefined skeleton
if __name__ == "__main__":
    if len(sys.argv) < 2:
        usage()

    ip = None
    port = None
    server = sys.argv[1].split(":")

    if len(server) == 1:
        ip = server[0]
        port = 8000
    elif len(server) == 2:
        ip = server[0]
        port = int(server[1])

    if not ip:
        usage()

    client(ip, port)
