"""Block internet connections from this Python program while private text is processed.

It is a safety net against a library quietly downloading or uploading. It only covers
connections made through Python's socket module, not code inside native libraries.
"""
import socket
from contextlib import contextmanager


class NetworkBlocked(OSError):
    pass


@contextmanager
def no_network():
    lookup, connect, connect_ex = socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex

    def check(host):
        if host not in (None, "localhost", "127.0.0.1", "::1"):
            raise NetworkBlocked(f"Blocked an internet connection to {host}. This tool works offline.")

    def guarded_lookup(host, *args, **kwargs):
        check(host)
        return lookup(host, *args, **kwargs)

    def guarded(original):
        def method(sock, address):
            if isinstance(address, tuple):
                check(address[0])
            return original(sock, address)

        return method

    socket.getaddrinfo = guarded_lookup
    socket.socket.connect, socket.socket.connect_ex = guarded(connect), guarded(connect_ex)
    try:
        yield
    finally:
        socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex = lookup, connect, connect_ex
