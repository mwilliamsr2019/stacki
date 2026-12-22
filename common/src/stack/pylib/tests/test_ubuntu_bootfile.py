import importlib.util
import sys
import types
from pathlib import Path

import stack

commands = types.ModuleType('stack.commands')


class CommandImplementation:
	def __init__(self, owner):
		self.owner = owner


commands.Implementation = CommandImplementation
original_commands = sys.modules.get('stack.commands')
original_stack_commands = getattr(stack, 'commands', None)
sys.modules['stack.commands'] = commands
stack.commands = commands


def _load_implementation(name):
	path = (
		Path(__file__).parents[2]
		/ 'command'
		/ 'stack'
		/ 'commands'
		/ 'report'
		/ 'host'
		/ 'bootfile'
		/ f'imp_ubuntu_{name}.py'
	)
	module_spec = importlib.util.spec_from_file_location(
		f'test_imp_ubuntu_{name}', path
	)
	module = importlib.util.module_from_spec(module_spec)
	module_spec.loader.exec_module(module)
	return module.Implementation


PxeImplementation = _load_implementation('pxe')
UefiImplementation = _load_implementation('uefi')
if original_commands is None:
	del sys.modules['stack.commands']
else:
	sys.modules['stack.commands'] = original_commands
if original_stack_commands is None:
	del stack.commands
else:
	stack.commands = original_stack_commands


class Owner:
	db = None

	def __init__(self):
		self.output = []

	def addOutput(self, host, text):
		self.output.append(text)


def _host(boot_type='install'):
	return {
		'host': 'worker-0',
		'type': boot_type,
		'kernel': 'localboot 0',
		'ramdisk': '',
		'args': '',
		'attrs': {
			'ubuntu.version': '24.04',
			'Kickstart_PrivateAddress': '192.0.2.1',
		},
	}


def test_ubuntu_pxelinux_config_uses_staged_artifacts_and_autoinstall():
	owner = Owner()
	implementation = PxeImplementation(owner)

	implementation.run((_host(), {}))
	output = '\n'.join(owner.output)

	assert 'kernel ubuntu/24.04/vmlinuz' in output
	assert 'initrd=ubuntu/24.04/initrd' in output
	assert 'url=http://192.0.2.1/install/ubuntu/24.04/' in output
	assert (
		'ds=nocloud-net;s=http://192.0.2.1/install/sbin/'
		'ubuntu-autoinstall.cgi/' in output
	)


def test_ubuntu_uefi_config_escapes_nocloud_separator():
	owner = Owner()
	implementation = UefiImplementation(owner)

	implementation.run((_host(), {}))
	output = '\n'.join(owner.output)

	assert 'linux /ubuntu/24.04/vmlinuz' in output
	assert (
		r'ds=nocloud-net\;s=http://192.0.2.1/install/sbin/'
		'ubuntu-autoinstall.cgi/' in output
	)
	assert 'initrd /ubuntu/24.04/initrd' in output


def test_ubuntu_uefi_os_action_boots_local_disk():
	owner = Owner()
	implementation = UefiImplementation(owner)
	host = _host(boot_type='os')

	implementation.run((host, {}))
	output = '\n'.join(owner.output)

	assert 'search --no-floppy --file --set=root /EFI/ubuntu/shimx64.efi' in output
	assert 'chainloader /EFI/ubuntu/shimx64.efi' in output
