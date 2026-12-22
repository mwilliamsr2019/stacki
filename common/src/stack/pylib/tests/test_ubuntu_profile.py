from stack.ubuntu.profile import render_profile


def test_render_profile_bootstraps_stack_repository_and_generated_profile():
	profile_xml = """\
<stack:profile xmlns:stack="urn:stack" stack:attrs="{'os': 'ubuntu', 'os.version': '22.04'}">
  <stack:package>curl</stack:package>
  <stack:script stack:stage="install-post">touch /var/lib/stacki-profile-applied</stack:script>
</stack:profile>
"""

	repository_xml = """\
<stack:file stack:name="/etc/apt/sources.list.d/stacki.list">
# AUTHENTIC STACKI
deb [trusted=yes] http://192.0.2.1/install/pallets/stacki/5.7.0/ubuntu22.04/ubuntu/x86_64/DEBS ./
</stack:file>
"""
	script = render_profile(profile_xml, repository_xml)

	assert 'deb [trusted=yes]' in script
	assert '/etc/apt/sources.list.d/stacki.list' in script
	assert 'apt-get update' in script
	assert script.index('/etc/apt/sources.list.d/stacki.list') < script.index('apt-get update')
	assert 'apt-get install -y --no-install-recommends curl' in script
	assert 'touch /var/lib/stacki-profile-applied' in script
