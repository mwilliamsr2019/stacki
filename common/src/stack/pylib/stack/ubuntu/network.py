import ipaddress
import shlex

import yaml


def _truthy(value):
	return value is True or str(value).lower() in {'true', 'yes', '1'}


def interface_config(rows, mtu_by_network, selected_interface=None):
	ethernets = {}

	for row in rows:
		interface = row.get('interface')
		options = shlex.split(row.get('options') or '')
		if not interface or 'noreport' in options or 'onboot=no' in options:
			continue
		if selected_interface and interface != selected_interface:
			continue
		if (
			':' in interface
			or interface.startswith('vlan')
			or row.get('vlan') not in (None, '', 0, '0')
			or row.get('channel')
			or interface.startswith('bond')
			or 'bridge' in options
			or any(option.startswith('bonding-opts=') for option in options)
		):
			raise ValueError(
				f'Ubuntu netplan does not yet support the Stacki interface '
				f'topology for {interface}.'
			)
		if interface == 'ipmi':
			continue
		if interface in ethernets:
			raise ValueError(f'Stacki defines interface {interface} more than once.')

		config = {}
		mac = row.get('mac')
		if mac:
			config['match'] = {'macaddress': mac.lower()}
			config['set-name'] = interface

		if 'dhcp' in options:
			config['dhcp4'] = True
		elif row.get('ip'):
			netmask = row.get('mask')
			if not netmask:
				raise ValueError(f'Stacki interface {interface} has no netmask.')
			try:
				address = ipaddress.ip_interface(f'{row["ip"]}/{netmask}')
			except ValueError as error:
				raise ValueError(
					f'Stacki interface {interface} has an invalid IPv4 address or netmask.'
				) from error
			if address.version != 4:
				raise ValueError(f'Stacki interface {interface} must use IPv4.')
			config['addresses'] = [str(address)]
		else:
			config['optional'] = True

		network = row.get('network')
		mtu = mtu_by_network.get(network)
		if mtu:
			config['mtu'] = int(mtu)
		ethernets[interface] = config

	return ethernets


def route_config(routes, interfaces, network_gateways):
	default_interface = next(
		(
			row.get('interface', '').split(':')[0]
			for row in interfaces
			if _truthy(row.get('default')) and row.get('interface')
		),
		None,
	)
	output = {}

	def add_route(interface, destination, gateway):
		if not interface:
			raise ValueError(
				f'No interface is available for route to {destination}.'
			)
		entry = {'to': destination}
		if gateway:
			try:
				entry['via'] = str(ipaddress.IPv4Address(gateway))
			except ipaddress.AddressValueError as error:
				raise ValueError(
					f'Route to {destination} has an invalid gateway.'
				) from error
		else:
			entry['scope'] = 'link'
		output.setdefault(interface, {}).setdefault('routes', []).append(entry)

	for row in interfaces:
		if not _truthy(row.get('default')) or not row.get('interface'):
			continue
		gateway = network_gateways.get(row.get('network'))
		if gateway:
			add_route(row['interface'].split(':')[0], 'default', gateway)

	for route in routes:
		network = route.get('network')
		netmask = route.get('netmask')
		if not network or network == '0.0.0.0':
			continue
		try:
			destination = str(ipaddress.ip_network(
				f'{network}/{netmask}', strict=False
			))
		except ValueError as error:
			raise ValueError(f'Stacki has an invalid route to {network}.') from error
		interface = route.get('interface') or default_interface
		add_route(interface, destination, route.get('gateway'))

	return output


def dump_netplan(data):
	return yaml.safe_dump(data, sort_keys=False, default_flow_style=False).rstrip()
