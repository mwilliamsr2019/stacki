# Ubuntu migration and provisioning

This fork is being adapted for Ubuntu Server 22.04 and 24.04 on x86_64.
It adds Debian package and pallet builds, a native frontend bootstrap, Ubuntu
PXE/autoinstall profiles, APT repositories, Netplan, systemd-resolved, and
Ubuntu-specific DHCP, DNS, Apache and service configuration.

**Status:** experimental. An Ubuntu 22.04 BIOS VM was installed and rebooted
after manual frontend and backend repairs. A clean end-to-end installation
with all current changes, Ubuntu 24.04, and UEFI PXE have not been verified.
The Ubuntu roll does not yet build a bootable Stacki installer
(`BOOTABLE=1` is unimplemented). Use disposable VMs and keep console access.
Autoinstall can erase disk data; its storage step is currently interactive.

## Build and bootstrap the frontend

Build the pallet archive from the repository root. This uses Docker for the
build only; do not run the frontend container for this procedure:

```bash
docker build --build-arg UBUNTU_VERSION=22.04 \
  -f docker/frontend/Dockerfile \
  -t stacki/frontend-ubuntu:22.04-pxe .
docker create --name stacki-pallet-export stacki/frontend-ubuntu:22.04-pxe
docker cp stacki-pallet-export:/tmp/stacki.tar ./stacki.tar
docker rm stacki-pallet-export
scp ./stacki.tar ubuntu/bootstrap-frontend <VM_USER>@<VM_IP>:/tmp/
```

For Ubuntu 24.04, build with `UBUNTU_VERSION=24.04` and use the matching image
tag. Install Ubuntu Server in a disposable VM, configure its private NIC with
a static IPv4 address and default route, then run the copied script from the
VM console, replacing the interface name with the VM's actual NIC:

```bash
sudo bash /tmp/bootstrap-frontend /tmp/stacki.tar enp1s0
```

For PXE, connect the frontend VM and client VM to the same isolated libvirt
network, disable libvirt's DHCP on that network, and use the Stacki frontend
as its DHCP server. The frontend VM needs outbound access while the bootstrap
installs packages. The selected interface must have the static address and
default IPv4 route used by Stacki.

The bootstrap applies the frontend profile and may reconfigure networking, so
run it from the VM console. A completion message alone does not establish that
the frontend is ready: verify pallet registration and box membership, Apache,
DHCP, TFTP, and profile generation. The tested frontend required manual
repairs, including registration of the pallet and installation of the real
`stack-kickstart` package. Rebuild the pallet to include the latest fixes;
an older `stacki.tar` does not acquire changes made in this checkout.

Stage a matching Ubuntu Server ISO on the frontend:

```bash
sudo /opt/stack/bin/stack-stage-ubuntu-pxe 22.04 /path/to/ubuntu-server.iso
```

The helper stages the kernel and initrd under `/tftpboot/pxelinux/ubuntu/`
and the ISO under `/export/stack/ubuntu/`. Use `24.04` with a matching ISO
for that release.

## Backend PXE and DNS

Register each backend and its PXE interface, including its MAC and IP address,
and configure the Ubuntu version, username, and SSH public key attributes.
The PXE network must reach the frontend's DHCP, TFTP and HTTP services. The
backend must also reach Ubuntu package repositories, including through a
correctly configured gateway and DNS server where necessary. Configure routing
or NAT for the actual network; this project does not automatically establish
it for an isolated PXE network.

Set `Kickstart_PrivateKickstartHost` and `Kickstart_PrivateAddress` to a
frontend address reachable from the backend, and
`Kickstart_PrivateDNSServers` to reachable DNS IPv4 addresses, comma-separated.
These are Stacki attributes, not literal values from a particular site.
Intrinsic values can override host attributes; where appropriate, set
`const_overwrite=false` on the host and verify the effective attributes:

```bash
stack list host attr <host> attr=Kickstart_PrivateKickstartHost
stack list host attr <host> attr=Kickstart_PrivateAddress
stack list host attr <host> attr=Kickstart_PrivateDNSServers
stack report host repo <host>
stack report host resolv <host>
```

The Ubuntu DHCP report advertises the host's configured private DNS servers.
Apply updated DHCP reports on the frontend and verify the running server's
configuration; changing files in a checkout does not update an installed
frontend. DNS must work **before** cloud-init downloads packages and runs the
Stacki profile. The profile also configures systemd-resolved for the installed
system. A manual DNS fix on one backend does not configure future clients.

For a disposable backend, set its boot action to `install` and PXE boot it.
After installation, check that the action is `os` before rebooting; otherwise
the machine may enter the installer again. A new empty disk cannot boot with
the `os` action. Inspect cloud-init logs and the installed packages if
provisioning fails. A successful manual profile rerun does not clear a
previous cloud-init error.

The test deployment required manual DNS and profile recovery. The generated
DHCP DNS option has been checked in the server configuration but has not yet
been verified in a fresh end-to-end provisioning run.
