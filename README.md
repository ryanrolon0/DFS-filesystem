# Assigment 4: Distributed File System
Ryan Rolón Rosa \
CCOM4017-0U1

## How it works
This program represents a Distributed File System (DFS) where there is a server called the metadata server that has direct access to a database where a file's name, size and block's address are stored and it is in charge of managing every requests made by the clients or the data nodes and many servers called data nodes where they store parts of a file's content in an assigned directory. 

This program has a RAID 10 redundancy implemented where half of the data nodes registered are reserved so that if a maximum of half of the nodes goes offline, the blocks stored by each of them can still be accessed.

Alongside the servers that make up the DFS, there are two clients that are used to list out the contents of the file system and copy any file of the user's system from or to the DFS.

The following lies the description of each script that makes up the distributed file system.

### meta-data.py
This file acts as the metadata server and it is responsible for responding every request made by the data nodes and the clients.

The registration of the data nodes works by receiving the packet from `data-node.py` with the "reg" command that contains both IP and port of the data nodes and adds the addresses to the database with the `AddDataNode()` function and sends "ACK" to the data nodes if the insertion was successful. Otherwise, "NAK" is sent so that the data node stops its execution if something is wrong. However, the metadata server sends a "DUP" flag if the data node is already registered with the server buts allows the node to keep running.

For the list command made by `ls.py`, the files are retrieved from the database with the `GetFiles()` function and it is sent to the client for further processing. Returns "NAK" on an exception.

For the rest of the commands sent by `copy.py`, starting with "put" (the first part of the copy to DFS), the name of the file sent by the user and the size is received and it first checks if the amount of data nodes is even so that RAID 10 functionality be applied and `copy.py` can continue with its execution and if the file's name is present. If one of the if statements fails, the "NOP" flag is returned if the data node's count is odd or a "NAK" flag is the file's name is missing. After that, the file's name and size is inserted into the database with the `InsertFile()` function as if it were an inode and returns a list of the data nodes registered to `copy.py` for further processing. It also returns the "DUP" flag is the file to insert is already in the database.

The get command uses the `GetFileInode()` function to check if the file received from the packet is stored in the database and returns a list of the data node's address, port, UUID and file size so that `copy.py` can use it to receive the contents of the requested file. If the file requested is not found, the "NFOUND" flag is sent to terminate `copy.py` from further executing.

Finally, the "dblks" command (the final part of the copy to DFS) receives the list containing the data node's addresses and uuid and adds the information to the file's inode with the `AddBlockToInode()` function and sends "ACK" if successful or "NAK" if something went wrong.

### data-node.py
This file acts as one of the data node servers and serves to store blocks of a file from the and send blocks back to the client.

The program first starts by sending the metadata server its IP address and port to register and receives one of the flags from the server that dictates whether or not it was successful. If the flag is "ACK" or "DUP", have the server still running, else stop execution.

When the programs receives the "put" command from `copy.py`, the data node receives the file size and sends an "OK", message to signal `copy.py` to send one of the blocks (stripes) of the file. Before receiving, the data node generates a UUID code that is used to name the file where the block will be written and stored. Also, a special variable called slash is created that contains: "/", if the directory passed on as a CLI argument does not end with the slash. This is important because when the file to store the block is created e.g: directory + uuid, it will be directoryuuid instead of directory/uuid.
```
slash = '/' if DATA_PATH[-1] != '/' else ''
```
After that, the file block is created and the content is written and stored. It ends by sending the uuid to `copy.py`.

The last command "get" uses the uuid received from `copy.py` and the slash variable to read the contents of the file and send the content back to `copy.py`.

### ls.py
This is one of the two clients of DFS used to list all the files of the DFS to the user and the sizes of said files.

A packet is created and prepared with the `BuildListPacket()` function and it is sent to the metadata server to receives all the files and sizes. Once it receives the list, the list is iterated and the names and sizes of the files is printed to terminal.
```
> python3 ls.py localhost:8000
hola.txt 30 bytes
/Other_directory/hola.txt 50 bytes
```
It prints and error message if the "NAK" flag is received from the metadata server.

### copy.py
Last but not least is the copy client that allows the user to copy a file from its system to the DFS and back.

Beginning with copying to the DFS, the file to copy to the DFS is read, and both the file's name and size is sent to the metadata server to insert it to the database. It then receives either one of the flags that causes the client to stop executing or it receives the list of data nodes so that later on, the blocks (stripes) of the files can be sent to all of them. Afterwards, a list is initialized where the data node's addresses and UUID will be stored and the list of data node is received from the metadata server. Also, the size of the blocks (stripes) is stored in a variable where the size is determined by the size of the file divided by half of the amount of data node for RAID 10 implementation and two indexes are initialized that point to the beginning of the content and the end of the content's block determined by the block's size. Then comes the iteration of the data node list, where it starts by connecting to one of the data nodes and sends a packet containing the name and size of the file to create the communication between the `copy.py` client and `data-node.py`. Once it receives the "OK" signal, the content of the file divided into blocks is sent to the data node and it receives the UUID and it ends the iteration by appending the data node's address and UUID to the list. However, two important conditions are evaluated one of which checks if the iterator added by 2 is over the length of the data node list where it sends the block of the file from the beginning of the index to the end. This is because when the file is divided, sometimes the final block of the file is larger than the rest and sending the block from an index to another index can result in a few bytes omitted. Another check is to see if the iterator is odd so that both indexes to the contents of the file is updated by getting added the size of the stripe. This is because if the iterator is odd, then the block (stripe) was already sent to both a data node and it's redundant node. Once the loop ends, the file's name and list of data node and uuid is sent to the metadata server and prints a success message or an error message depending on the flag.

When it comes to copying from DFS, `copy.py` sends the file's name inside of the DFS to the metadata server and receives the list containing the data nodes addresses and the uuids or a "NFOUND" flag if the file is not found in the DFS. Afterwards, the list and size of the file is extracted from the Packet and the destination file is created and a loop is initialized looping the received list. The list essentially connects to the data node and sends the uuid to `data-node.py` and receives the block so that it is written to the destination file. However, if the data node that is trying to connect fails either because it is offline or other reasons, the exception is handled and the data node in the next position of the list is used to connect and get the block, therefore completing the RAID 10 implementation. Finally, once the loop ends, the destination file will have been filled with the blocks and `copy.py` ends its execution.

## How to use
To start DFS, the database must be initially created with `createdb.py`. Then by running `meta-data.py` and `data-node.py` by:
```
python meta-data.py <port, default=8000>
python data-node.py <server address> <port> <data path> <metadata port,default=8000>
```
where <port, default=8000> is used to specify what port will meta-data will run (port 8000 is none specified), <server address>, <port> is the address where the data node will run; <data path> is the directory where the blocks will live and the optional <metadata port,default=8000> is used to specify what port is meta-data using. Only then will DFS go online.

However, because DFS is implemented with RAID 10, the amount of data nodes registered must be an even value or else the copy client will not work.

With DFS online, `ls.py` client can be runned by the following command to list out the files stored inside DFS.
```
python ls.py <server>:<port, default=8000>
```
where <server> is the ip of the metadata server and the optional <port, default=8000> is to specify metadata's port.

To use `copy.py` client to copy a file to DFS is:
```
python copy.py <source file> <server>:<port>:<dfs file path>
```
where <source file> is the file to be copied to DFS and <server>:<port>:<dfs file path> is the address of the metadata server as well as the file path where the copied file will live.

And to copy a file from DFS to outside is:
```
python copy.py <server>:<port>:<dfs file path> <destination file>
```
where the order of the address and file path is inverted from the previous command.

## Colaboration
ChatGPT was used only to translate the skeleton provided from python 2 to python 3.

## References
- https://docs.python.org/3/library/socket.html
- https://www.geeksforgeeks.org/python/sockets-python/
- https://www.youtube.com/watch?v=bwTAVGg_kVs
- https://www.geeksforgeeks.org/python/file-mode-in-python/