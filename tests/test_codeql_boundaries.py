"""Regression checks for credential output, download headers and broker permissions."""

import contextlib
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import admin
import status

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("configure", root / "scripts/configure.py")
configure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(configure)

output = io.StringIO()
with contextlib.redirect_stdout(output):
    configure.print_review(
        {
            "PI_HOSTNAME": "station",
            "AP_PASSWORD": "private-one",
            "BRIDGE_PASSWORD": "private-two",
            "FUTURE_SECRET": "private-three",
        }
    )
assert "station" in output.getvalue()
assert "private-" not in output.getvalue()

for name in ("qFT8-Pi-Bridge-manual.pdf", "qFT8-Pi-Bridge-manual.epub"):
    assert status.attachment_header(name) == f'attachment; filename="{name}"'
for invalid in ("bad\r\nHeader: x", "../manual.pdf", 'bad".pdf', "", "other.pdf"):
    try:
        status.attachment_header(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected download name accepted")

for mode in (0o750, 0o660):
    path = Mock()
    path.stat.return_value = SimpleNamespace(st_uid=0, st_gid=123, st_mode=mode)
    with patch.object(admin.os, "chown") as owner, patch.object(admin.os, "chmod") as chmod:
        admin.restrict_broker_path(path, 123, mode)
        owner.assert_called_once_with(path, 0, 123)
        chmod.assert_called_once_with(path, mode)
        path.stat.return_value.st_mode = 0o777
        try:
            admin.restrict_broker_path(path, 123, mode)
        except PermissionError:
            pass
        else:
            raise AssertionError("Unrestricted broker permissions accepted")
