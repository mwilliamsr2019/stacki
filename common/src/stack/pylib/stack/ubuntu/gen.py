import stack.gen


class UbuntuMainTraversor(stack.gen.MainTraversor):
	def shellPackages(self, enabled, disabled):
		commands = ['set -e']
		if enabled:
			enabled = sorted(package.lower() for package in enabled)
			commands.append('apt-get update')
			commands.append(
				'DEBIAN_FRONTEND=noninteractive apt-get install -y '
				'--no-install-recommends %s' % ' '.join(enabled))
		if disabled:
			disabled = sorted(package.lower() for package in disabled)
			commands.append(
				'DEBIAN_FRONTEND=noninteractive apt-get purge -y %s' %
				' '.join(disabled))
		return '\n'.join(commands)


class Generator(stack.gen.Generator):
	def __init__(self):
		super().__init__()
		self.setOS('ubuntu')
		self.setArch('x86_64')

	def traversors(self):
		if self.getProfileType() == 'ansible':
			return [stack.gen.AnsibleProfileTraversor(self)]
		return [UbuntuMainTraversor(self)]
