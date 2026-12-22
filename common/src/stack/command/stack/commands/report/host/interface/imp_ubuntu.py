# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

import re

import stack.commands
from stack.exception import CommandError
from stack.ubuntu.network import dump_netplan, interface_config


class Implementation(stack.commands.Implementation):

	def run(self, args):
		host = args[0]
		rows = self.owner.call(
			'list.host.interface', [host, 'expanded=true']
		)
		for row in rows:
			if row.get('interface') == 'ipmi':
				self.owner.writeIPMI(
					host,
					row.get('ip'),
					row.get('channel'),
					row.get('mask'),
					row.get('gateway'),
					row.get('vlan'),
				)

		networks = self.owner.call('list.network')
		mtu_by_network = {
			row['network']: row['mtu']
			for row in networks
		}
		try:
			ethernets = interface_config(
				rows, mtu_by_network, self.owner.interface
			)
		except ValueError as error:
			raise CommandError(self.owner, str(error))

		if not ethernets:
			raise CommandError(
				self.owner,
				f'No supported Stacki network interfaces are defined for {host}.'
			)

		data = {
			'network': {
				'version': 2,
				'renderer': 'networkd',
				'ethernets': ethernets,
			}
		}
		content = dump_netplan(data)
		filename = '/etc/netplan/99-stacki.yaml'
		if self.owner.interface:
			if not re.fullmatch(r'[A-Za-z0-9_.-]+', self.owner.interface):
				raise CommandError(
					self.owner,
					f'Invalid Ubuntu interface name {self.owner.interface!r}.'
				)
			filename = f'/etc/netplan/99-stacki-{self.owner.interface}.yaml'

		self.owner.addOutput(host, f'<stack:file stack:name="{filename}" stack:perms="0600">')
		self.owner.addOutput(host, '# AUTHENTIC STACKI')
		self.owner.addOutput(host, content)
		self.owner.addOutput(host, '</stack:file>')
