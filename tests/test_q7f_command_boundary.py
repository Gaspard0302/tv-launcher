import subprocess
import sys
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from native_sdb import NativeClient

class Q7FCommandBoundaryTests(TestCase):
    def test_metadata_command_uses_staging_before_q7f_inline_limit(self):
        # Real Q7F3 failure: this callback wrapper is about 483 bytes, below
        # upstream's 510-byte gate but silently rejected by this TV.
        command = 'stat -c%s /usr/share/dotnet.tizen/framework/Tizen.NUI.dll;sha256sum /usr/share/dotnet.tizen/framework/Tizen.NUI.dll'
        client = NativeClient('127.0.0.1')
        client.inject = Mock(return_value=subprocess.CompletedProcess([],0,'',''))
        client._stage_script = Mock(return_value='. /task-staged-script')
        listener = MagicMock(); listener.__enter__.return_value = listener
        listener.getsockname.return_value = ('127.0.0.1', 12345)
        connection = MagicMock(); connection.__enter__.return_value = connection
        connection.recv.side_effect = [b'0'*32+b'\nfixture\n[exit:0]\n',b'']
        listener.accept.return_value = (connection,('127.0.0.1',1234))
        with patch('samsung_tv_root.sdb.socket.socket',return_value=listener), patch('samsung_tv_root.sdb.os.urandom',return_value=bytes(16)):
            client.capture(command,callback_host='127.0.0.1',bind_host='127.0.0.1')
        client._stage_script.assert_called_once()
        self.assertEqual(client.inject.call_args.args[0],'. /task-staged-script')

if __name__=='__main__': main()
