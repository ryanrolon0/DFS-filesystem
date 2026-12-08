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

# Predefined
def usage():
    print("Usage:\n")
    print(f"\tFrom DFS: python {sys.argv[0]} <server>:<port>:<dfs file path> <destination file>\n")
    print(f"\tTo   DFS: python {sys.argv[0]} <source file> <server>:<port>:<dfs file path>")
    sys.exit(0)


def copyToDFS(address, fname, path):
    """
    Contact the metadata server to ask to copy file fname,
    get a list of data nodes. Open the file in path to read,
    divide it into blocks, and send them to the data nodes.
    """
    
    try:
        sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        sock.connect(address)

        # Reads the file passed
        file = open(path, "rb")
        contents = file.read()

        # Sends to the metadata server the file's name and size
        pk = Packet()
        pk.BuildPutPacket(fname, len(contents))
        sock.sendall(pk.getEncodedPacket())
        response = sock.recvfrom(1024)

        # Reject copy if the amount of data node is odd for RAID 10
        if response[0] == b"NOP":
            print("Data nodes must be even for RAID 10 functionality")
            return

        # Reject copy in the presence of error or the file is already copied
        # to the DFS
        elif response[0] == b"NAK":
            print("Something went wrong")
            return
        elif response[0] == b"DUP":
            print("Duplicate file")
            return
        
        pk.DecodePacket(response[0])
        sock.close()

        # List to keep the address of data nodes and uuids
        d_block = []
        # Available data nodes
        d_nodes = pk.getDataNodes()
        # Size of the file's stripes from the file's size divided by half of the nodes
        stripe_size = len(contents) // (len(d_nodes) // 2)
        # Indexes to divide the file for each nodes
        index_first = 0
        index_last = stripe_size

        for i in range(len(d_nodes)):
            # Connect to a data node
            d_sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
            d_sock.connect((d_nodes[i][0], d_nodes[i][1]))

            # Send the file size to the data node for correct data handling
            pk.BuildPutPacket(fname, len(contents))
            d_sock.sendall(pk.getEncodedPacket())
            response = d_sock.recvfrom(1024)

            # Return an error if the OK signal of data node is wrong
            if response[0] != b"OK":
                print("Error to data node")
                return

            # If the last stripe is left to send, send all the content from the first index
            if i + 2 >= len(d_nodes):
                d_sock.sendall(contents[index_first:])
            # Send the stripe from the first index to the last index 
            else:
                d_sock.sendall(contents[index_first:index_last])

            # Receive the uuid and append the address and uuid to the list
            response = d_sock.recvfrom(1024)
            uuid = response[0].decode()
            d_block.append((d_nodes[i][0], d_nodes[i][1], uuid))

            # If the data node index is odd (original node and RAID node already handled), 
            # update the indexes of the file
            if i % 2 == 1:
                index_first += stripe_size
                index_last += stripe_size

            d_sock.close()

        file.close()

        # Connect to the metadata server again
        sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        sock.connect(address)

        # Send the file name with the data node's addresses and uuid
        pk.BuildDataBlockPacket(fname, d_block)
        sock.sendall(pk.getEncodedPacket())
        response = sock.recvfrom(1024)

        # Print success to user
        if response[0] == b"ACK":
            print("Success")
        # Print error to user
        elif response[0] == b"NAK":
            print("Error: insertion of data blocks to metadata went wrong")

    finally:
        sock.close()

def copyFromDFS(address, fname, path):
    """Contact the metadata server to ask for the file blocks of
    file fname. Get the data blocks from the data nodes.
    Save the data in path.
    """
    try:
        # Connects to the metadata server
        sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        sock.connect(address)

        # Gets the addresses of the data nodes and the uuids
        pk = Packet()
        pk.BuildGetPacket(fname)
        sock.sendall(pk.getEncodedPacket())
        response = sock.recvfrom(1024)

        # Exits if the file is not found
        if response[0] == b"NFOUND":
            print("File not found")
            return

        pk.DecodePacket(response[0])

        # Extracts the data nodes and the file size
        file_part = pk.getDataNodes()
        # getFileSize() is not defined by the skeleton
        file_size = pk.getFileSize()

        with open(path, "wb") as file:
            # Loops on the data nodes list
            for i in range(0, len(file_part), 2):
                # Connects to one of the data nodes that contains the same stripe
                # If the first data node fails to connect (probably due to being offline)
                # connect to the second node as part of the RAID 10 protocol
                try:
                    except_flag = 0
                    d_sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
                    d_sock.connect((file_part[i][0], file_part[i][1]))

                except ConnectionRefusedError:
                    except_flag = 1
                    d_sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
                    d_sock.connect((file_part[i + except_flag][0], file_part[i + except_flag][1]))

                # Sends a request to the data node depending on whether the first or second data node is
                # connected depending on the except_flag and writes the stripe to the destination file
                finally:
                    pk.BuildGetDataBlockPacket(file_part[i + except_flag][2])
                    d_sock.sendall(pk.getEncodedPacket())
    
                    response = d_sock.recvfrom(file_size)
                    file.write(response[0])

                    d_sock.close()

    finally:
        sock.close()

# Predefined skeleton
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
