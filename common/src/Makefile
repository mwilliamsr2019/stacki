# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

ifndef ROLL
include ../../version.mk
endif

include order-$(ROLL).mk

order-$(ROLL).mk: Makefile ../../version.mk $(shell find . -name version.mk)
	stack/build/build/bin/gen-order > $@

-include order-$(ROLL)-$(RELEASE).mk

clean.order:
	-rm -f order-$(ROLL).mk

bootstrap:
	$(MAKE) -C foundation/python $@
	$(MAKE) -C foundation/python-packages $@
	$(MAKE) -C stack/templates $@
	$(MAKE) -C stack/mq $@
	$(MAKE) -C stack/probepal $@
	@for dir in $(SRCDIRS); do					\
		if [ "$$dir" != "foundation/python" -a			\
		     "$$dir" != "foundation/python-packages" -a		\
		     "$$dir" != "stack/templates" -a			\
		     "$$dir" != "stack/mq" -a				\
		     "$$dir" != "stack/probepal" ]; then			\
			(cd $$dir; $(MAKE) $@);				\
		fi;							\
	done

rpm pkg clean nuke:
	@for dir in $(SRCDIRS); do			\
		(cd $$dir; $(MAKE) $@);			\
	done

dump-info::
	@for x in *; do					\
		if [ -d $$x ]; then			\
			(cd $$x; $(MAKE) $@); 		\
		fi;					\
	done
