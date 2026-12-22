import importlib.util
import sys
import types
from pathlib import Path

import pytest


@pytest.mark.parametrize(
	'uid, username, supplied_user, expected_user',
	[
		(0, 'root', None, 'apache'),
		(33, 'www-data', None, 'apache'),
		(1000, 'alice', None, 'alice'),
		(33, 'www-data', 'nobody', 'nobody'),
	],
)
def test_database_connection_uses_apache_account_for_ubuntu_web_user(
	monkeypatch, uid, username, supplied_user, expected_user
):
	connections = []
	mysql = types.ModuleType('pymysql')
	mysql.OperationalError = type('OperationalError', (Exception,), {})
	mysql.connect = lambda **kwargs: connections.append(kwargs) or object()
	monkeypatch.setitem(sys.modules, 'pymysql', mysql)
	path = Path(__file__).parents[2] / 'command/stack/commands/__init__.py'
	spec = importlib.util.spec_from_file_location('test_stack_commands_database', path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	module.os = types.SimpleNamespace(geteuid=lambda: uid, path=types.SimpleNamespace(exists=lambda p: True))
	module.pwd = types.SimpleNamespace(getpwuid=lambda n: [username])

	assert module.get_mysql_connection(user=supplied_user, password='test') is not None
	assert connections[0]['user'] == expected_user
