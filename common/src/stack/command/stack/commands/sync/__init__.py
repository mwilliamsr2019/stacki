# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@
#
# @rocks@
# Copyright (c) 2000 - 2010 The Regents of the University of California
# All rights reserved. Rocks(r) v5.4 www.rocksclusters.org
# https://github.com/Teradata/stacki/blob/master/LICENSE-ROCKS.txt
# @rocks@


import subprocess
import stack.commands
from stack.exception import CommandError


class command(stack.commands.Command):
	def report(self, cmd, args=[]):
		"""
		For report commands that output XML, this method runs the command
		and processes the XML to create system files.
		"""

		if self.os == 'ubuntu':
			xml = ''.join('%s\n' % row['col-1'] for row in self.call(cmd, args))
			result = subprocess.run(
				['/opt/stack/bin/stack', 'report', 'script'],
				input=xml, capture_output=True, text=True
			)
			if result.returncode or not result.stdout.strip():
				raise CommandError(self, 'Failed to generate report script: %s' % result.stderr.strip())
			result = subprocess.run(
				['/bin/bash'], input=result.stdout, capture_output=True, text=True
			)
			if result.returncode:
				raise CommandError(self, 'Failed to apply report script: %s' % result.stderr.strip())
			return

		p = subprocess.Popen(['/opt/stack/bin/stack', 'report', 'script'],
				     stdin=subprocess.PIPE,
				     stdout=subprocess.PIPE,
				     stderr=subprocess.PIPE)

		for row in self.call(cmd, args):
			line = '%s\n' % row['col-1']
			p.stdin.write(line.encode())
		o, e = p.communicate('')

		psh = subprocess.Popen(['/bin/sh'],
				       stdin=subprocess.PIPE,
				       stdout=subprocess.PIPE,
				       stderr=subprocess.PIPE)
		out, err = psh.communicate(o)



