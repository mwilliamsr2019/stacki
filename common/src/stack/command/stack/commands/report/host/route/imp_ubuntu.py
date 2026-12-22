# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

import stack.commands
from stack.exception import CommandError
from stack.ubuntu.network import dump_netplan, route_config


class Implementation(stack.commands.Implementation):

	def run(self, args):
		host = args[0]
		interfaces = self.owner.call(
			'list.host.interface', [host, 'expanded=true']
		)
		networks = self.owner.call('list.network')
		network_gateways = {
			row['network']: row.get('gateway')
			for row in networks
		}
		routes = self.owner.call('list.host.route', [host])
		try:
			ethernets = route_config(routes, interfaces, network_gateways)
		except ValueError as error:
			raise CommandError(self.owner, str(error))

		data = {
			'network': {
				'version': 2,
				'renderer': 'networkd',
				'ethernets': ethernets,
			}
		}
		self.owner.addOutput(
			host,
			'<stack:file stack:name="/etc/netplan/98-stacki-routes.yaml" stack:perms="0600">'
		)
		self.owner.addOutput(host, '# AUTHENTIC STACKI')
		self.owner.addOutput(host, dump_netplan(data))
		self.owner.addOutput(host, '</stack:file>')
