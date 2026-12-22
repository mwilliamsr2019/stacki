# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@
#
# @rocks@
# Copyright (c) 2000 - 2010 The Regents of the University of California
# All rights reserved. Rocks(r) v5.4 www.rocksclusters.org
# https://github.com/Teradata/stacki/blob/master/LICENSE-ROCKS.txt
# @rocks@

PKGROOT		= /export/stack/sbin/
ROLLROOT	= ../../../..
DEPENDS.FILES	= $(wildcard *.cgi) stage-ubuntu-pxe

include $(STACKBUILD)/etc/CCRules.mk

build:

install::
	mkdir -p $(ROOT)/$(PKGROOT)
	(								\
		$(INSTALL) -m 0755 *.cgi $(ROOT)/$(PKGROOT) ;		\
	)
	mkdir -p $(ROOT)/opt/stack/bin
	$(INSTALL) -m 0755 stage-ubuntu-pxe $(ROOT)/opt/stack/bin/stack-stage-ubuntu-pxe

