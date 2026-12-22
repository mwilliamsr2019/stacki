# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

import os
from urllib.parse import urlsplit

import jinja2
import stack.commands
from stack.exception import CommandError


class Implementation(stack.commands.Implementation):

	def _source(self, url, *, trusted, debs=False):
		url = url.strip()
		if not url or any(character.isspace() for character in url):
			raise CommandError(self.owner, f'Invalid Ubuntu repository URL: {url!r}.')

		parsed = urlsplit(url)
		if parsed.scheme not in {'file', 'ftp', 'http', 'https'}:
			raise CommandError(self.owner, f'Unsupported Ubuntu repository URL: {url!r}.')
		if parsed.scheme in {'ftp', 'http', 'https'} and not parsed.netloc:
			raise CommandError(self.owner, f'Invalid Ubuntu repository URL: {url!r}.')

		trusted_option = ' [trusted=yes]' if trusted else ''
		if debs:
			url = f'{url.rstrip("/")}/DEBS'
		return f'deb{trusted_option} {url.rstrip("/")} ./'

	def run(self, args):
		host = args[0]
		osname = self.owner.host_attrs[host]['os']
		if osname != 'ubuntu':
			raise CommandError(self.owner, f'Ubuntu repo generator received OS {osname}.')

		box = self.owner.host_attrs[host]['box']
		attributes = self.owner.host_attrs[host]
		sources = []
		seen = set()

		def append(url, *, trusted, debs=False):
			rendered = jinja2.Template(url).render(**attributes)
			source = self._source(rendered, trusted=trusted, debs=debs)
			if source not in seen:
				seen.add(source)
				sources.append(source)

		repo_base = (
			'http://{{ Kickstart_PrivateKickstartHost | '
			'default(Kickstart_PrivateAddress, true) }}/install'
		)
		for pallet in self.owner.box_data[box]['pallets']:
			url = (
				f'{repo_base}/pallets/{pallet.name}/{pallet.version}/'
				f'{pallet.rel}/{pallet.os}/{pallet.arch}'
			)
			append(url, trusted=True, debs=True)

		for cart, _ in self.owner.box_data[box]['carts']:
			if os.path.isdir(f'/export/stack/carts/{cart}/DEBS'):
				append(f'{repo_base}/carts/{cart}', trusted=True, debs=True)

		for repo in self.owner.box_data[box]['repos'].values():
			if repo.get('os') and repo['os'] != 'ubuntu':
				continue
			if repo.get('type') and repo['type'] not in {'apt', 'deb'}:
				raise CommandError(
					self.owner,
					f'Repository {repo["name"]} has unsupported type {repo["type"]}.'
				)
			if repo.get('is_mirrorlist'):
				raise CommandError(
					self.owner,
					f'Ubuntu mirrorlist repository {repo["name"]} is not supported.'
				)
			if repo.get('gpgkey'):
				raise CommandError(
					self.owner,
					f'Ubuntu repository {repo["name"]} requires explicit apt key setup.'
				)
			trusted = str(repo.get('gpgcheck', '1')).lower() in {'0', 'false', 'no'}
			append(repo['url'], trusted=trusted)

		self.owner.addOutput(
			host, '<stack:file stack:name="/etc/apt/sources.list.d/stacki.list">'
		)
		self.owner.addOutput(host, '# AUTHENTIC STACKI')
		for source in sources:
			self.owner.addOutput(host, source)
		self.owner.addOutput(
			host, '</stack:file>'
		)
