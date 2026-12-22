# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

OS=$(shell common/src/stack/build/build/bin/os)
RELEASE=$(shell common/src/stack/build/build/bin/os-release)
DISTRO=$(shell common/src/stack/build/build/bin/distribution)

ROLLROOT = .

-include $(ROLLSBUILD)/etc/CCRolls.mk

.PHONY: 3rdparty
3rdparty: # we need to do the for all OSes
	cd common && $(ROLLSBUILD)/bin/get3rdparty.py
	cd ubuntu && $(ROLLSBUILD)/bin/get3rdparty.py

bootstrap-make:
	$(MAKE) -C $(OS) -f bootstrap.mk RELEASE=$(RELEASE) bootstrap
	$(MAKE) -C common/src/stack/build bootstrap

bootstrap: bootstrap-make
ifeq ($(STACKBUILD),)
	@echo
	@echo
	@echo Stacki build environment is now installed. Before you can
	@echo continue you will need to logout and login again. Then re-run
	@echo "make bootstrap" again.
	@echo
	@echo
	@/bin/false # stop the caller from continuing
else
	$(MAKE) 3rdparty
	$(MAKE) -C common/src $@
endif
	$(MAKE) -C $(OS) -f bootstrap.mk $@
	$(MAKE) -C $(OS)/src $@


preroll::
	make -C common/src pkg
	make -C $(OS)/src pkg
	make -C tools/fab pkg
	apt-get install -y ./build-$(ROLL)-$(STACK)/DEBS/$(shell dpkg-architecture -qDEB_HOST_ARCH)/*.deb
	mkdir -p build-$(ROLL)-$(STACK)/graph
	mkdir -p build-$(ROLL)-$(STACK)/nodes
	mkdir -p build-$(ROLL)-$(STACK)/pallet_hooks/common
	mkdir -p build-$(ROLL)-$(STACK)/pallet_hooks/$(OS)
	for file in common/graph/*.xml $(OS)/graph/*.xml; do \
		if test -f "$$file"; then cp "$$file" build-$(ROLL)-$(STACK)/graph/; fi; \
	done
	for file in common/nodes/*.xml $(OS)/nodes/*.xml; do \
		if test -f "$$file"; then cp "$$file" build-$(ROLL)-$(STACK)/nodes/; fi; \
	done
	-cp -r common/pallet_hooks/ build-$(ROLL)-$(STACK)/pallet_hooks/common/
	-cp -r $(OS)/pallet_hooks/  build-$(ROLL)-$(STACK)/pallet_hooks/$(OS)/

clean::
	rm -rf build-$(ROLL)-$(STACK)/graph/
	rm -rf build-$(ROLL)-$(STACK)/nodes/
	rm -rf build-$(ROLL)-$(STACK)/pallet_hooks/
