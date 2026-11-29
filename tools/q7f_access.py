#!/usr/bin/env python3
"""Exact-model diagnostic access; never substitutes the U8000F profile."""
import argparse
import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import sys
import base64

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'vendor'))
from native_sdb import NativeClient
from samsung_tv_root.archive_root import _capture, probe

def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--command', default='id')
    parser.add_argument('--script', type=Path)
    parser.add_argument('--arg', action='append', default=[])
    args = parser.parse_args()
    profile = json.loads((ROOT / 'profiles/tq65q7f3auxxc-1300.9.json').read_text())
    client = NativeClient(args.host)
    try:
        client.require_device()
        devices = client.run(('devices',), check=True).stdout
        if not any(line.split() == [client.serial, 'device', profile['model']] for line in devices.splitlines()):
            raise ValueError('TV model does not match the Q7F3 profile')
        version = _capture(client, "sed -n 's/^Version=//p' /etc/prd_info.ini").strip().rstrip(';').strip()
        if version != profile['firmware']:
            raise ValueError('Device-reported firmware does not match the Q7F3 profile')
        command = args.command
        if args.script:
            script = args.script.resolve()
            if ROOT not in script.parents or script.stat().st_size > 45000:
                raise ValueError('Use a reviewed bounded script inside the working copy')
            encoded = base64.b64encode(script.read_bytes()).decode()
            command = "printf '%s' " + shlex.quote(encoded) + ' | base64 -d | /bin/sh -s -- ' + shlex.join(args.arg)
        result = asyncio.run(probe(args.host, model=profile['model'], client=client,
            payloads=ROOT / '.local/build/payloads', commands=(command,)))
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        directory = ROOT / '.local/sessions'
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        output = directory / (stamp+'.json')
        output.write_text(json.dumps(result, indent=2)+'\n')
        summary={key:result.get(key) for key in ['model','runtime','authenticated','uid','euid','system_files_unchanged','staging_cleaned']}
        summary['commands']=[{key:response[key] for key in ['exit_code','timed_out','stdout','stderr']} for response in result.get('commands',[])]
        print(json.dumps(summary,indent=2))
        if result.get('uid') != 0 or result.get('euid') != 0 or not result.get('staging_cleaned') or not result.get('system_files_unchanged'):
            raise RuntimeError('Root/session validation failed')
        for response in result.get('commands', []):
            if response['exit_code'] or response['timed_out']:
                raise RuntimeError('Reviewed command failed; inspect its private session result')
    finally:
        client.cleanup_gates()

if __name__ == '__main__': main()
