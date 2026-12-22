import importlib.util
import sys
import types
from pathlib import Path

import pytest
import stack


def load_dhcp(monkeypatch):
	commands = types.ModuleType('stack.commands')
	commands.report = types.SimpleNamespace(command=type('Report', (), {}))
	commands.Warn = lambda message: None
	monkeypatch.setitem(sys.modules, 'stack.commands', commands)
	monkeypatch.setattr(stack, 'commands', commands, raising=False)
	processors = types.ModuleType('stack.argument_processors.host')
	processors.HostArgProcessor = type('HostArgProcessor', (), {})
	monkeypatch.setitem(sys.modules, 'stack.argument_processors.host', processors)
	path = Path(__file__).parents[2] / 'command/stack/commands/report/dhcpd/__init__.py'
	spec = importlib.util.spec_from_file_location('test_report_dhcpd', path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def render_dhcp(monkeypatch, dns, os='ubuntu'):
	module = load_dhcp(monkeypatch)

	class Database:
		def getHostname(self):
			return 'frontend'

		def select(self, query, params):
			if 's.name, n.ip' in query:
				return [('pxenet', '192.0.2.1')]
			if 's.name, s.address' in query:
				return [('pxenet', '192.0.2.0', '255.255.255.0',
					'192.0.2.1', 'example.test', 'ens1')]
			if 's.name from subnets' in query:
				return [('pxenet',)]
			raise AssertionError(query)

	command = module.Command()
	command.db = Database()
	command.os = 'ubuntu'
	command.str2bool = lambda value: value is True
	attrs = {
		'os': os,
		'Kickstart_PrivateDNSServers': dns,
		'kickstartable': True,
		'aws': False,
	}
	command.getHostAttr = lambda host, attr: attrs[attr]
	command.call = lambda name: {
		'list.host': [{'host': 'backend'}],
		'list.host.interface': [{
			'host': 'backend', 'mac': '00:11:22:33:44:55',
			'ip': '192.0.2.10', 'interface': 'ens1', 'channel': None,
		}],
	}[name]
	output = []
	command.addOutput = lambda host, line: output.append(line)
	command.writeDhcpDotConf()
	return '\n'.join(output)


def test_ubuntu_host_dhcp_advertises_configured_dns(monkeypatch):
	output = render_dhcp(monkeypatch, ' 192.0.2.53, 198.51.100.53 ')
	assert 'option domain-name-servers\t192.0.2.53, 198.51.100.53;' in output


def test_dhcp_does_not_add_dns_without_configuration_or_for_other_os(monkeypatch):
	assert 'option domain-name-servers' not in render_dhcp(monkeypatch, None)
	assert 'option domain-name-servers' not in render_dhcp(monkeypatch, '192.0.2.53', 'redhat')


@pytest.mark.parametrize('dns', ['bad-value', '192.0.2.53,', '::1'])
def test_ubuntu_host_dhcp_rejects_invalid_dns(monkeypatch, dns):
	with pytest.raises(ValueError, match='Invalid Kickstart_PrivateDNSServers'):
		render_dhcp(monkeypatch, dns)
