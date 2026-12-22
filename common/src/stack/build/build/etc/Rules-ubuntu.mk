ifndef __RULES_UBUNTU_MK
__RULES_UBUNTU_MK = yes

PYTHON = /opt/stack/bin/python3
WEBSERVER_ROOT = /var/www/html
PATCH = patch
USERID = $(shell id -u)
INSTALL = install
TARGET_PKG = deb
BOOTABLE ?= 0
TAR = tar
INIT_SCRIPTS_DIR = /etc/init.d
PROFILE_DIR = /export/profile
MPIROOT = /opt/openmpi

BUILD.PREFIX ?= build
DEBIAN.ROOT ?= $(CURDIR)/$(ROLLROOT)/$(BUILD.PREFIX)-$(ROLL)-$(STACK)
REDHAT.ROOT = $(DEBIAN.ROOT)
DEBIAN.PACKAGES = $(DEBIAN.ROOT)/DEBS
DEBIAN.ARCH = $(shell dpkg-architecture -qDEB_HOST_ARCH)
DEBIAN.STAGING = $(DEBIAN.ROOT)/tmp/$(NAME)
DEBIAN.NAME = $(shell printf '%s' '$(NAME)' | tr '[:upper:]' '[:lower:]')
DEBIAN.VERSION = $(VERSION)-$(RELEASE)
DEBIAN.DEPENDS ?= $(shell printf '%s' '$(DEB.DEPENDS)' | tr '[:upper:]' '[:lower:]')

ifdef __ROLLS_MK
DEBIAN.NAME = $(NAME)-kickstart
DEBIAN.ARCH = all
endif

DEBIAN.FILE = $(DEBIAN.PACKAGES)/$(DEBIAN.ARCH)/$(DEBIAN.NAME)_$(DEBIAN.VERSION)_$(DEBIAN.ARCH).deb

.PHONY: deb debs pkg package-mkdirs install-deb install-package

build:

package-mkdirs:
	mkdir -p $(DEBIAN.PACKAGES)/$(DEBIAN.ARCH)

deb: $(DEBIAN.FILE)
debs: deb
pkg: deb

$(DEBIAN.FILE): Makefile $(DEPENDS.FILES)
	rm -rf $(DEBIAN.STAGING)
	mkdir -p $(DEBIAN.STAGING)/DEBIAN $(DEBIAN.PACKAGES)/$(DEBIAN.ARCH)
	$(MAKE) build
	$(MAKE) ROOT=$(DEBIAN.STAGING) install
	printf 'Package: %s\nVersion: %s\nSection: admin\nPriority: optional\nArchitecture: %s\nMaintainer: Stacki Maintainers <info@stackiq.com>\n' \
		'$(DEBIAN.NAME)' '$(DEBIAN.VERSION)' '$(DEBIAN.ARCH)' > $(DEBIAN.STAGING)/DEBIAN/control
	if [ -n "$(DEBIAN.DEPENDS)" ]; then printf 'Depends: %s\n' '$(DEBIAN.DEPENDS)' >> $(DEBIAN.STAGING)/DEBIAN/control; fi
	printf 'Description: Stacki package $(DEBIAN.NAME)\n' >> $(DEBIAN.STAGING)/DEBIAN/control
	printf '#!/bin/sh\nset -e\nldconfig\n' > $(DEBIAN.STAGING)/DEBIAN/postinst
	chmod 755 $(DEBIAN.STAGING)/DEBIAN/postinst
	printf '#!/bin/sh\nset -e\nldconfig\n' > $(DEBIAN.STAGING)/DEBIAN/postrm
	chmod 755 $(DEBIAN.STAGING)/DEBIAN/postrm
	dpkg-deb --build --root-owner-group $(DEBIAN.STAGING) $@
	rm -rf $(DEBIAN.STAGING)

install-deb: deb
	dpkg -i $(DEBIAN.FILE)

install-package: install-deb

dump-target:
	@echo $(DEBIAN.FILE)

clean::
	rm -rf $(DEBIAN.STAGING)

endif
