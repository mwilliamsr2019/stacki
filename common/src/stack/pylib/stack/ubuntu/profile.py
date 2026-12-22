import xml.etree.ElementTree as ElementTree

import stack.ubuntu.gen


def _render_main(xml):
	generator = stack.ubuntu.gen.Generator()
	generator.setProfileType('bash')
	generator.parse(xml)

	chapter_xml = '\n'.join([
		'<chapter name="main">',
		*generator.generate('main'),
		'</chapter>',
	])
	root = ElementTree.fromstring(chapter_xml)
	profile = [
		element.text.strip()
		for element in root.iter()
		if element.text and element.text.strip()
	]
	return profile


def render_profile(profile_xml, repository_xml):
	if not repository_xml.strip():
		raise ValueError('Ubuntu repository report is empty.')

	repository_profile = (
		'<stack:profile xmlns:stack="http://www.stacki.com" stack:attrs="{}">\n'
		'<stack:script stack:stage="install-post">\n'
		f'{repository_xml}\n'
		'</stack:script>\n'
		'</stack:profile>\n'
	)
	repository_script = _render_main(repository_profile)
	profile = _render_main(profile_xml)
	return '\n'.join([
		'#!/bin/bash',
		'set -e',
		*repository_script,
		'apt-get update',
		*profile,
		'',
	])
