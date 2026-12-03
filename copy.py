###############################################################################
#
# Filename: mds_db.py
# Author: Jose R. Ortiz and ... (hopefully some students contribution)
#
# Description:
#   Copy client for the DFS
#

import socket
import sys
import os.path

from Packet import *


def usage():
    print("Usage:\n")
    print(f"\tFrom DFS: python {sys.argv[0]} <server>:<port>:<dfs file path> <destination file>\n")
    print(f"\tTo   DFS: python {sys.argv[0]} <source file> <server>:<port>:<dfs file path>")
    sys.exit(0)


def copyToDFS(address, fname, path):
    """Contact the metadata server to ask to copy file fname,
    get a list of data nodes. Open the file in path to read,
    divide it into blocks, and send them to the data nodes.
    """

    # Create a connection to the data server
    sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
    sock.connect(address)
    # Fill code
    try:
        pk = Packet()
        pk.BuildPutPacket(fname, 20)
        sock.sendall(pk.getEncodedPacket())

        response = sock.recvfrom(1024)
        if response == b"NAK":
            print("Something went wrong")
            return
        
        pk.DecodePacket(response)

        uuid_list = []
        stripe_count = 1
        d_nodes = pk.getDataNodes()

        for node in d_nodes:
            stripe = path + ".p" + str(stripe_count)


    finally:
        sock.close()
    # Read file

    # Fill code

    # Create a Put packet with the fname and the length of the data,
    # and send it to the metadata server

    # Fill code

    # If no error or file exists:
    # Get the list of data nodes.
    # Divide the file into blocks.
    # Send the blocks to the data servers.

    # Fill code

    # Notify the metadata server where the blocks are saved.

    # Fill code


def copyFromDFS(address, fname, path):
    """Contact the metadata server to ask for the file blocks of
    file fname. Get the data blocks from the data nodes.
    Save the data in path.
    """

    # Contact the metadata server to ask for information about fname

    # Fill code

    # If there is no error response, retrieve the data blocks

    # Fill code

    # Save the file

    # Fill code


if __name__ == "__main__":
    # client("localhost", 8000)
    if len(sys.argv) < 3:
        usage()

    file_from = sys.argv[1].split(":")
    file_to = sys.argv[2].split(":")

    if len(file_from) > 1:
        ip = file_from[0]
        port = int(file_from[1])
        from_path = file_from[2]
        to_path = sys.argv[2]

        if os.path.isdir(to_path):
            print(f"Error: path {to_path} is a directory. Please name the file.")
            usage()

        copyFromDFS((ip, port), from_path, to_path)

    elif len(file_to) > 2:
        ip = file_to[0]
        port = int(file_to[1])
        to_path = file_to[2]
        from_path = sys.argv[1]

        if os.path.isdir(from_path):
            print(f"Error: path {from_path} is a directory. Please name the file.")
            usage()

        copyToDFS((ip, port), to_path, from_path)
