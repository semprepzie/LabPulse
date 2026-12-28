"""Local operator password reset. Stop the server first to revoke active sessions."""

import os
from getpass import getpass
from pathlib import Path

import bcrypt

home = Path(os.environ.get("LAB_HOME", ".runtime"))
home.mkdir(exist_ok=True, parents=True)
new = getpass("New faculty password (12–72 bytes): ")
if not 12 <= len(new.encode()) <= 72 or new != getpass("Repeat password: "):
    raise SystemExit("Invalid length or mismatch. Nothing changed.")
(home / "password.hash").write_bytes(bcrypt.hashpw(new.encode(), bcrypt.gensalt()))
print("Password changed. Restart the faculty server to revoke previous sessions.")
