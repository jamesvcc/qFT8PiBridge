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
#  Purpose:     Check project controls and candidate evidence.
#
# =============================================================================

"""Read-only repository checks. No radio, hardware, network or publication access."""
import argparse
import ast
import hashlib
import json
import re
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDARD = '79751cc03984c0c21b3a15155fc3eeaf3cdeff2fce86bacd2730698fdef53562'
GATES = {'rf_safety', 'security', 'dependencies', 'recovery', 'performance',
         'accessibility', 'documentation', 'hardware', 'independent_review'}
CHECKS = {'Validate repository', 'Build PDF and EPUB', 'Analyze (python)',
          'Analyze (actions)', 'Analyze (javascript-typescript)'}
HARDWARE = {'Zero 2 W', 'Pi 5'}
VERSION = (ROOT/'VERSION').read_text().strip()
RECORD = f'docs/qualification/{VERSION}.json'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def candidate():
    # Include modes, paths and blob IDs. Exclude only the self-referential record.
    entries = git('ls-tree','-rz','HEAD').split(b'\0')
    payload = b'\0'.join(row for row in entries if row.partition(b'\t')[2] != RECORD.encode())
    return hashlib.sha256(payload).hexdigest()


def meaningful(value):
    return (isinstance(value, str) and len(value.strip()) >= 24
            and not re.search(r'\b(TODO|TBD|placeholder|pending)\b', value, re.I))


def qualification(record, expected, reports):
    require(record.get('version') == VERSION and record.get('candidate') == expected,
            'Qualification does not match this candidate')
    if record.get('decision') == 'owner-acceptance':
        require(VERSION == '1.0.0' and set(record) == {
            'version', 'candidate', 'decision', 'date', 'evidence'
        } and record['date'] == '2026-12-17' and
            record['evidence'] == 'docs/qualification/OWNER.md' and
            meaningful(reports.get(record['evidence'])), 'Invalid owner record')
        # Inspect the raw object because shallow clones can hide actual parents.
        header, _, message = git('cat-file', 'commit', 'HEAD').partition(b'\n\n')
        require(not any(line.startswith(b'parent ') for line in header.splitlines()) and
                message.strip() == b'Initial release of qFT8PiBridge v1.0.0',
                'Owner acceptance applies only to the initial root')
        print('Owner acceptance for 1.0.0 only. No independent hardware claim.')
        return
    if record.get('decision') == 'owner-attestation-v1.1.0':
        # Owner's explicit one-release exception to documentary evidence, not
        # measured hardware qualification or an independent review.
        require(VERSION == '1.1.0' and set(record) == {
            'version', 'candidate', 'decision', 'date', 'evidence'
        } and record['date'] == '2026-12-26' and
            record['evidence'] == 'docs/qualification/OWNER-1.1.0.md' and
            meaningful(reports.get(record['evidence'])), 'Invalid 1.1.0 owner attestation')
        print('Owner-attested acceptance for 1.1.0 only. Detailed qualification records '
              'not supplied; no independently verified physical or reviewer claim.')
        return
    reviewer = record.get('reviewer')
    require(isinstance(reviewer, str) and len(reviewer.strip()) >= 3
            and reviewer.strip().casefold() not in {'jamesvcc','g5jcc','tbd','none','todo'},
            'Identify the independent reviewer')
    gates = record.get('gates', {})
    require(set(gates) == GATES, 'Missing or unexpected qualification gates')
    for key, gate in gates.items():
        require(gate.get('status') == 'PASS' and meaningful(gate.get('result')), key)
        path = gate.get('evidence')
        require(path in reports and meaningful(reports[path]), 'Missing tracked report for '+key)
        require(key in reports[path], 'Report must identify its gate: '+key)
        if key == 'hardware':
            systems = gate.get('systems', [])
            require(HARDWARE <= {s['board'] for s in systems}, 'Both reference boards required')
            for system in systems:
                for name in ('os','board','radio','firmware','client','cable','power','display','network'):
                    require(isinstance(system.get(name), str) and system[name].strip(), name)
                require(date.fromisoformat(system['date']) <= date.today(), 'Future hardware date')
                require(meaningful(system.get('measurements')) and system.get('status') == 'PASS',
                        'Missing station measurements')


def successful_checks(data, sha):
    # A partial API response cannot prove every latest run passed.
    runs = data['check_runs']
    require(len(runs) == data['total_count'], 'Incomplete check result')
    for name in CHECKS:
        matching = [x for x in runs if x['name'] == name and x['app']['id'] == 15368]
        require(matching and all(x['head_sha'] == sha and x['conclusion'] == 'success'
                                 for x in matching), 'Missing or unsuccessful check: '+name)


def impact(base):
    require(re.fullmatch('[0-9a-f]{40}', base), 'Expected base revision')
    changed = set(git('diff','--no-renames','--name-only','-z',base,'HEAD').decode().split('\0'))
    def touches(*paths):
        return any(name.startswith(paths) for name in changed)
    policy = touches('AGENTS.md','PROJECT_STANDARD.md','docs/standards/', '.github/workflows/',
                     '.github/main.ruleset.json','tests/governance.py')
    if policy or touches('terminal/', 'src/', 'scripts/', 'systemd/', 'web/', 'assets/', 'install.sh', 'VERSION',
                         'docs/display/', 'docs/power/', 'docs/architecture/'):
        diff = git('diff','--unified=0',base,'HEAD','--','docs/author/IMPACT.md').decode()
        notes = ' '.join(line[1:] for line in diff.splitlines() if line.startswith('+') and not line.startswith('+++'))
        require(meaningful(notes), 'Explain operator impact or justified exclusions in IMPACT.md')
    if policy:
        decision = git('diff','--unified=0',base,'HEAD','--','docs/architecture/DECISIONS.md').decode()
        require(any(line.startswith('+') and meaningful(line[1:]) for line in decision.splitlines()
                    if not line.startswith('+++')), 'Record governance decision')
    if touches('web/', 'assets/brand/'):
        require(touches('docs/manual/view-', 'docs/author/views.json') or
                'illustrations unchanged because' in notes.lower(),
                'Recapture the console or explicitly explain why illustrations are unchanged')
    if touches('VERSION'):
        require({'CHANGELOG.md','docs/author/chapters.html','docs/author/cover.svg',
                 'docs/author/ACCEPTANCE.md'} <= changed, 'Review the edition and release history')


def matrix():
    rows = [line.strip('|').split('|') for line in
            (ROOT/'docs/standards/COMPLIANCE.md').read_text().splitlines()
            if re.match(r'^\| \d',line)]
    ids = set()
    counts = Counter()
    for row in rows:
        key, requirement, component, status, evidence, control, gap, action, priority = map(str.strip,row)
        require(key not in ids and re.fullmatch(r'\d+\.\d+',key),key)
        ids.add(key)
        require(status in {'Compliant','Partially compliant','Non-compliant',
                           'Not verified','Not applicable'}, key)
        require((ROOT/evidence).is_file() and priority in {'P0','P1','P2'}, key)
        require(all(len(field)>3 for field in (requirement,component,control,gap,action)),key)
        counts[status] += 1
    require({int(k.split('.')[0]) for k in ids} == set(range(1,16)), 'Missing standard section')
    print('Baseline', dict(counts))


HANDBOOK_BASE = '5a5c0a79139c655b41bbb5c45ab3b7da2e0cf436'


def handbook_paths(names):
    allowed = {
        'AGENTS.md', 'CONTRIBUTING.md', 'README.md', 'docs/INSTALLATION.md',
        'docs/UPDATES.md', 'docs/architecture/DECISIONS.md',
        'docs/standards/COMPLIANCE.md', 'docs/standards/ENGINEERING.md',
        'docs/standards/RELEASE.md', 'tests/test_repository.py', 'tests/workflows.py',
        'tests/test_governance.py', 'tests/browser_manual.py', 'tests/governance.py',
        '.github/workflows/ci.yml', '.github/workflows/manual.yml',
    }
    for name in names:
        require(name in allowed or name.startswith(('docs/author/', 'docs/manual/')),
                'Outside the 1.0.0 documentation update: ' + name)


def handbook():
    # Validate the actual original qualification in a clean worktree. Never grant
    # publication authority to a descendant or change the tagged release record.
    import tempfile
    require(VERSION == '1.0.0', 'Only the published 1.0.0 manual can be corrected')
    git('merge-base', '--is-ancestor', HANDBOOK_BASE, 'HEAD')
    handbook_paths(git('diff', '--no-renames', '--name-only', '-z',
                       HANDBOOK_BASE, 'HEAD').decode().split('\0')[:-1])
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'published'
        git('worktree', 'add', '--quiet', '--detach', str(path), HANDBOOK_BASE)
        try:
            subprocess.run(['python3', 'tests/governance.py', '--qualify'], cwd=path, check=True)
        finally:
            git('worktree', 'remove', str(path))


def repository():
    require(hashlib.sha256((ROOT/'PROJECT_STANDARD.md').read_bytes()).hexdigest() == STANDARD,
            'Standard changed. Verify owner decision and review the complete policy diff.')
    require(re.fullmatch(r'\d+\.\d+\.\d+(?:-(?:dev|alpha|beta|rc)\.\d+)?', VERSION), 'VERSION')
    require('## '+VERSION+' ' in (ROOT/'CHANGELOG.md').read_text(), 'Missing changelog version')
    files = git('ls-files','-z').decode().split('\0')[:-1]
    for name in files:
        path = ROOT/name
        require(not path.is_symlink(), 'Review link before distribution: '+name)
        require(path.name.lower() != 'agents.md' or name=='AGENTS.md','Keep agent policy at root')
        require(path.suffix.lower() not in {'.jar','.deb','.class','.so','.exe','.pem','.key','.p12'}
                and path.name not in {'qFT8','.env','bridge.env'}, 'Review restricted file: '+name)
        if path.suffix=='.py' and name.startswith(('src/','scripts/')):
            for n in ast.walk(ast.parse(path.read_text())):
                if isinstance(n,ast.Call):
                    for arg in n.keywords:
                        if arg.arg=='shell':
                            require(isinstance(arg.value,ast.Constant) and arg.value.value is False,
                                    'Review shell execution: '+name)
    matrix()
    policy = json.loads((ROOT/'.github/main.ruleset.json').read_text())
    rules = {r['type']:r.get('parameters',{}) for r in policy['rules']}
    checks = rules['required_status_checks']
    require(policy['enforcement']=='active' and not policy['bypass_actors']
            and policy['conditions']['ref_name']=={'include':['refs/heads/main'],'exclude':[]}
            and {'pull_request','deletion','non_fast_forward','required_linear_history'} <= rules.keys()
            and rules['pull_request']['required_review_thread_resolution']
            and checks['strict_required_status_checks_policy']
            and {'Validate repository','Build PDF and EPUB'} <= {
                x['context'] for x in checks['required_status_checks'] if x['integration_id']==15368},
            'Do not weaken the main ruleset')
    groups = {'bridge':'bridge','radio-audio':'bridge','appliance':'appliance',
              'display':'appliance','power':'appliance'}
    for unit, account in groups.items():
        unit_path = ROOT/'systemd'/f'qft8-{unit}.service'
        sources = [unit_path, *sorted(Path(str(unit_path)+'.d').glob('*.conf'))]
        fields = {}
        for source in sources:
            for line in source.read_text().splitlines():
                if '=' in line and not line.startswith('#'):
                    k, _, value = line.partition('=')
                    fields[k.strip()] = value.strip()
        require(fields.get('User')=='qft8-'+account and fields.get('NoNewPrivileges')=='true',unit)
        if unit=='appliance':
            require(fields.get('ProtectSystem')=='strict' and fields.get('ProtectHome')=='true',unit)
    print('Candidate',candidate())


def publication_channel(tag, version):
    require(tag == 'v' + version, 'Tag must match VERSION')
    number = r'(?:0|[1-9][0-9]*)'
    match = re.fullmatch(rf'v{number}\.{number}\.{number}(?:-(dev|alpha|beta|rc)\.{number})?', tag)
    require(match, 'Unsupported release tag')
    return {None: 'Stable', 'dev': 'Development', 'alpha': 'Development',
            'beta': 'Beta', 'rc': 'Beta'}[match[1]]


def known_issues(pages, chapters, changelog, version):
    """Require the current edition to identify every open public bug."""
    require(isinstance(pages, list) and pages and all(isinstance(p, list) for p in pages),
            'Expected pages from GitHub issues')
    current = chapters.rsplit('<h2 ', 1)[-1]
    section = re.search(r'<h3\b[^>]*>Known issues[^<]*</h3>(.*?)(?=<h3>|\Z)', current, re.S)
    entry = re.search(r'^## ' + re.escape(version) + r'(?=\s).*?(?=^## |\Z)', changelog, re.M | re.S)
    for page in pages:
        for issue in page:
            if 'pull_request' in issue:
                continue
            number = issue['number']
            require(type(number) is int and number > 0, 'Invalid GitHub issue number')
            url = f'https://github.com/jamesvcc/qFT8PiBridge/issues/{number}'
            require(section and f'href="{url}"' in section[1], f'Add #{number} to manual Known issues')
            require(entry and f']({url})' in entry[0], f'Add #{number} to current changelog')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--handbook', action='store_true', help='Verify a 1.0.0 handbook correction')
    mode.add_argument('--qualify', action='store_true', help='Require all nine qualification gates')
    mode.add_argument('--publish-tag', help='Check channel requirements for the exact owner dispatch')
    parser.add_argument('--checks',type=Path)
    parser.add_argument('--open-bugs', type=Path, help='Check paginated open bug records against this edition')
    args = parser.parse_args()
    if args.open_bugs:
        known_issues(json.loads(args.open_bugs.read_text()), (ROOT/'docs/author/chapters.html').read_text(),
                     (ROOT/'CHANGELOG.md').read_text(), VERSION)
    repository()
    if args.handbook:
        handbook()
    if args.base:
        impact(args.base)
    if args.checks:
        successful_checks(json.loads(args.checks.read_text()),git('rev-parse','HEAD').decode().strip())
    if args.qualify or args.publish_tag is not None:
        require(not git('status','--porcelain','--untracked-files=no'), 'Dirty candidate')
    if args.publish_tag is not None:
        require(args.checks, 'Publication requires exact revision checks')
        channel = publication_channel(args.publish_tag, VERSION)
        if channel != 'Stable':
            notes = (ROOT/'docs/author/chapters.html').read_text().rsplit('<h2 ', 1)[-1]
            require(args.publish_tag in notes and 'Field test only.' in notes,
                    'Include the tag and field test notice in the current release chapter')
            print(channel, 'prerelease for field testing. No qualification claimed.')
            return
    if args.qualify or args.publish_tag is not None:
        require(git('ls-files', RECORD).strip(), 'No qualification record for this candidate: '+RECORD)
        reports = {p:git('show','HEAD:'+p).decode() for p in
                   git('ls-files','docs/qualification/*.md').decode().splitlines()}
        qualification(json.loads(git('show','HEAD:'+RECORD)),candidate(),reports)


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit('Governance check blocked: '+str(error)) from None
