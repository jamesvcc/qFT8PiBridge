# =============================================================================
#  qFT8PiBridge
#  Raspberry Pi Appliance for qFT8 Bridge
# =============================================================================
#
#  Copyright (C) 2026 James Currie-Cathey (G5JCC)
#
#  SPDX-License-Identifier: GPL-3.0-or-later
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
#  See the LICENSE file for the full licence terms.
#
#  Project:     https://github.com/jamesvcc/qFT8PiBridge
#  Author:      James Currie-Cathey (G5JCC)
#  Maintainer:  James Currie-Cathey (G5JCC)
#
#  Purpose:     Validate the release job graph and permission boundaries.
#
# =============================================================================

"""Inspect CI semantics separately from the runtime's standard library tests."""
from pathlib import Path
import re
import yaml
from governance import require

workflows = Path(__file__).resolve().parents[1]/'.github/workflows'
for path in workflows.glob('*.yml'):
    doc = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
    for event in ('push', 'pull_request'):
        require(doc['on'][event]['branches'] == ['main', 'beta'], 'Validate both branches')
    require(doc['permissions']=={'contents':'read'},path)
    require('pull_request_target' not in doc['on'],path)
    for job,rule in doc['jobs'].items():
        require(rule.get('continue-on-error','false')=='false',job)
        if 'write' in rule.get('permissions',{}).values():
            require(path.name=='manual.yml' and job in ('deploy','prerelease'),job)
        for step in rule.get('steps',[]):
            if 'uses' in step:
                require(re.fullmatch(r'actions/[a-z-]+@[0-9a-f]{40}',step['uses']),step['uses'])
            require(step.get('continue-on-error','false')=='false',step['name'] if 'name' in step else job)

jobs = yaml.load((workflows/'manual.yml').read_text(),Loader=yaml.BaseLoader)['jobs']
steps = jobs['manual']['steps']
upload = next(i for i, step in enumerate(steps)
              if step.get('uses', '').startswith('actions/upload-pages-artifact@'))
require(any('tests/governance.py --qualify' in step.get('run', '') and
            step.get('if') == steps[upload]['if'] for step in steps[:upload]),
        'Stable evidence must precede Pages staging')
release = jobs['prerelease']
guard = jobs['qualification']
require(set(release['needs'])=={'manual','deploy','qualification'},'Release dependencies')
require(set(guard['needs'])=={'manual','deploy'} and 'write' not in guard['permissions'].values(),
        'Qualification must precede write access')
# Exact grouping matters: the skipped deployment exception is confined to
# Beta; successful Main deployment and successful manual/qualification remain mandatory.
channel_gate = ("always() && !cancelled() && github.actor == 'jamesvcc' && "
                "github.triggering_actor == 'jamesvcc' && github.event_name == 'workflow_dispatch' && "
                "inputs.publish_tag != '' && needs.manual.result == 'success' && "
                "((github.ref == 'refs/heads/main' && needs.deploy.result == 'success') || "
                "(github.ref == 'refs/heads/beta' && needs.deploy.result == 'skipped'))")
require(guard['if'] == channel_gate, 'Owner-only channel qualification and deployment boundary')
require(release['if'] == channel_gate + " && needs.qualification.result == 'success'",
        'Publication requires exact successful qualification')
require(jobs['deploy']['if'] == "github.ref == 'refs/heads/main' && github.event_name != 'pull_request'",
        'Pages must remain Main only')
for job in (release, guard):
    script = '\n'.join(step.get('run', '') for step in job['steps'])
    require('if [[ "$GITHUB_REF_NAME" == beta ]]; then' in script and
            '[[ "$TAG" =~ ^v[0-9]+\\.[0-9]+\\.[0-9]+-(beta|rc)\\.[0-9]+$ ]]' in script and
            '/commits/$GITHUB_REF_NAME' in script,
            'Beta requires an exact prerelease tag and current branch head')
require(release['permissions']=={'actions':'read','contents':'write'},'Minimise release authority')
commands = '\n'.join(step.get('run','') for step in release['steps'])
require(commands.index('sha256sum -c') < commands.index('gh release create') and
        commands.index('$(cat REVISION)') < commands.index('gh release create') and
        '--target "$GITHUB_SHA"' in commands,'Release must use the verified revision')
require(commands.index('sha256sum -c') < commands.index('.parents | length') <
        commands.index('git/tags" -f tag=') < commands.index('git/refs" -f ref=') <
        commands.index('git/tags/$object') < commands.index('gh release create "$TAG" --verify-tag'),
        'First release requires a parentless commit and verified annotated tag')
require('--prerelease --latest=false' in commands, 'Field releases must stay off Latest')
require(guard['permissions'].get('issues') == 'read', 'Read-only issue inventory')
require(any('--open-bugs' in step.get('run','') and '--paginate --slurp' in step['run']
            and 'state=open&labels=bug' in step['run'] for step in guard['steps']),
        'Check every page of open bugs before publication')
require(any('--publish-tag "$TAG"' in step.get('run','') and '--checks' in step['run']
            and step['env']['TAG'] == '${{ inputs.publish_tag }}'
            for step in guard['steps']),'Require both release checks')
print('Workflow dependencies, action pins and publication boundaries verified')
