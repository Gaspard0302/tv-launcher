"""Task-scoped native SDB transport for ARM macOS; no daemon or root toggle.

Implements only the CLI operations needed by the pinned access helper. Shell
execution, deduplication and authenticated root sessions remain in that helper.
"""
from __future__ import annotations

import base64
import ipaddress
import os
from pathlib import Path, PurePosixPath
import secrets
import socket
import struct
import subprocess
import sys
import time
import urllib.request
import json
import hashlib
import re
import shlex

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'vendor'))
from samsung_tv_root.sdb import SdbClient, SdbError, build_shell_injection

MAX_FILE = 32 * 1024 * 1024
STAGE = PurePosixPath('/home/owner/share/tmp/sdk_tools')


class Channel:
    def __init__(self, host, service=None, timeout=15):
        ipaddress.IPv4Address(host)
        self.buffer = bytearray()
        self.closed = False
        self.remote = 0
        # The TV can reset a fresh CNXN connection. It is
        # safe to reconnect only here: no service or command has been sent.
        for attempt in range(3):
            self.socket = socket.create_connection((host, 26101), timeout=timeout)
            self.socket.settimeout(timeout)
            try:
                self.send('CNXN', 0x01000000, 4096, b'host::\0')
                name, _, _, _ = self.receive()
                if name != 'CNXN':
                    raise SdbError('SDB handshake rejected')
                break
            except ConnectionResetError as error:
                self.socket.close()
                if attempt == 2:
                    raise SdbError('TV reset the SDB handshake before any command') from error
                time.sleep(.25 * (attempt + 1))
            except BaseException:
                self.socket.close()
                raise
        try:
            if service is not None:
                self.send('OPEN', 1, 0, service.encode() + b'\0')
                name, remote, local, payload = self.receive()
                if name != 'OKAY' or local != 1:
                    raise SdbError('SDB service rejected: '+service.split(':')[0])
                self.remote = remote
        except OSError as error:
            self.socket.close()
            raise SdbError('SDB service connection failed; command was not retried') from error
        except BaseException:
            self.socket.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.socket.close()

    def send(self, name, arg0, arg1, payload=b''):
        code = int.from_bytes(name.encode(), 'little')
        self.socket.sendall(struct.pack('<6I', code, arg0, arg1, len(payload),
            sum(payload) & 0xffffffff, code ^ 0xffffffff) + payload)

    def exact_socket(self, size):
        data = bytearray()
        while len(data) < size:
            chunk = self.socket.recv(size-len(data))
            if not chunk:
                raise SdbError('Unexpected SDB EOF')
            data.extend(chunk)
        return bytes(data)

    def receive(self):
        code, arg0, arg1, size, checksum, magic = struct.unpack('<6I', self.exact_socket(24))
        if magic != code ^ 0xffffffff or size > 1024 * 1024:
            raise SdbError('Invalid SDB packet header')
        data = self.exact_socket(size)
        if checksum != sum(data) & 0xffffffff:
            raise SdbError('SDB packet checksum mismatch')
        return code.to_bytes(4, 'little').decode('ascii'), arg0, arg1, data

    def pump(self):
        name, remote, local, payload = self.receive()
        if local != 1 or remote != self.remote:
            raise SdbError('SDB stream identifier mismatch')
        if name == 'WRTE':
            self.buffer.extend(payload)
            if len(self.buffer) > MAX_FILE + 65536:
                raise SdbError('SDB output limit exceeded')
            self.send('OKAY', 1, remote)
        elif name == 'CLSE':
            self.closed = True
            self.send('CLSE', 1, remote)
        elif name != 'OKAY':
            raise SdbError('Unexpected SDB stream packet')
        return name

    def write(self, data):
        for start in range(0, len(data), 4096):
            self.send('WRTE', 1, self.remote, data[start:start+4096])
            while self.pump() != 'OKAY':
                if self.closed:
                    raise SdbError('SDB stream closed during write')

    def read(self, size):
        while len(self.buffer) < size:
            if self.closed:
                raise SdbError('Truncated SDB sync response')
            self.pump()
        data = bytes(self.buffer[:size])
        del self.buffer[:size]
        return data

    def all(self):
        while not self.closed:
            self.pump()
        return bytes(self.buffer)


def push(host, source, destination, timeout=15):
    destination = PurePosixPath(destination)
    if not destination.is_absolute() or '..' in destination.parts or STAGE not in destination.parents:
        raise SdbError('Native upload is restricted to SDK staging')
    source = Path(source)
    if not source.is_file() or source.stat().st_size > MAX_FILE:
        raise SdbError('Invalid or oversized upload source')
    path = (str(destination)+',33188').encode()
    with Channel(host, 'sync:', timeout) as channel:
        channel.write(b'SEND'+struct.pack('<I', len(path))+path)
        with source.open('rb') as stream:
            while data := stream.read(32768):
                channel.write(b'DATA'+struct.pack('<I', len(data))+data)
        channel.write(b'DONE'+struct.pack('<I', int(time.time())))
        status, size = struct.unpack('<4sI', channel.read(8))
        if status != b'OKAY' or size:
            raise SdbError('SDK upload rejected')


def pull(host, source, destination, timeout=30):
    source = PurePosixPath(source)
    if not source.is_absolute() or '..' in source.parts:
        raise SdbError('Invalid pull path')
    destination = Path(destination).resolve()
    private = (ROOT / '.local').resolve()
    if private not in destination.parents:
        raise SdbError('Native download must stay in ignored .local/')
    path = str(source).encode()
    output = bytearray()
    with Channel(host, 'sync:', timeout) as channel:
        channel.write(b'RECV'+struct.pack('<I', len(path))+path)
        while True:
            status, size = struct.unpack('<4sI', channel.read(8))
            if status == b'DONE':
                break
            if status == b'FAIL' and size <= 4096:
                detail = channel.read(size).decode('utf-8', errors='replace')
                raise SdbError('SDK download rejected: '+detail)
            if status != b'DATA' or size > 65536 or len(output)+size > MAX_FILE:
                raise SdbError(f'Invalid, rejected or oversized SDK download: status={status!r}, size={size}')
            output.extend(channel.read(size))
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name+'.incoming-'+secrets.token_hex(4))
    try:
        with temporary.open('xb') as stream:
            os.chmod(temporary, 0o600)
            stream.write(output)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


class NativeClient(SdbClient):
    def __init__(self, host, timeout=15):
        super().__init__(Path(__file__), host, timeout=timeout)
        self.gates = []

    def pull(self, remote_path, local_path):
        # Retail SDB sync rejects pulls, including files it just accepted.
        # Use the documented SDK read/callback route with bounded chunks.
        source = PurePosixPath(remote_path)
        destination = Path(local_path).resolve()
        if not source.is_absolute() or '..' in source.parts or '\n' in str(source):
            raise SdbError('Invalid reference source path')
        if (ROOT / '.local').resolve() not in destination.parents:
            raise SdbError('Reference files must stay in ignored .local/')
        from samsung_tv_root.archive_root import _capture
        quoted = shlex.quote(str(source))
        metadata = _capture(self, 'stat -c%s '+quoted+';sha256sum '+quoted).splitlines()
        if len(metadata) != 2 or not metadata[0].isdigit():
            raise SdbError('Reference metadata could not be read')
        size = int(metadata[0]); digest = metadata[1].split()[0]
        if size > MAX_FILE or not re.fullmatch('[0-9a-f]{64}', digest):
            raise SdbError('Invalid reference size/digest')
        result = bytearray()
        for block in range((size + 131071) // 131072):
            encoded = _capture(self, f'dd if={quoted} bs=131072 skip={block} count=1 2>/dev/null | base64')
            result.extend(base64.b64decode(''.join(encoded.split()), validate=True))
            if len(result) > size:
                raise SdbError('Reference size changed during read')
        if len(result) != size or hashlib.sha256(result).hexdigest() != digest:
            raise SdbError('Reference transfer digest mismatch')
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name+'.incoming-'+secrets.token_hex(4))
        try:
            with temporary.open('xb') as stream:
                os.chmod(temporary,0o600); stream.write(result)
            os.replace(temporary,destination)
        finally:
            temporary.unlink(missing_ok=True)

    def inject(self, command, *, timeout=None):
        gate = secrets.token_hex(8)
        argument = '0 appinstall tpk '+build_shell_injection(command, gate)
        if len(argument.encode()) > 400:
            raise SdbError('SDK injection exceeds documented safe limit')
        self.gates.append(gate)
        return self.run(('-s', self.serial, 'shell', argument), check=False, timeout=timeout)

    def run(self, arguments, *, check, timeout=None):
        args = list(arguments)
        if args[:1] == ['-s']:
            if len(args) < 3 or args[1] != self.serial:
                raise SdbError('Explicit SDB target mismatch')
            args = args[2:]
        output = ''
        budget = timeout or self.timeout
        if args == ['devices']:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(f'http://{self.tv_host}:8001/api/v2/', timeout=budget) as response:
                device = json.load(response)['device']
            with Channel(self.tv_host, timeout=budget):
                pass
            model = device['modelName']
            if not isinstance(model, str) or not model.isalnum():
                raise SdbError('Invalid device model')
            output = f'List of devices attached\n{self.serial}\tdevice\t{model}\n'
        elif args[:1] == ['connect'] and args[1:] == [self.serial]:
            with Channel(self.tv_host, timeout=budget):
                pass
            output = 'connected\n'
        elif args[:1] == ['disconnect'] and args[1:] == [self.serial]:
            pass
        elif args[:1] == ['shell'] and len(args) == 2:
            # Retail SDK shell commands can close directly without OKAY.
            try:
                with Channel(self.tv_host, 'shell:'+args[1], budget) as channel:
                    output = channel.all().decode('utf-8', errors='replace')
            except SdbError as error:
                if str(error) != 'SDB service rejected: shell':
                    raise
        elif args[:1] == ['push'] and len(args) == 3:
            push(self.tv_host, args[1], args[2], budget)
        elif args[:1] == ['pull'] and len(args) == 3:
            pull(self.tv_host, args[1], args[2], budget)
        else:
            raise SdbError('Unsupported native transport operation')
        return subprocess.CompletedProcess(arguments, 0, output, '')

    def cleanup_gates(self):
        # All requests have finished, so removing their one-shot gates cannot
        # admit a duplicate execution. Cleanup itself is harmless if repeated.
        gates, self.gates = self.gates, []
        for start in range(0, len(gates), 4):
            command = 'rmdir '+' '.join('/tmp/s-'+g for g in gates[start:start+4])+' 2>/dev/null || true'
            script = base64.b64encode(command.encode()).decode()
            argument = '0 appinstall tpk new2.tpk`printf${IFS}%s${IFS}'+script+'|base64${IFS}-d|bash`.tpk'
            self.run(('-s', self.serial, 'shell', argument), check=True)
