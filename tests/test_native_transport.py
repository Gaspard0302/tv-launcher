import struct
import sys
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from native_sdb import Channel, NativeClient, SdbError, push, pull


class FragmentedSocket:
    def __init__(self, data):
        self.data = data
    def recv(self, size):
        count = min(size, 3)
        result, self.data = self.data[:count], self.data[count:]
        return result


def message(name, arg0=0, arg1=0):
    code=int.from_bytes(name.encode(),'little')
    return struct.pack('<6I',code,arg0,arg1,0,0,code^0xffffffff)


class HandshakeSocket(FragmentedSocket):
    def __init__(self, data):
        super().__init__(data)
        self.sent=[]
        self.closed=False
    def settimeout(self, value): pass
    def sendall(self, data): self.sent.append(data[:4])
    def close(self): self.closed=True
    def recv(self, size):
        if not self.data: raise ConnectionResetError(54,'fixture peer reset')
        return super().recv(size)


class NativeTransportTests(TestCase):
    def packet(self, data=b'fixture', magic=None, checksum=None, size=None):
        code = int.from_bytes(b'WRTE', 'little')
        return struct.pack('<6I', code, 1, 1, len(data) if size is None else size,
            sum(data) if checksum is None else checksum,
            code ^ 0xffffffff if magic is None else magic) + data
    def channel(self, packet):
        channel = Channel.__new__(Channel)
        channel.socket = FragmentedSocket(packet)
        return channel
    def test_fragmented_receive(self):
        self.assertEqual(self.channel(self.packet()).receive(), ('WRTE', 1, 1, b'fixture'))
    def test_invalid_checksum(self):
        with self.assertRaises(SdbError): self.channel(self.packet(checksum=0)).receive()
    def test_invalid_magic(self):
        with self.assertRaises(SdbError): self.channel(self.packet(magic=0)).receive()
    def test_oversized_packet_is_rejected_before_body(self):
        with self.assertRaises(SdbError): self.channel(self.packet(size=2**30)).receive()
    def test_truncated_packet(self):
        with self.assertRaises(SdbError): self.channel(self.packet()[:-2]).receive()
    def test_upload_cannot_target_system(self):
        with self.assertRaises(SdbError): push('127.0.0.1', __file__, '/etc/passwd')
    def test_upload_cannot_escape_staging(self):
        with self.assertRaises(SdbError): push('127.0.0.1', __file__, '/home/owner/share/tmp/sdk_tools/../wrong')
    def test_download_cannot_leave_private_directory(self):
        with self.assertRaises(SdbError): pull('127.0.0.1', '/public-reference', '/private/tmp/unwanted-reference.dll')
    def test_device_selection_cannot_change_target(self):
        client = NativeClient('127.0.0.1')
        with self.assertRaises(SdbError): client.run(('-s','127.0.0.2:26101','shell','id'),check=True)
    def test_reset_during_handshake_reconnects_before_open(self):
        reset=HandshakeSocket(b'')
        good=HandshakeSocket(message('CNXN')+message('OKAY',7,1))
        with patch('native_sdb.socket.create_connection',side_effect=[reset,good]) as connect, patch('native_sdb.time.sleep'):
            with Channel('127.0.0.1','shell:fixture-command'): pass
        self.assertEqual(2,connect.call_count)
        self.assertTrue(reset.closed)
        self.assertNotIn(b'OPEN',reset.sent)
        self.assertEqual(1,good.sent.count(b'OPEN'))
    def test_reset_after_open_never_repeats_a_command(self):
        reset=HandshakeSocket(message('CNXN'))
        with patch('native_sdb.socket.create_connection',return_value=reset) as connect:
            with self.assertRaises((SdbError,ConnectionResetError)):
                Channel('127.0.0.1','shell:fixture-command')
        self.assertEqual(1,connect.call_count)
        self.assertEqual(1,reset.sent.count(b'OPEN'))

if __name__ == '__main__': main()
