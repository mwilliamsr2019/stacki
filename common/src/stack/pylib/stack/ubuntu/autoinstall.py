import base64
import binascii
import ipaddress
import json
import re


# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

_USERNAME = re.compile(r'^[a-z_][a-z0-9_-]{0,30}\$?$')
_KEY_TYPES = {
	'ssh-ed25519',
	'ssh-rsa',
	'ecdsa-sha2-nistp256',
	'ecdsa-sha2-nistp384',
	'ecdsa-sha2-nistp521',
	'sk-ssh-ed25519@openssh.com',
	'sk-ecdsa-sha2-nistp256@openssh.com',
}


def _validated_keys(keys):
	if isinstance(keys, str):
		keys = keys.splitlines()

	validated = []
	for line in keys:
		parts = line.strip().split()
		if len(parts) < 2 or parts[0] not in _KEY_TYPES:
			raise ValueError('ubuntu.ssh_authorized_keys must contain public SSH keys.')
		try:
			decoded = base64.b64decode(parts[1], validate=True)
		except (binascii.Error, ValueError):
			raise ValueError('ubuntu.ssh_authorized_keys contains an invalid key.')
		if len(decoded) < 4:
			raise ValueError('ubuntu.ssh_authorized_keys contains an invalid key.')
		type_length = int.from_bytes(decoded[:4], 'big')
		try:
			key_type = decoded[4:4 + type_length].decode('ascii')
		except UnicodeDecodeError:
			raise ValueError('ubuntu.ssh_authorized_keys contains an invalid key.')
		if key_type != parts[0]:
			raise ValueError('ubuntu.ssh_authorized_keys contains an invalid key.')
		validated.append(' '.join(parts[:3]))

	if not validated:
		raise ValueError('Set ubuntu.ssh_authorized_keys to at least one public SSH key.')
	return validated


def user_data(host, username, keys, server):
	if not isinstance(username, str) or not _USERNAME.fullmatch(username):
		raise ValueError('Set ubuntu.username to a valid Linux username.')
	try:
		server = str(ipaddress.IPv4Address(server))
	except (ipaddress.AddressValueError, TypeError):
		raise ValueError('The frontend private address is missing or is not an IPv4 address.')

	autoinstall = {
		'version': 1,
		'interactive-sections': ['storage'],
		'ssh': {
			'install-server': True,
			'allow-pw': False,
		},
		'user-data': {
			'users': [{
				'name': username,
				'gecos': username,
				'groups': ['adm', 'sudo'],
				'sudo': 'ALL=(ALL) NOPASSWD:ALL',
				'shell': '/bin/bash',
				'lock_passwd': True,
				'ssh_authorized_keys': _validated_keys(keys or ''),
			}],
			'hostname': host,
			'runcmd': [[
				'bash',
				'-o',
				'pipefail',
				'-c',
				'apt-get update && '
				'DEBIAN_FRONTEND=noninteractive apt-get install -y curl && '
				f'curl --fail --silent --show-error --retry 10 '
				f'--retry-connrefused --retry-delay 5 --local-port 800-1023 '
				f"'http://{server}/install/sbin/profile.cgi"
				'?os=ubuntu&arch=x86_64&np=1\' | bash',
			]],
		},
	}
	return '#cloud-config\n' + json.dumps(
		{'autoinstall': autoinstall}, sort_keys=True
	) + '\n'


def meta_data(host):
	return json.dumps({
		'instance-id': f'stacki-{host}',
		'local-hostname': host,
	}) + '\n'
