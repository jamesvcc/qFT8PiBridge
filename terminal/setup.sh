#!/bin/bash
# =============================================================================
#  qFT8PiBridge
#  Raspberry Pi Appliance for qFT8 Bridge
# =============================================================================
#
#  Copyright (C) 2026 James Currie-Cathey (G5JCC)
#
#  SPDX-License-Identifier: GPL-3.0-or-later
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
#  See the LICENSE file for the full licence terms.
#
#  Project:     https://github.com/jamesvcc/qFT8PiBridge
#  Author:      James Currie-Cathey (G5JCC)
#  Maintainer:  James Currie-Cathey (G5JCC)
#
#  Purpose:     Support the isolated Pi terminal.
#
# =============================================================================

set -euo pipefail
[[ $EUID == 0 && $# == 4 ]] || { echo 'Run sudo bash terminal/setup.sh USER HOST CHAIN KEY'; exit 2; }
account=$1
host=$(printf '%s' "$2" | tr A-Z a-z)
[[ $account =~ ^[a-z_][a-z0-9_-]{0,31}$ && $(id -u "$account") -ge 1000 && $(id -u "$account") -lt 65534 ]]
[[ $host =~ ^[a-z0-9][a-z0-9.-]{0,251}$ ]]
systemctl is-active --quiet ssh.service
test -s /etc/ssh/ssh_host_ed25519_key.pub
openssl x509 -in "$3" -checkend 86400 -noout
check=-checkhost
[[ $host =~ ^[0-9.]+$ ]] && check=-checkip
openssl x509 -in "$3" "$check" "$host" -noout | grep -F 'does match'
python3 - "$3" "$4" <<'PY'
import ssl, sys
ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(*sys.argv[1:], password='')
PY
apt-get update
apt-get install -y --no-remove --no-install-recommends python3-aiohttp python3-asyncssh libjs-xterm
src=$(dirname "$(realpath "$0")")
dest=/opt/qft8-terminal
conf=/etc/qft8-terminal
install -d -m 0755 "$dest" "$conf"
install -m 0644 "$src"/{server.py,index.html,terminal.css,terminal.js} "$dest/"
install -m 0600 "$3" "$conf/chain"
install -m 0600 "$4" "$conf/key"
printf '%s %s\n' "$host" "$account" > "$conf/account"
awk '{print "127.0.0.1",$1,$2}' /etc/ssh/ssh_host_ed25519_key.pub > "$conf/known_hosts"
chmod 0644 "$conf/account" "$conf/known_hosts"
install -m 0644 "$src/qft8-terminal.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable qft8-terminal.service
systemctl restart qft8-terminal.service
sleep 2
systemctl is-active --quiet qft8-terminal.service
printf 'Terminal for %s at https://%s:8443/\n' "$account" "$host"
openssl x509 -in "$conf/chain" -noout -fingerprint -sha256
