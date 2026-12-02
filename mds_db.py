###############################################################################
#
# Filename: mds_db.py
# Description: SQLite support library for the DFS metadata server.
#

import sqlite3


class mds_db:

    def __init__(self, db_name):
        self.c = None
        self.db_name = db_name
        self.conn = None

    def Connect(self):
        """Connect to the database file."""
        try:
            self.conn = sqlite3.connect(self.db_name)
            self.c = self.conn.cursor()
            self.conn.isolation_level = None
            return 1
        except sqlite3.Error:
            return 0

    def Close(self):
        """Close the cursor and connection."""
        try:
            if self.c is not None:
                self.c.close()
            if self.conn is not None:
                self.conn.close()
            return 1
        except sqlite3.Error:
            return 0

    def AddDataNode(self, address, port):
        """Add a data node and return its row ID, or 0 if duplicate."""
        try:
            self.c.execute(
                "INSERT INTO dnode (address, port) VALUES (?, ?)",
                (address, port),
            )
            return self.c.lastrowid
        except sqlite3.IntegrityError as e:
            # Preserve the original behavior for uniqueness violations.
            if "unique" in str(e).lower():
                return 0
            raise

    def CheckNode(self, address, port):
        """Return the node ID, or None if the query fails/no node exists."""
        try:
            self.c.execute(
                "SELECT nid FROM dnode WHERE address = ? AND port = ?",
                (address, port),
            )
            result = self.c.fetchone()
            return result[0] if result else None
        except sqlite3.Error:
            return None

    def GetDataNodes(self):
        """Return data node (address, port) tuples."""
        self.c.execute("SELECT address, port FROM dnode")
        return self.c.fetchall()

    def InsertFile(self, fname, fsize):
        """Insert file attributes; return 1 on success, otherwise 0."""
        try:
            self.c.execute(
                "INSERT INTO inode (fname, fsize) VALUES (?, ?)",
                (fname, fsize),
            )
            return 1
        except sqlite3.Error:
            return 0

    def GetFileInfo(self, fname):
        """Return (file ID, size), or (None, None) if not found."""
        try:
            self.c.execute(
                "SELECT fid, fsize FROM inode WHERE fname = ?",
                (fname,),
            )
            result = self.c.fetchone()
            return (result[0], result[1]) if result else (None, None)
        except sqlite3.Error:
            return None, None

    def GetFiles(self):
        """Return (filename, size) tuples for files in the DFS."""
        self.c.execute("SELECT fname, fsize FROM inode")
        return self.c.fetchall()

    def AddBlockToInode(self, fname, blocks):
        """Associate blocks (address, port, chunk ID) with a file inode."""
        fid, _ = self.GetFileInfo(fname)
        if not fid:
            return None

        for address, port, chunkid in blocks:
            nid = self.CheckNode(address, port)
            if not nid:
                return 0
            self.c.execute(
                "INSERT INTO block (nid, fid, cid) VALUES (?, ?, ?)",
                (nid, fid, chunkid),
            )
        return 1

    def GetFileInode(self, fname):
        """Return (file size, block connection tuples), or (None, None)."""
        fid, fsize = self.GetFileInfo(fname)
        if not fid:
            return None, None

        self.c.execute(
            "SELECT dnode.address, dnode.port, block.cid "
            "FROM dnode, block "
            "WHERE dnode.nid = block.nid AND block.fid = ?",
            (fid,),
        )
        return fsize, self.c.fetchall()
