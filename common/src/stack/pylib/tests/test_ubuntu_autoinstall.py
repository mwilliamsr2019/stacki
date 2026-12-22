import base64
import json

import pytest

from stack.ubuntu.autoinstall import meta_data, user_data
from stack.ubuntu.pxe import install_details


def _ssh_key():
	key_type = b'ssh-ed25519'
	blob = (
		len(key_type).to_bytes(4, 'big')
		+ key_type
		+ (32).to_bytes(4, 'big')
		+ b'a' * 32
	)
	return 'ssh-ed25519 %s test-key' % base64.b64encode(blob).decode()


def test_install_details_selects_staged_ubuntu_release():
	details = install_details({
		'ubuntu.version': '22.04',
		'Kickstart_PrivateAddress': '192.0.2.1',
	})

	assert details['kernel'] == 'ubuntu/22.04/vmlinuz'
	assert details['initrd'] == 'ubuntu/22.04/initrd'
	assert details['iso'].endswith('/ubuntu/22.04/ubuntu-22.04-live-server-amd64.iso')


def test_install_details_rejects_unsupported_or_unconfigured_version():
	for version in ('', '20.04', '22.x'):
		with pytest.raises(ValueError, match='ubuntu.version'):
			install_details({
				'ubuntu.version': version,
				'Kickstart_PrivateAddress': '192.0.2.1',
			})


def test_autoinstall_creates_key_only_admin_user_and_prompts_for_storage():
	key = _ssh_key()
	document = user_data('worker-0', 'stackuser', key, '192.0.2.1')
	config = json.loads(document.removeprefix('#cloud-config\n'))
	autoinstall = config['autoinstall']
	installed_user = autoinstall['user-data']['users'][0]

	assert autoinstall['interactive-sections'] == ['storage']
	assert 'identity' not in autoinstall
	assert autoinstall['ssh']['allow-pw'] is False
	assert installed_user['lock_passwd'] is True
	assert installed_user['sudo'] == 'ALL=(ALL) NOPASSWD:ALL'
	assert installed_user['ssh_authorized_keys'] == [key]
	command = autoinstall['user-data']['runcmd'][0]
	assert command[:3] == ['bash', '-o', 'pipefail']
	assert '--local-port 800-1023' in command[4]
	assert 'profile.cgi?os=ubuntu&arch=x86_64&np=1' in command[4]
	assert json.loads(meta_data('worker-0'))['local-hostname'] == 'worker-0'


def test_autoinstall_requires_username_and_public_key():
	with pytest.raises(ValueError, match='ubuntu.username'):
		user_data('worker-0', '', _ssh_key(), '192.0.2.1')

	with pytest.raises(ValueError, match='public SSH keys'):
		user_data('worker-0', 'stackuser', 'not-a-key', '192.0.2.1')

	with pytest.raises(ValueError, match='invalid key'):
		user_data('worker-0', 'stackuser', 'ssh-ed25519 YWJj key', '192.0.2.1')

	with pytest.raises(ValueError, match='frontend private address'):
		user_data('worker-0', 'stackuser', _ssh_key(), 'not-an-ip')
