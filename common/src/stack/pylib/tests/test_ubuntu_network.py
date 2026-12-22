import importlib.util
import sys
import types
from pathlib import Path

import pytest
import stack
import yaml

from stack.ubuntu.network import (
	dump_netplan,
	interface_config,
	route_config,
)


def test_interface_config_renders_static_and_dhcp_addresses():
	interfaces = interface_config(
		[
			{
				'interface': 'eno1',
				'mac': 'AA:BB:CC:DD:EE:01',
				'ip': '192.0.2.10',
				'mask': '255.255.255.0',
				'network': 'primary',
				'options': '',
			},
			{
				'interface': 'eno2',
				'mac': 'AA:BB:CC:DD:EE:02',
				'ip': None,
				'mask': None,
				'network': 'secondary',
				'options': 'dhcp',
			},
		],
		{'primary': 9000},
	)

	assert interfaces['eno1'] == {
		'match': {'macaddress': 'aa:bb:cc:dd:ee:01'},
		'set-name': 'eno1',
		'addresses': ['192.0.2.10/24'],
		'mtu': 9000,
	}
	assert interfaces['eno2']['dhcp4'] is True


def test_interface_config_rejects_unported_topologies_and_bad_addresses():
	with pytest.raises(ValueError, match='topology'):
		interface_config(
			[{'interface': 'bond0', 'options': ''}],
			{},
		)

	with pytest.raises(ValueError, match='netmask'):
		interface_config(
			[{'interface': 'eno1', 'ip': '192.0.2.10', 'options': ''}],
			{},
		)


def test_route_config_emits_default_and_static_routes():
	routes = route_config(
		[{
			'network': '198.51.100.0',
			'netmask': '255.255.255.0',
			'gateway': '192.0.2.254',
			'interface': 'eno2',
		}],
		[{
			'interface': 'eno1',
			'network': 'primary',
			'default': True,
		}],
		{'primary': '192.0.2.1'},
	)

	assert routes == {
		'eno1': {'routes': [{'to': 'default', 'via': '192.0.2.1'}]},
		'eno2': {
			'routes': [{
				'to': '198.51.100.0/24',
				'via': '192.0.2.254',
			}],
		},
	}

	document = yaml.safe_load(dump_netplan({
		'network': {
			'version': 2,
			'renderer': 'networkd',
			'ethernets': routes,
		},
	}))
	assert document['network']['ethernets'] == routes


@pytest.mark.parametrize(
	'component, expected',
	[
		('interface', '/etc/netplan/99-stacki.yaml'),
		('route', '/etc/netplan/98-stacki-routes.yaml'),
	],
)
def test_netplan_reports_restrict_file_permissions(monkeypatch, component, expected):
	commands = types.ModuleType('stack.commands')
	commands.Implementation = type('Implementation', (), {})
	monkeypatch.setitem(sys.modules, 'stack.commands', commands)
	monkeypatch.setattr(stack, 'commands', commands, raising=False)
	path = (
		Path(__file__).parents[2] / 'command/stack/commands/report/host'
		/ component / 'imp_ubuntu.py'
	)
	spec = importlib.util.spec_from_file_location(f'test_imp_ubuntu_{component}', path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	rows = {
		'list.host.interface': [{
			'interface': 'ens36', 'network': 'pxenet', 'ip': '192.0.2.10',
			'mask': '255.255.255.0', 'default': True, 'options': '',
		}],
		'list.network': [{'network': 'pxenet', 'mtu': None, 'gateway': '192.0.2.1'}],
		'list.host.route': [],
	}
	output = []
	owner = types.SimpleNamespace(
		interface=None,
		call=lambda name, *args: rows[name],
		addOutput=lambda host, text: output.append(text),
	)
	implementation = module.Implementation()
	implementation.owner = owner

	implementation.run(('backend',))

	assert f'<stack:file stack:name="{expected}" stack:perms="0600">' in output
