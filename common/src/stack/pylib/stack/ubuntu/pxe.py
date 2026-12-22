# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

import ipaddress


SUPPORTED_UBUNTU_VERSIONS = {'22.04', '24.04'}


def install_details(attrs):
	version = attrs.get('ubuntu.version')
	if version not in SUPPORTED_UBUNTU_VERSIONS:
		raise ValueError(
			'Set host attribute ubuntu.version to 22.04 or 24.04 before '
			'synchronizing its install boot action.'
		)

	server = attrs.get('Kickstart_PrivateKickstartHost') or attrs.get(
		'Kickstart_PrivateAddress'
	)
	try:
		server = str(ipaddress.IPv4Address(server))
	except (ipaddress.AddressValueError, TypeError):
		raise ValueError(
			'The frontend private address is missing or is not an IPv4 address.'
		)

	base_url = f'http://{server}/install'
	iso = (
		f'{base_url}/ubuntu/{version}/'
		f'ubuntu-{version}-live-server-amd64.iso'
	)
	nocloud = f'{base_url}/sbin/ubuntu-autoinstall.cgi/'
	kernel = f'ubuntu/{version}/vmlinuz'
	initrd = f'ubuntu/{version}/initrd'

	return {
		'version': version,
		'server': server,
		'iso': iso,
		'nocloud': nocloud,
		'kernel': kernel,
		'initrd': initrd,
	}
