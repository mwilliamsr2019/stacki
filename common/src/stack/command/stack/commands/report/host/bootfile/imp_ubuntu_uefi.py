# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt

import stack.commands
from stack.exception import CommandError
from stack.ubuntu.pxe import install_details


class Implementation(stack.commands.Implementation):

	def run(self, args):
		h, _ = args
		host = h['host']

		if h['type'] != 'install':
			self.owner.addOutput(host, 'set timeout=5')
			self.owner.addOutput(host, 'menuentry "Boot Ubuntu from local disk" {')
			self.owner.addOutput(
				host,
				'\tsearch --no-floppy --file --set=root /EFI/ubuntu/shimx64.efi'
			)
			self.owner.addOutput(host, '\tchainloader /EFI/ubuntu/shimx64.efi')
			self.owner.addOutput(host, '\tboot')
			self.owner.addOutput(host, '}')
			return

		try:
			details = install_details(h['attrs'])
		except ValueError as error:
			raise CommandError(self.owner, str(error))

		self.owner.addOutput(host, 'set timeout=5')
		self.owner.addOutput(
			host,
			f'menuentry "Install Ubuntu {details["version"]}" {{'
		)
		self.owner.addOutput(
			host,
			f'\tlinux /{details["kernel"]} ip=dhcp url={details["iso"]} '
			f'autoinstall ds=nocloud-net\\;s={details["nocloud"]} ---'
		)
		self.owner.addOutput(host, f'\tinitrd /{details["initrd"]}')
		self.owner.addOutput(host, '}')
