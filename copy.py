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

FILE_BUFFER = 4096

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
    # Fill code
    try:
        sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        sock.connect(address)

        file = open(path, "rb")
        contents = file.read()

        pk = Packet()
        pk.BuildPutPacket(fname, len(contents))
        sock.sendall(pk.getEncodedPacket())
        response = sock.recvfrom(1024)

        if response[0] == b"NOP":
            print("Data nodes must be even for RAID functionality")
            return
        
        elif response[0] == b"NAK":
            print("Something went wrong")
            return
        elif response[0] == b"DUP":
            print("Duplicate file")
            return
        
        pk.DecodePacket(response[0])
        sock.close()

        d_block = []
        d_nodes = pk.getDataNodes()
        stripe_size = len(contents) // (len(d_nodes) // 2)
        index_first = 0
        index_last = stripe_size

        for i in range(len(d_nodes)):
            d_sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
            d_sock.connect((d_nodes[i][0], d_nodes[i][1]))

            pk.BuildPutPacket(fname, len(contents))
            d_sock.sendall(pk.getEncodedPacket())
            response = d_sock.recvfrom(1024)

            if response[0] != b"OK":
                print("Error")
                return

            if i + 2 >= len(d_nodes):
                d_sock.sendall(contents[index_first:])
            else:
                d_sock.sendall(contents[index_first:index_last])

            response = d_sock.recvfrom(1024)
            uuid = response[0].decode()
            d_block.append((d_nodes[i][0], d_nodes[i][1], uuid))

            if i % 2 == 1:
                index_first += stripe_size
                index_last += stripe_size

            d_sock.close()

        file.close()

        sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        sock.connect(address)
        
        pk.BuildDataBlockPacket(fname, d_block)
        sock.sendall(pk.getEncodedPacket())
        response = sock.recvfrom(1024)

        if response[0] == b"ACK":
            print("Success")
        elif response[0] == b"NAK":
            print("Error")

    finally:
        sock.close()

def copyFromDFS(address, fname, path):
    """Contact the metadata server to ask for the file blocks of
    file fname. Get the data blocks from the data nodes.
    Save the data in path.
    """
    try:
        sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
        sock.connect(address)

        pk = Packet()
        pk.BuildGetPacket(fname)
        sock.sendall(pk.getEncodedPacket())
        response = sock.recvfrom(1024)

        if response[0] == b"NFOUND":
            print("File not found")
            return

        pk.DecodePacket(response[0])

        file_part = pk.getDataNodes()
        file_size = pk.getFileSize()

        with open(path, "wb") as file:
            """
            for part in file_part:
                d_sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
                d_sock.connect((part[0], part[1]))

                pk.BuildGetDataBlockPacket(part[2])
                d_sock.sendall(pk.getEncodedPacket())

                response = d_sock.recvfrom(file_size)
                file.write(response[0])

                d_sock.close()
            """
            for i in range(0, len(file_part), 2):
                except_flag = 0
                d_sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_STREAM)
                try:
                    d_sock.connect((file_part[i][0], file_part[i][1]))

                except ConnectionRefusedError:
                    except_flag = 1
                    d_sock.connect((file_part[i + except_flag][0], file_part[i + except_flag][1]))

                finally:
                    pk.BuildGetDataBlockPacket(file_part[i + except_flag][2])
                    d_sock.sendall(pk.getEncodedPacket())
    
                    response = d_sock.recvfrom(file_size)
                    file.write(response[0])

                    d_sock.close()

    finally:
        sock.close()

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
