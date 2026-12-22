import importlib.util
import sys
import types
from pathlib import Path

import pytest
import stack
import stack.repo


@pytest.mark.parametrize(
	'kickstart_host, expected',
	[('192.0.2.1', '192.0.2.1'), (None, '198.51.100.1')],
)
def test_ubuntu_repository_uses_reachable_installer_address(monkeypatch, kickstart_host, expected):
	commands = types.ModuleType('stack.commands')
	commands.Implementation = type('Implementation', (), {})
	monkeypatch.setitem(sys.modules, 'stack.commands', commands)
	monkeypatch.setattr(stack, 'commands', commands, raising=False)
	path = (
		Path(__file__).parents[2] / 'command/stack/commands/report/host/repo/imp_ubuntu.py'
	)
	spec = importlib.util.spec_from_file_location('test_imp_ubuntu_repo', path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	attributes = {
		'os': 'ubuntu', 'box': 'default', 'Kickstart_PrivateAddress': '198.51.100.1'
	}
	if kickstart_host is not None:
		attributes['Kickstart_PrivateKickstartHost'] = kickstart_host
	pallet = types.SimpleNamespace(
		name='stacki', version='5.7.0', rel='ubuntu22.04', os='ubuntu', arch='x86_64'
	)
	output = []
	owner = types.SimpleNamespace(
		host_attrs={'backend': attributes},
		box_data={'default': {'pallets': [pallet], 'carts': [], 'repos': {}}},
		addOutput=lambda host, text: output.append(text),
	)
	implementation = module.Implementation()
	implementation.owner = owner

	implementation.run(('backend',))

	assert f'http://{expected}/install/pallets/stacki/' in '\n'.join(output)


def test_rewrite_repo_uses_bash_and_propagates_pipeline_errors(monkeypatch):
	calls = []
	monkeypatch.setattr(stack.repo, '_exec', lambda command, **kwargs: calls.append((command, kwargs)))

	stack.repo.rewrite_repofile()

	assert 'set -o pipefail' in calls[0][0]
	assert '/bin/bash' in calls[0][0]
	assert calls[0][1] == {'shell': True, 'executable': '/bin/bash', 'check': True}
