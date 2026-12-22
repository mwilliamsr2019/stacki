![alt tag](logo.png)


# Stacki

This fork adds experimental Ubuntu Server 22.04 and 24.04 support, including
Debian package builds, a native frontend bootstrap, and backend PXE
provisioning. See [Ubuntu setup and current limitations](ubuntu/README.md).

## Install a native Ubuntu frontend

This experimental procedure installs Stacki onto an **existing, dedicated**
Ubuntu Server 22.04 or 24.04 x86_64 instance, not inside a container. A clean
end-to-end bootstrap has not yet been verified; the tested Ubuntu 22.04 setup
needed manual repairs. Do not use a production or shared system. Back it up
first and keep console access: the bootstrap installs packages, changes system
configuration and services, can disrupt networking, and switches to
`multi-user.target`.

1. Prepare the frontend with sudo access, working DNS and internet access, and
   a statically configured IPv4 interface carrying the default route. Identify
   that interface and verify the host and package repositories:

   ```bash
   . /etc/os-release && echo "$PRETTY_NAME"
   uname -m
   ip -4 route show default
   getent ahostsv4 archive.ubuntu.com
   sudo apt-get update -o APT::Update::Error-Mode=any
   ```

   The interface passed to the bootstrap must have both an IPv4 address and
   the default route; it is not necessarily the separate PXE interface.

2. On a build machine with Git and Docker, clone this repository and build a
   pallet matching the frontend's Ubuntu release. For 22.04:

   ```bash
   git clone --branch develop https://github.com/mwilliamsr2019/stacki.git
   cd stacki
   docker build --build-arg UBUNTU_VERSION=22.04 \
     -f docker/frontend/Dockerfile -t stacki/frontend-ubuntu:22.04-pxe .
   docker create --name stacki-pallet-export stacki/frontend-ubuntu:22.04-pxe
   docker cp stacki-pallet-export:/tmp/stacki.tar ./stacki.tar
   docker rm stacki-pallet-export
   scp ./stacki.tar ubuntu/bootstrap-frontend FRONTEND_USER@FRONTEND_IP:/tmp/
   ```

   Replace `FRONTEND_USER` and `FRONTEND_IP` with the instance's SSH user and
   address. For 24.04, use `UBUNTU_VERSION=24.04` and a matching image tag in
   both Docker commands. Docker is needed for the build, not on the native
   frontend. Use a freshly built archive so it includes the current changes.

3. From the frontend **console**, replace `enp1s0` with the interface
   identified in step 1 and run:

   ```bash
   ip -4 addr show dev enp1s0
   sudo bash /tmp/bootstrap-frontend /tmp/stacki.tar enp1s0
   ```

   The script prints the location of its generated profile and bootstrap log.
   Stop and inspect errors rather than assuming a partial installation is
   usable.

4. Verify the frontend even if the script reports success:

   ```bash
   /opt/stack/bin/stack list pallet
   /opt/stack/bin/stack list box
   dpkg-query -W -f='${Package} ${Status}\n' stack-kickstart
   ls -l /export/stack/sbin/profile.cgi
   sudo apache2ctl configtest
   systemctl is-active apache2 isc-dhcp-server
   ```

   The Stacki pallet should be registered and enabled for the appropriate
   boxes, the real `stack-kickstart` package and CGI should exist, and the
   relevant services should be active. A completion message alone does not
   establish readiness. See [Ubuntu setup and current limitations](ubuntu/README.md)
   for ISO staging, PXE networking, DNS, backend configuration and known
   limitations.

### Physical frontend: two-network prerequisites

Use a dedicated x86_64 server with Ubuntu Server 22.04 or 24.04, sudo and
local or out-of-band console access, sufficient storage for the pallet and
Ubuntu ISOs, and a working DNS resolver and internet access on its LAN. The
backend must support PXE boot and have a disposable installation disk.

Connect one physical NIC to the management LAN and the other to an isolated
PXE switch or VLAN shared with the backends. Disable other DHCP servers on
the PXE segment. Do not bridge the two NICs. The LAN interface carries the
frontend's default route; the PXE interface has a static address and **no**
second default route. The subnets must not overlap. If backends need internet
access through the frontend, configure forwarding and NAT as below.

For example, with Netplan and `networkd`, the following addresses are
**examples**; replace the NIC names, addresses, gateway and DNS with your
site's values. Integrate the settings into your existing Netplan configuration
rather than creating conflicting definitions for the same interfaces:

```yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    enp1s0:                     # LAN
      addresses: [10.20.0.10/24]
      routes:
        - to: default
          via: 10.20.0.1
      nameservers:
        addresses: [10.20.0.53]
    enp2s0:                     # isolated PXE network
      addresses: [192.168.50.1/24]
```

Protect Netplan files with `sudo chmod 600 /etc/netplan/<file>.yaml`. From the
console, use `sudo netplan try`, confirm the change, then check
`ip -4 addr` and `ip -4 route`. The native bootstrap's interface argument
must be the **LAN NIC with the default route**. After bootstrap, separately
register the PXE network, frontend PXE interface and backend interfaces in
Stacki; configure DHCP and TFTP to serve only the intended private network.
Make the frontend PXE address the backend gateway, and configure a DNS server
that backends can reach through it.

### UFW firewall and private-network routing

The following IPv4 example is for the topology above. Replace **every** value
with your actual interface names, trusted management subnet, PXE subnet and
frontend PXE address. It assumes UFW manages the host firewall and outbound
traffic is allowed. Inspect existing UFW/NAT rules first; do not duplicate
them or apply this over another firewall manager without integrating the
rules. Allow management SSH before enabling UFW and keep console access in
case connectivity is lost.

```bash
LAN_IF=enp1s0
PXE_IF=enp2s0
ADMIN_NET=10.20.0.0/24
PXE_NET=192.168.50.0/24
PXE_IP=192.168.50.1

sudo ufw status verbose
sudo ufw allow in on "$LAN_IF" proto tcp from "$ADMIN_NET" to any port 22
sudo ufw allow in on "$PXE_IF" proto tcp from "$PXE_NET" to "$PXE_IP" port 22
sudo ufw allow in on "$PXE_IF" proto tcp from "$PXE_NET" to "$PXE_IP" port 80
sudo ufw allow in on "$PXE_IF" proto tcp from "$PXE_NET" to "$PXE_IP" port 443
sudo ufw allow in on "$PXE_IF" proto tcp from "$PXE_NET" to "$PXE_IP" port 3825
sudo ufw allow in on "$PXE_IF" proto udp from any to any port 67
sudo ufw allow in on "$PXE_IF" proto udp from "$PXE_NET" to "$PXE_IP" port 69
sudo ufw allow in on "$PXE_IF" proto udp from "$PXE_NET" to "$PXE_IP" port 20000:20100
sudo ufw route allow in on "$PXE_IF" out on "$LAN_IF" from "$PXE_NET"
```

Port 67/UDP accepts DHCP requests, including broadcasts from unconfigured
clients. Port 69/UDP starts TFTP; transfers use additional UDP ports. After
the bootstrap, check `/etc/default/isc-dhcp-server` has
`INTERFACESv4="enp2s0"` (using your PXE interface). Configure
`/etc/default/tftpd-hpa` to listen on the PXE address and restrict transfer
ports to the range opened above. Retain its other settings and set:

```text
TFTP_ADDRESS="192.168.50.1:69"
TFTP_OPTIONS="--secure --verbose --port-range 20000:20100"
```

Substitute the real PXE address, restart with
`sudo systemctl restart tftpd-hpa`, and check its status. A subsequent Stacki
profile or DHCP sync may rewrite these files, so recheck them after applying
configuration.

TCP 80 serves the installer, profiles and packages; TCP 443 is for HTTPS if
configured. TCP 3825 is used by Stacki's ludicrous-speed service where
enabled. If the frontend supplies DNS to backends, also allow UDP and TCP 53
from the PXE subnet to its PXE address. If it supplies NTP, allow UDP 123.
For Stacki message-queue features, allow UDP 5000 and, where needed, TCP
5001-5002 from the trusted PXE subnet. Do not expose these optional services
on the management LAN unless explicitly required.

Enable IPv4 forwarding persistently, first checking for conflicting sysctl
settings:

```bash
printf 'net.ipv4.ip_forward=1\n' | sudo tee /etc/sysctl.d/99-stacki-forwarding.conf
sudo sysctl --system
sysctl net.ipv4.ip_forward
```

For NAT, add the following **literal example** to `/etc/ufw/before.rules`
before the `*filter` section, substituting your actual PXE subnet and LAN
interface. If a `*nat` table already exists, add only the `-A` rule before
its `COMMIT` instead of adding another table; do not duplicate an existing
MASQUERADE rule.

```text
*nat
:POSTROUTING ACCEPT [0:0]
-A POSTROUTING -s 192.168.50.0/24 -o enp1s0 -j MASQUERADE
COMMIT
```

After reviewing the management SSH rule and all existing policies, run
`sudo ufw enable` if UFW is inactive, or `sudo ufw reload` if already active.
Check `sudo ufw status verbose`, `systemctl status ufw`, and
`sudo iptables -t nat -S POSTROUTING`. Also verify the backend's gateway, DNS
lookup, and access to Ubuntu package repositories. The configuration is
IPv4-only; separately design IPv6 filtering and routing if IPv6 is used.
The DNS server must be reachable from the backend, and firewalls on the LAN
or upstream resolver must permit the forwarded traffic.

The original Stacki 5.6.5 release and downloads are
[here](https://github.com/Teradata/stacki/releases/tag/stacki-5.6.5).

New release:
* [Documentation for Stacki 5.x](https://github.com/Teradata/stacki/wiki)

Previous release:
* [Documentation for Stacki 4.0](https://github.com/Teradata/stacki-documentation-4.x/wiki)

## Mailing list and Slack

Join the GoogleGroups  [mailing list](https://groups.google.com/forum/#!forum/stacki)

Longer, detailed solutions get posted to the mailing list.

Join the [Slack Channel](https://join.slack.com/t/stacki/shared_invite/enQtMzEwOTIzMTIyOTk1LWMzMGJhZGUxNDc2ODczMDM1ODkwYmM5MGZlOWUxMTVmMDQ5NzZhZmVmNDEwZDIwZWY3NzVlOGM0NjIxMjJiYjY)

Lots of things happen here. Smart things. Funny things. Questions whose answer is usually 'RTFM' except we know how to say it nicely. Well, some of us do.

# What is Stacki?

Stacki is a bare metal install tool originally built for CentOS/RHEL/SLES that can take your servers from bare hardware (or virtual hardware) to working Linux - ready to install applications. This fork is being adapted for Ubuntu; its Ubuntu support remains experimental. Stacki has a long history, and is in use at some of the most demanding organizations in the world.

The Stacki default installation process will bring bare metal infrastructure (or VMs) to a ping and a prompt. The frontend machine has password-less SSH access to the backend machines on first boot, and the repositories on the frontend act as repositories for all backend machines. All machines will be at the latest kernel and RPM revisions of the OS and installed applications.

## I know whatever, what does Stacki do?

* Install OS.
* Configure OS.
* Configure RAID controllers and partitioning (both customizable). This means you never have to touch a monitor and keyboard to customize the RAID configuration on machines, not even once. Set-up the RAID controller configuration via spreadsheet, ingest it, and install. The RAID will be configured on first installation with no human interaction required.
* Configure networking. This includes configuring multiple network interfaces, multiple network types: IB, 10G, 1G, and authenticated SSH password-less access at boot.
* Machines are disposable. Everything is built from the ground up programmatically. Recovering from disasters is a simple rebuild.
* Data is preserved across reinstalls.
* Integrates with DevOps tools: Ansible, Puppet, Chef, Salt.
* Leave you to be productive, to focus on more interesting problems.
