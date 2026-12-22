# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

PKGROOT		= /opt/stack
ROLLROOT	= ../../../..
DEPENDS.FILES	= Python-$(VERSION).tar.xz

include $(STACKBUILD)/etc/CCRules.mk

BOOTSTRAP.ubuntu = libreadline-dev xz-utils libssl-dev libbz2-dev libffi-dev libsqlite3-dev

bootstrap:
	$(STACKBUILD)/bin/package-install $(BOOTSTRAP.ubuntu)
	$(MAKE) install-package
	$(PY.PATH) -mensurepip


build:
	tar -xf $(DEPENDS.FILES)
	( 								\
		cd Python-$(VERSION);					\
		./configure --prefix=$(PKGROOT)				\
			--enable-shared					\
			--without-ensurepip				\
			--without-pymalloc;				\
		$(MAKE);						\
	)

install::
	mkdir -p $(ROOT)/$(PKGROOT)
	(								\
		cd Python-$(VERSION);					\
		$(MAKE) install DESTDIR=$(ROOT) ;			\
	)
	# Lay down the ldconf file in the right place.
	# %post and %postun will run ldconfig to apply it.
	mkdir -p $(ROOT)/etc/ld.so.conf.d
	cp stacki-python.conf $(ROOT)/etc/ld.so.conf.d/

clean::
	rm -rf Python-$(VERSION)
