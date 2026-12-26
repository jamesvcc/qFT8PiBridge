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
#  Purpose:     Exercise policy and publication rejection paths.
#
# =============================================================================

import unittest
from unittest.mock import patch
from copy import deepcopy
import governance as policy


class GovernanceTests(unittest.TestCase):
    def test_handbook_preserves_software_and_evidence(self):
        policy.handbook_paths(['README.md', 'docs/manual/index.html'])
        for name in ('VERSION', 'docs/qualification/1.0.0.json', 'scripts/maintenance.py',
                     'web/app.js', 'src/qft8_appliance/status.py', 'install.sh'):
            with self.assertRaises(ValueError):
                policy.handbook_paths([name])

    def test_owner_acceptance_is_bound_to_initial_root(self):
        path = 'docs/qualification/OWNER.md'
        reports = {path: 'Product owner accepted the launch evidence.'}
        record = dict(version='1.0.0', candidate='tree', date='2026-12-17',
                      decision='owner-acceptance', evidence=path)
        root = b'tree abc\n\nInitial release of qFT8PiBridge v1.0.0\n'
        with patch.object(policy, 'VERSION', '1.0.0'), patch.object(
                policy, 'git', return_value=root) as git:
            policy.qualification(record, 'tree', reports)
            for bad in (dict(record, candidate='other'), dict(record, reviewer='person'),
                        dict(record, date='2026-12-18'), dict(record, evidence='other')):
                with self.assertRaises(ValueError):
                    policy.qualification(bad, 'tree', reports)
            with self.assertRaises(ValueError):
                policy.qualification(record, 'tree', {})
            for git.return_value in (b'parent abc\n' + root, root + b'changed'):
                with self.assertRaises(ValueError):
                    policy.qualification(record, 'tree', reports)
            git.return_value = root
            with patch.object(policy, 'VERSION', '1.0.1'), self.assertRaises(ValueError):
                policy.qualification(dict(record, version='1.0.1'), 'tree', reports)

    def test_v110_owner_attestation_is_version_and_candidate_bound(self):
        path = 'docs/qualification/OWNER-1.1.0.md'
        reports = {path: 'Owner reported completion and approved this release without detailed records.'}
        record = dict(version='1.1.0', candidate='fixture', date='2026-12-26',
                      decision='owner-attestation-v1.1.0', evidence=path)
        with patch.object(policy, 'VERSION', '1.1.0'):
            policy.qualification(record, 'fixture', reports)
            for bad in (dict(record, candidate='other'), dict(record, reviewer='person'),
                        dict(record, date='2026-12-27'), dict(record, evidence='other'),
                        dict(record, gates={})):
                with self.assertRaises(ValueError):
                    policy.qualification(bad, 'fixture', reports)
            with self.assertRaises(ValueError):
                policy.qualification(record, 'fixture', {})
        for version in ('1.0.0', '1.1.0-rc.1', '1.1.1', '1.2.0'):
            with patch.object(policy, 'VERSION', version), self.assertRaises(ValueError):
                policy.qualification(dict(record, version=version), 'fixture', reports)

    def test_publication_channels(self):
        for suffix, channel in [('', 'Stable'), ('-dev.1', 'Development'), ('-alpha.2', 'Development'),
                                ('-beta.1', 'Beta'), ('-rc.1', 'Beta')]:
            version = '1.0.0' + suffix
            self.assertEqual(policy.publication_channel('v' + version, version), channel)
        for version in ['1.0', '1.0.0-rc', '1.0.0-preview.1', '01.0.0', '1.0.0-beta.01', '1.0.0-rc.1\n']:
            with self.assertRaises(ValueError):
                policy.publication_channel('v' + version, version)
        with self.assertRaises(ValueError):
            policy.publication_channel('v1.0.0-beta.1', '1.0.0')

    def test_dispatch_requires_checks_and_reserves_full_gate_for_stable(self):
        from unittest.mock import MagicMock
        root = MagicMock()
        checks = {'total_count': len(policy.CHECKS), 'check_runs': [
            dict(name=name, app={'id': 15368}, head_sha='abc', conclusion='success')
            for name in policy.CHECKS]}
        def run(version, *args):
            with patch('sys.argv', ['policy', *args]), patch.object(policy, 'VERSION', version), \
                 patch.object(policy, 'ROOT', root), patch.object(policy, 'repository'), \
                 patch.object(policy, 'git', side_effect=lambda cmd,*a: b'abc' if cmd == 'rev-parse' else b''), \
                 patch.object(policy.Path, 'read_text', return_value=policy.json.dumps(checks)):
                policy.main()
        for suffix in ('dev', 'alpha', 'beta', 'rc'):
            version = '1.0.0-' + suffix + '.1'
            root.__truediv__.return_value.read_text.return_value = 'Field test only. v' + version
            with self.assertRaisesRegex(ValueError, 'revision checks'):
                run(version, '--publish-tag', 'v' + version)
            run(version, '--publish-tag', 'v' + version, '--checks', 'checks.json')
        with self.assertRaisesRegex(ValueError, 'qualification record'):
            run('1.0.0', '--publish-tag', 'v1.0.0', '--checks', 'checks.json')
        with self.assertRaisesRegex(ValueError, 'qualification record'):
            run(version, '--qualify')
        root.__truediv__.return_value.read_text.return_value = 'v' + version
        with self.assertRaisesRegex(ValueError, 'field test notice'):
            run(version, '--publish-tag', 'v' + version, '--checks', 'checks.json')

    def test_known_issues_cover_all_pages_and_only_current_notes(self):
        url = 'https://github.com/jamesvcc/qFT8PiBridge/issues/25'
        pages = [[{'pull_request': {}}], [{'number': 25}]]
        notes = f'<h2 id="release">RC</h2><h3>Known issues</h3><a href="{url}">#25</a>'
        log = f'## 1.0.0 · Field release\n[#25]({url})'
        policy.known_issues(pages, notes, log, '1.0.0')
        policy.known_issues([[]], '', '', '1.0.0')
        for data, chapter, changes in [([], notes, log), (pages, notes + '<h2 id="next">Next</h2>', log),
                                       (pages, notes.replace('/25', '/250'), log),
                                       (pages, notes, log.replace('1.0.0', '1.0.01'))]:
            with self.assertRaises(ValueError):
                policy.known_issues(data, chapter, changes, '1.0.0')

    def test_policy_and_matrix(self):
        policy.repository()

    def test_candidate_excludes_only_current_record(self):
        with patch.object(policy,'git',return_value=b'100644 blob a\tapp\0'):
            original=policy.candidate()
        with patch.object(policy,'git',return_value=b'100644 blob a\tapp\0mode hash\t'+policy.RECORD.encode()+b'\0'):
            self.assertEqual(policy.candidate(),original)
        with patch.object(policy,'git',return_value=b'100644 blob b\tapp\0'):
            self.assertNotEqual(policy.candidate(),original)

    def test_incomplete_wrong_or_failed_checks_block(self):
        runs=[dict(name=name,head_sha='fixture',app={'id':15368},conclusion='success')
              for name in sorted(policy.CHECKS)]
        data=dict(check_runs=runs,total_count=len(runs))
        policy.successful_checks(data,'fixture')
        for update in [dict(head_sha='old'),dict(app={'id':1}),dict(conclusion='skipped'),
                       dict(conclusion=None),dict(conclusion='failure')]:
            with self.assertRaises(ValueError):
                policy.successful_checks(dict(data,check_runs=[dict(runs[0],**update)]+runs[1:]),'fixture')
        with self.assertRaises(ValueError):
            policy.successful_checks(dict(data,total_count=1000),'fixture')
        with self.assertRaises(ValueError):
            policy.successful_checks(dict(check_runs=[],total_count=0),'fixture')

    def test_synthetic_evidence_is_never_written(self):
        reports={'fixture':'Synthetic exercise of the acceptance validator '+', '.join(policy.GATES)}
        gates={key:dict(status='PASS',result='Synthetic values for a unit test only',evidence='fixture')
               for key in policy.GATES}
        gates['hardware']['systems']=[
            dict(board=b,os='fixture',client='demo',radio='demo',firmware='demo',date='2026-01-01',
                 cable='demo',power='demo',display='demo',network='demo',status='PASS',
                 measurements='Synthetic unit test values only') for b in policy.HARDWARE]
        data=dict(version=policy.VERSION,candidate='fixture',reviewer='Test reviewer',gates=gates)
        policy.qualification(data,'fixture',reports)
        for bad in [dict(data,candidate='stale'),dict(data,version='old'),dict(data,gates={}),
                    dict(data,reviewer='jamesvcc')]:
            with self.assertRaises(ValueError):
                policy.qualification(bad,'fixture',reports)
        with self.assertRaises(ValueError):
            policy.qualification(data,'fixture',{})
        for k in policy.GATES:
            for status in ('FAIL','BLOCKED/NOT RUN','NOT APPLICABLE'):
                bad=deepcopy(data)
                bad['gates'][k]['status']=status
                with self.assertRaises(ValueError):
                    policy.qualification(bad,'fixture',reports)
        gates['hardware']['systems'].pop()
        with self.assertRaises(ValueError):
            policy.qualification(data,'fixture',reports)

    def test_impact_requires_reason_and_policy_decision(self):
        base='a'*40
        for files in (b'src/example.py',b'web/style.css',b'AGENTS.md'):
            with patch.object(policy,'git',side_effect=[files,b'+++ impact\n+TODO']):
                with self.assertRaises(ValueError):
                    policy.impact(base)
        with patch.object(policy,'git',side_effect=[b'AGENTS.md',b'+Explicit decision without log reference',b'']):
            with self.assertRaises(ValueError):
                policy.impact(base)
