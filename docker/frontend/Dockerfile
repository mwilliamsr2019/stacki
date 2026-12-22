ARG UBUNTU_VERSION=22.04
FROM ubuntu:${UBUNTU_VERSION} AS builder

ARG DEBIAN_FRONTEND=noninteractive
WORKDIR /tmp

RUN apt-get update && apt-get install -y --no-install-recommends \
	build-essential ca-certificates cpio curl gawk git python3 python3-dev python3-pip \
	dpkg-dev debhelper fakeroot rpm2cpio squashfs-tools xorriso libvirt-dev apache2 apache2-dev \
	openssh-server rsync vim emacs-nox

COPY . stacki/

RUN make -C stacki bootstrap || true
ENV STACKBUILD=/opt/stack/share/build \
	PALLETBUILD=/opt/stack/share/build/src/pallet \
	ROLLSBUILD=/opt/stack/share/build/src/pallet
RUN make -C stacki bootstrap
RUN make -C stacki BOOTABLE=0
RUN cd stacki/build-stacki-*/disk1 && tar -chf ../../../stacki.tar stacki


FROM ubuntu:${UBUNTU_VERSION}

ARG DEBIAN_FRONTEND=noninteractive
WORKDIR /tmp

EXPOSE 22

RUN apt-get update && apt-get install -y --no-install-recommends \
	git openssh-server rsync systemd systemd-sysv sudo net-tools

COPY --from=builder /tmp/stacki.tar .
COPY docker/frontend/barnacle.sh .

RUN bash -x barnacle.sh

CMD ["/sbin/init"]
