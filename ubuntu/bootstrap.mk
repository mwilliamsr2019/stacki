# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# @copyright@

BOOTSTRAP_PACKAGES = build-essential git curl cpio gawk pkg-config dpkg-dev debhelper fakeroot rpm2cpio genisoimage
BOOTSTRAP_PACKAGES += apache2 apache2-dev libvirt-dev
BOOTSTRAP_PACKAGES += python3 python3-dev python3-pip
BOOTSTRAP_PACKAGES += openssh-server rsync squashfs-tools vim emacs-nox

bootstrap:
	../common/src/stack/build/build/bin/package-install $(BOOTSTRAP_PACKAGES)
