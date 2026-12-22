#! /opt/stack/bin/python3
#
# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

import subprocess
import sys

import profile
import stack
import stack.api
from stack.ubuntu.profile import render_profile
from stack.ubuntu.pxe import install_details


class Profile(profile.ProfileBase):
	def pre(self, client):
		if client.port > 1023:
			print('Content-type: text/plain')
			print('Status: 401 Unauthorized\n')
			print('Ubuntu profile requests must use a privileged source port.')
			sys.exit(1)

	def main(self, client):
		hosts = stack.api.Call('list host', [client.addr])
		if len(hosts) != 1 or hosts[0].get('os') != 'ubuntu':
			print('Content-type: text/plain')
			print('Status: 404 Not Found\n')
			print('Unknown Ubuntu host.')
			return

		host = hosts[0]['host']
		attributes = {
			row['attr']: row['value']
			for row in stack.api.Call('list host attr', [host])
		}
		try:
			details = install_details(attributes)
			pallets = stack.api.Call('list pallet', [
				'stacki',
				f'version={stack.version}',
				f'release=ubuntu{details["version"]}',
				'arch=x86_64',
				'os=ubuntu',
			])
			if len(pallets) != 1:
				raise ValueError(
					'Expected one matching Ubuntu Stacki pallet; '
					f'found {len(pallets)}.'
				)
		except ValueError as error:
			print('Content-type: text/plain')
			print('Status: 500 Server Error\n')
			print(str(error))
			return

		result = subprocess.run(
			['/opt/stack/bin/stack', 'list', 'host', 'xml', host],
			stdout=subprocess.PIPE,
			stderr=subprocess.PIPE,
			text=True,
		)
		if result.returncode:
			print('Content-type: text/plain')
			print('Status: 500 Server Error')
			print('Retry-After: 60\n')
			print(result.stderr)
			return

		repo_report = subprocess.run(
			['/opt/stack/bin/stack', 'report', 'host', 'repo', host],
			stdout=subprocess.PIPE,
			stderr=subprocess.PIPE,
			text=True,
		)
		if repo_report.returncode:
			print('Content-type: text/plain')
			print('Status: 500 Server Error')
			print('Retry-After: 60\n')
			print(repo_report.stderr)
			return

		script = render_profile(result.stdout, repo_report.stdout)
		print('Content-type: text/x-shellscript')
		print(f'Content-length: {len(script.encode())}\n')
		print(script, end='')
