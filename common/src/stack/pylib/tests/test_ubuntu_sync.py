import importlib.util
import subprocess
import sys
import types
from pathlib import Path

import pytest
import stack

from stack.exception import CommandError


def load_sync_modules(monkeypatch):
	commands = types.ModuleType('stack.commands')
	commands.Command = object
	monkeypatch.setitem(sys.modules, 'stack.commands', commands)
	monkeypatch.setattr(stack, 'commands', commands, raising=False)
	root = Path(__file__).parents[2] / 'command' / 'stack' / 'commands'

	def load(name, path):
		spec = importlib.util.spec_from_file_location(name, path)
		module = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(module)
		return module

	sync = load('test_sync', root / 'sync' / '__init__.py')
	commands.sync = sync
	dhcp = load('test_sync_dhcpd', root / 'sync' / 'dhcpd' / '__init__.py')
	return sync, dhcp


@pytest.mark.parametrize('script, succeeds', [
	('function apply_report { :; }\napply_report\n', True),
	('function apply_report { return 1; }\napply_report\n', False),
])
def test_ubuntu_sync_reports_run_in_bash_and_surface_failures(monkeypatch, script, succeeds):
	sync, _ = load_sync_modules(monkeypatch)
	real_run = subprocess.run
	calls = []

	def run(args, **kwargs):
		calls.append(args)
		if args[0] == '/opt/stack/bin/stack':
			return subprocess.CompletedProcess(args, 0, stdout=script, stderr='')
		return real_run(args, **kwargs)

	monkeypatch.setattr(sync.subprocess, 'run', run)
	command = sync.command()
	command.os = 'ubuntu'
	command.call = lambda *args: [{'col-1': '<stack:file />'}]
	if succeeds:
		command.report('report.dhcpd')
	else:
		with pytest.raises(CommandError, match='Failed to apply report script'):
			command.report('report.dhcpd')
	assert calls[-1] == ['/bin/bash']


def test_ubuntu_sync_dhcp_restarts_isc_service(monkeypatch):
	_, dhcp = load_sync_modules(monkeypatch)
	calls = []
	monkeypatch.setattr(dhcp.subprocess, 'run', lambda args, **kwargs: calls.append((args, kwargs)))
	command = dhcp.Command()
	command.os = 'ubuntu'
	command.notify = lambda message: None
	command.report = lambda name: calls.append(name)

	command.run({}, [])

	assert calls == [
		'report.dhcpd',
		(['/usr/bin/systemctl', 'restart', 'isc-dhcp-server'], {'check': True}),
	]
