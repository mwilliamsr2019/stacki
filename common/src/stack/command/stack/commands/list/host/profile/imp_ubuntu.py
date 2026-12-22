import stack.commands
import stack.ubuntu.gen


class Implementation(stack.commands.list.host.profile.implementation):
	def generator(self):
		return stack.ubuntu.gen.Generator()
