"""Offline fault injection for explicit audio recovery; no radio or OS actions."""

import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import admin


def endpoint(card=None, name="physical", **props):
    if card is not None:
        props["alsa.card"] = str(card)
    return {"name": name, "properties": props}


def card(capture=True, playback=True):
    return {"capture": capture, "playback": playback}


class AudioSnapshotTests(unittest.TestCase):
    def snapshot(self, usb=1, cards=None, sources=None, sinks=None, error=None):
        if cards is None:
            cards = {2: card()}
        if sources is None:
            sources = [endpoint(2)]
        if sinks is None:
            sinks = [endpoint(2)]
        responses = error or ["server", json.dumps(sources), json.dumps(sinks)]
        with (
            patch.object(admin, "usb_audio_interfaces", return_value=usb),
            patch.object(admin, "usb_alsa_cards", return_value=cards),
            patch.object(admin, "short", side_effect=responses),
        ):
            return admin.audio_snapshot(["bridge-user"])

    def test_usb_absent_and_unknown(self):
        self.assertEqual(self.snapshot(usb=0, cards={})["code"], "usb_audio_missing")
        self.assertEqual(self.snapshot(usb=None)["code"], "usb_probe_unavailable")

    def test_alsa_directions_must_share_card(self):
        for cards in (
            {},
            {2: card(playback=False)},
            {2: card(capture=False)},
            {2: card(capture=False), 3: card(playback=False)},
        ):
            with self.subTest(cards=cards):
                self.assertEqual(self.snapshot(cards=cards)["code"], "alsa_duplex_missing")
        with (
            patch.object(admin, "usb_audio_interfaces", return_value=1),
            patch.object(admin, "usb_alsa_cards", return_value=None),
        ):
            self.assertEqual(admin.audio_snapshot([])["code"], "alsa_probe_unavailable")

    def test_dummy_and_monitor_only(self):
        result = self.snapshot(
            sources=[
                endpoint(name="auto_null.monitor"),
                endpoint(2, name="alsa_output.usb-radio.monitor"),
            ],
            sinks=[endpoint(name="auto_null")],
        )
        self.assertEqual(result["code"], "pipewire_duplex_missing")
        self.assertEqual(result["pulse_capture_cards"], 0)
        self.assertEqual(result["pulse_playback_cards"], 0)

    def test_monitor_property_and_unrelated_hdmi(self):
        for source in (
            endpoint(2, **{"device.class": "monitor"}),
            dict(endpoint(2), monitor_of_sink=3),
            endpoint(0),
        ):
            self.assertEqual(self.snapshot(sources=[source])["code"], "pipewire_duplex_missing")

    def test_split_endpoints_and_ambiguous_devices(self):
        cards = {2: card(), 3: card()}
        self.assertEqual(
            self.snapshot(cards=cards, sinks=[endpoint(3)])["code"], "pipewire_duplex_missing"
        )
        self.assertEqual(self.snapshot(cards=cards)["code"], "audio_candidates_ambiguous")
        self.assertEqual(
            self.snapshot(sources=[endpoint(name="alsa_input.usb-radio")])["code"],
            "pipewire_mapping_unknown",
        )

    def test_server_errors_and_bad_json_are_not_empty_inventory(self):
        for error in (
            FileNotFoundError(),
            subprocess.TimeoutExpired("pactl", 3),
            subprocess.CalledProcessError(1, "pactl"),
        ):
            self.assertEqual(self.snapshot(error=error)["code"], "pipewire_unavailable")
        with (
            patch.object(admin, "usb_audio_interfaces", return_value=1),
            patch.object(admin, "usb_alsa_cards", return_value={2: card()}),
            patch.object(admin, "short", side_effect=["server", "not json"]),
        ):
            self.assertEqual(admin.audio_snapshot([])["code"], "pipewire_unavailable")

    def test_physical_pair_is_not_upstream_verification(self):
        result = self.snapshot(sources=[dict(endpoint(2), monitor_of_sink="n/a")])
        self.assertEqual(result["code"], "os_audio_visible")
        self.assertEqual(result["pulse_duplex_cards"], 1)
        self.assertNotIn("name", json.dumps(result))

    def test_usb_and_alsa_sysfs_fixtures(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            usb = root / "usb"
            usb.mkdir()
            hub = usb / "1-0:1.0"
            hub.mkdir()
            (hub / "bInterfaceClass").write_text("09")
            self.assertEqual(admin.usb_audio_interfaces(usb), 0)
            radio = usb / "1-2"
            radio.mkdir()
            (radio / "idVendor").touch()
            (radio / "idProduct").touch()
            interface = radio / "1-2:1.0"
            interface.mkdir()
            (interface / "bInterfaceClass").write_text("01")
            (usb / "1-2:1.0").symlink_to(interface, target_is_directory=True)
            self.assertEqual(admin.usb_audio_interfaces(usb), 1)
            sound = root / "sound"
            sound.mkdir()
            radio_card = interface / "sound" / "card7"
            radio_card.mkdir(parents=True)
            (sound / "card7").symlink_to(radio_card, target_is_directory=True)
            (sound / "card0").mkdir()  # HDMI, not USB.
            dev = root / "snd"
            dev.mkdir()
            (dev / "pcmC7D0c").touch()
            (dev / "pcmC7D0p").touch()
            self.assertEqual(admin.usb_alsa_cards(sound, dev), {7: card()})
            (dev / "pcmC7D0p").unlink()
            self.assertEqual(admin.usb_alsa_cards(sound, dev), {7: card(playback=False)})
            (hub / "bInterfaceClass").unlink()
            self.assertIsNone(admin.usb_audio_interfaces(usb))


class RecoveryTests(unittest.TestCase):
    def run_recovery(
        self,
        codes,
        expected,
        connected=False,
        session_error=False,
        stop_error=False,
        restart_error=False,
        start_error=False,
        active=True,
        uid=1000,
        reconnect=False,
    ):
        commands = []
        publications = []
        session_checks = 0

        def command(*args, **kwargs):
            nonlocal session_checks
            commands.append(args)
            if args[0] == "ss":
                session_checks += 1
                if session_error:
                    raise subprocess.TimeoutExpired("ss", 5)
                return "connected" if connected or (reconnect and session_checks == 2) else ""
            if args[:2] == ("systemctl", "show"):
                return "bridge-user"
            if (
                stop_error
                and args[:2] == ("systemctl", "stop")
                or start_error
                and args[:2] == ("systemctl", "start")
                or restart_error
                and "restart" in args
            ):
                raise subprocess.CalledProcessError(1, args[0])
            return ""

        with (
            patch("pwd.getpwnam", return_value=SimpleNamespace(pw_uid=uid)),
            patch.object(admin, "short", side_effect=command),
            patch.object(admin, "active", return_value=active),
            patch.object(admin, "audio_snapshot", side_effect=[{"code": c} for c in codes]),
            patch.object(admin, "publish", side_effect=lambda **kw: publications.append(kw)),
            patch.object(admin.time, "sleep"),
        ):
            if expected == "os_audio_visible":
                admin.recover_audio()
            else:
                with self.assertRaises(RuntimeError):
                    admin.recover_audio()
        record = publications[-1]["audio_recovery"]
        self.assertEqual(record["code"], expected)
        return commands, record

    def test_lower_layer_failures_do_not_interrupt_bridge(self):
        for code in (
            "usb_audio_missing",
            "usb_probe_unavailable",
            "alsa_duplex_missing",
            "alsa_probe_unavailable",
        ):
            commands, _ = self.run_recovery([code], code)
            self.assertFalse(any("stop" in c or "restart" in c for c in commands))

    def test_connected_unknown_root_and_reconnect_refused(self):
        for kwargs, code in (
            ({"connected": True}, "clients_connected"),
            ({"session_error": True}, "session_check_failed"),
            ({"uid": 0}, "bridge_identity_failed"),
            ({"reconnect": True}, "clients_connected"),
        ):
            commands, _ = self.run_recovery(["os_audio_visible"], code, **kwargs)
            self.assertFalse(any("stop" in c or "restart" in c for c in commands))

    def test_stop_failure_does_not_restart_audio(self):
        commands, _ = self.run_recovery(["os_audio_visible"], "bridge_stop_failed", stop_error=True)
        self.assertFalse(any("restart" in c or "start" in c for c in commands))

    def test_recovery_rechecks_and_restores_bridge(self):
        codes = ["pipewire_duplex_missing", "pipewire_unavailable", "os_audio_visible"]
        commands, record = self.run_recovery(codes, "os_audio_visible")
        self.assertEqual(record["before"]["code"], "pipewire_duplex_missing")
        self.assertEqual(record["after"]["code"], "os_audio_visible")
        self.assertEqual(commands[-1], ("systemctl", "start", "qft8-bridge.service"))
        user_command = next(c for c in commands if "restart" in c)
        self.assertEqual(user_command[:4], ("runuser", "-u", "bridge-user", "--"))
        self.assertIn("PULSE_SERVER=unix:/run/user/1000/pulse/native", user_command)

    def test_failure_still_attempts_bridge_restore(self):
        for kwargs, code in (
            ({"restart_error": True}, "audio_restart_failed"),
            ({"start_error": True}, "bridge_start_failed"),
            ({"active": False}, "bridge_start_failed"),
        ):
            commands, record = self.run_recovery(["os_audio_visible"] * 2, code, **kwargs)
            self.assertEqual(commands[-1], ("systemctl", "start", "qft8-bridge.service"))
            self.assertEqual(record["after"]["code"], "os_audio_visible")
        commands, _ = self.run_recovery(["pipewire_duplex_missing"] * 4, "pipewire_duplex_missing")
        self.assertEqual(commands[-1], ("systemctl", "start", "qft8-bridge.service"))


if __name__ == "__main__":
    unittest.main()
