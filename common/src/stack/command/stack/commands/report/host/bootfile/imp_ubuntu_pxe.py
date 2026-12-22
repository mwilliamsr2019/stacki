# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

import stack.commands
from stack.exception import CommandError
from stack.ubuntu.pxe import install_details


class Implementation(stack.commands.Implementation):

	def run(self, args):
		h, _ = args
		host = h['host']
		boot_type = h['type']

		self.owner.addOutput(host, 'default stack')
		self.owner.addOutput(host, 'prompt 0')
		self.owner.addOutput(host, 'label stack')

		if boot_type == 'install':
			try:
				details = install_details(h['attrs'])
			except ValueError as error:
				raise CommandError(self.owner, str(error))

			arguments = (
				f'ip=dhcp url={details["iso"]} autoinstall '
				f'ds=nocloud-net;s={details["nocloud"]} '
				f'initrd={details["initrd"]} ---'
			)
			self.owner.addOutput(host, f'\tkernel {details["kernel"]}')
			self.owner.addOutput(host, f'\tappend {arguments}')
			self.owner.addOutput(host, '\tipappend 2')
			return

		kernel = h['kernel']
		ramdisk = h['ramdisk']
		arguments = h['args']
		if kernel:
			if kernel.startswith('vmlinuz'):
				self.owner.addOutput(host, f'\tkernel {kernel}')
			else:
				self.owner.addOutput(host, f'\t{kernel}')
		if ramdisk:
			arguments = f'{arguments} initrd={ramdisk}'.strip()
		if arguments:
			self.owner.addOutput(host, f'\tappend {arguments}')
