#!/opt/stack/bin/python3
#
# @copyright@
# Copyright (c) 2006 - 2019 Teradata
# All rights reserved. Stacki(r) v5.x stacki.com
# https://github.com/Teradata/stacki/blob/master/LICENSE.txt
# @copyright@

import os
import sys

import stack.api
from stack.ubuntu.autoinstall import meta_data, user_data
from stack.ubuntu.pxe import install_details


def respond(status, content_type, body):
	sys.stdout.write(f'Status: {status}\n')
	sys.stdout.write(f'Content-Type: {content_type}\n\n')
	sys.stdout.write(body)


path = os.environ.get('PATH_INFO')
if path not in ('/user-data', '/meta-data'):
	respond('404 Not Found', 'text/plain; charset=utf-8', 'Not found\n')
	sys.exit(0)

client_ip = os.environ.get('REMOTE_ADDR')
if not client_ip:
	respond('400 Bad Request', 'text/plain; charset=utf-8', 'Missing client address\n')
	sys.exit(0)

hosts = stack.api.Call('list host', [client_ip])
if len(hosts) != 1 or hosts[0].get('os') != 'ubuntu':
	respond('404 Not Found', 'text/plain; charset=utf-8', 'Unknown Ubuntu host\n')
	sys.exit(0)

host = hosts[0]['host']
attributes = {
	row['attr']: row['value']
	for row in stack.api.Call('list host attr', [host])
}

try:
	if path == '/user-data':
		details = install_details(attributes)
		body = user_data(
			host,
			attributes.get('ubuntu.username'),
			attributes.get('ubuntu.ssh_authorized_keys', ''),
			details['server'],
		)
	else:
		body = meta_data(host)
except ValueError as error:
	respond('400 Bad Request', 'text/plain; charset=utf-8', f'{error}\n')
	sys.exit(0)

respond('200 OK', 'text/plain; charset=utf-8', body)
