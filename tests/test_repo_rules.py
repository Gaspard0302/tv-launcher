"""Safety and privacy rules that used to be prose in AGENTS.md. Offline; never contacts a TV."""
import ipaddress
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NEVER_DISABLE = {"com.samsung.tv.bixby-promotion", "org.tizen.menu", "com.samsung.tv.quicklaunch"}
LOCAL_ONLY = re.compile(r"^(\.local/|launcher/assets/(app-icons|wallpapers|logos)/|launcher/assets/(apps|home)\.local\.json$)")
PRIVATE_SUFFIX = {".dll", ".pdb", ".tpk", ".wgt", ".db", ".sqlite", ".pem", ".key", ".token", ".log"}


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode()
    return [name for name in out.split("\0") if name]


class RepoRules(unittest.TestCase):
    def test_no_profile_disables_the_launcher_host_or_native_settings(self):
        profiles = sorted((ROOT / "profiles").glob("*.json"))
        self.assertTrue(profiles)
        for path in profiles:
            groups = json.loads(path.read_text()).get("groups", {})
            listed = {app for group in groups.values() for app in group.get("app_ids", [])}
            self.assertEqual(listed & NEVER_DISABLE, set(), f"{path.name}: disabling these removes Home or Settings from the TV")

    def test_recipes_stay_inside_the_hard_limits(self):
        banned = {
            r"/etc/passwd": "never modify accounts",
            r"\bkillall\b|\bpkill\b[^\n]*\s\.\*|\bkill\s+-9\s+-1\b": "never kill all processes",
            r"\bdd\b[^\n]*of=/dev/|/dev/block|\bmkfs|\bfota\b": "never touch firmware, the bootloader or partitions",
            r"\bpkgcmd\s+-c\b|\bpm\s+clear\b": "never clear app data: it logs the owner out",
        }
        for path in sorted((ROOT / "recipes").glob("*.sh")):
            code = re.sub(r"(?m)^\s*#.*$", "", path.read_text())
            for pattern, why in banned.items():
                self.assertIsNone(re.search(pattern, code), f"{path.name}: {why}")

    def test_private_files_are_not_tracked(self):
        for name in tracked():
            self.assertIsNone(LOCAL_ONLY.match(name), f"{name} is device-specific and must stay local")
            self.assertNotIn(Path(name).suffix.lower(), PRIVATE_SUFFIX, f"{name}: proprietary or private file type")

    def test_no_private_addresses_or_home_paths(self):
        for name in tracked():
            if name.startswith("vendor/"):
                continue
            try:
                text = (ROOT / name).read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for token in re.findall(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w.])", text):
                try:
                    address = ipaddress.ip_address(token)
                except ValueError:
                    continue
                documented = any(address in ipaddress.ip_network(net) for net in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24"))
                if address.is_private and not (address.is_loopback or address.is_unspecified or documented):
                    self.fail(f"{name}: {token} looks like a real LAN address; use 192.0.2.x in examples")
            self.assertIsNone(re.search(r"(?<!\w)(?:/Users/\w+/|/home/(?!owner\b)\w+/)", text), f"{name}: personal path")

    def test_notices_are_kept(self):
        for name in ("LICENSE", "NOTICE.md", "docs/provenance.md"):
            self.assertTrue((ROOT / name).is_file(), name)
        self.assertTrue(any((ROOT / "licenses").iterdir()))


if __name__ == "__main__":
    unittest.main()
