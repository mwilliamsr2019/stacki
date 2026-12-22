#!/bin/bash
#
# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

LOCK=/var/lock/subsys/barnacle
STACK=/opt/stack/bin/stack

set -euo pipefail

if [ -e "$LOCK" ]; then
	exit 0
fi

set -x

cd /tmp

PALLET_ROOT=/export/stack/pallets/stacki
PALLET_ARCH_DIR=
for candidate in "$PALLET_ROOT"/*/*/*/*; do
	if [ -d "$candidate/DEBS" ]; then
		PALLET_ARCH_DIR=$candidate
		break
	fi
done

if [ -z "$PALLET_ARCH_DIR" ]; then
	echo "No Debian packages found in the Stacki pallet" >&2
	exit 1
fi

ARCH=$(basename "$PALLET_ARCH_DIR")
OS=$(basename "$(dirname "$PALLET_ARCH_DIR")")
RELEASE=$(basename "$(dirname "$(dirname "$PALLET_ARCH_DIR")")")
VERSION=$(basename "$(dirname "$(dirname "$(dirname "$PALLET_ARCH_DIR")")")")
NAME=$(basename "$PALLET_ROOT")

cat > /tmp/rolls.xml <<EOF
<rolls>
	<roll url="/export/stack/pallets" name="$NAME" version="$VERSION" release="$RELEASE" os="$OS" arch="$ARCH"/>
</rolls>
EOF

"$STACK" report siteattr > site.attrs
echo platform:docker >> site.attrs

"$STACK" list node xml server attrs=site.attrs > profile.xml
"$STACK" list host profile chapter=main profile=bash < profile.xml > profile.sh

bash profile.sh | tee barnacle.log
/usr/sbin/apache2ctl configtest
systemctl restart apache2

"$STACK" add pallet /export/stack/pallets/stacki run_hooks=no
"$STACK" enable pallet %
"$STACK" enable pallet % box=frontend run_hooks=no

mkdir -p "$(dirname "$LOCK")"
touch "$LOCK"

# in lieu of reboot -- start all the runlevel 3 daemons

systemctl enable /etc/systemd/system/last.target
systemctl isolate multi-user.target

echo DONE | tee -a barnacle.log



