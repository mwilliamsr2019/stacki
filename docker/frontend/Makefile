.PHONY: build build-22.04 build-24.04

UBUNTU_VERSION ?= 22.04

build: Dockerfile barnacle.sh
	(cd ../.. && docker build --build-arg UBUNTU_VERSION=$(UBUNTU_VERSION) \
		-f docker/frontend/Dockerfile -t stacki/frontend-ubuntu:$(UBUNTU_VERSION) .)

build-22.04:
	$(MAKE) build UBUNTU_VERSION=22.04

build-24.04:
	$(MAKE) build UBUNTU_VERSION=24.04
