"""Capture command-line E3 evidence without claiming Desktop/DAX execution."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def main():
    evidence=ROOT/'reports/e3'
    reports={name:json.loads((evidence/name).read_text(encoding='utf-8-sig')) for name in ['tmdl_validation.json','pbir_validation.json','source_reconciliation.json']}
    assert all(report['status']=='PASS' for report in reports.values())
    suites=list(ET.parse(evidence/'regression-tests.xml').getroot().iter('testsuite'))
    tests={name:sum(int(s.attrib.get(name,0)) for s in suites) for name in ['tests','failures','errors','skipped']}
    assert tests['failures']==tests['errors']==0
    assets=[p for p in (ROOT/'powerbi').rglob('*') if p.is_file() and '.pbi' not in p.parts]
    scripts=[ROOT/'scripts'/name for name in ['build_e3_powerbi.py','powerbi_model_checks.py','validate_e3_tmdl.ps1','validate_e3_powerbi.py','reconcile_e3_sources.py','capture_e3_evidence.py']]
    scripts.append(ROOT/'tests/test_e3_compatibility.py')
    hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(assets+scripts)}
    backups=sorted((ROOT/'artifacts/e3/backups').glob('*_manifest.json'))
    assert backups
    for manifest in backups:
        folder=manifest.parent/manifest.name.removesuffix('_manifest.json')
        original=json.loads(manifest.read_text())['files']
        assert all(hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest for name,digest in original.items())
    reference=ROOT/'artifacts/e3/e2-readonly-check/reconciliation.json'
    assert json.loads(reference.read_text())['status']=='PASS'
    shutil.copyfile(reference,evidence/'e2_readonly_reconciliation.json')
    write=lambda name,value:(evidence/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    write('asset_manifest.json',hashes)
    result={'status':'AUTOMATED CHECKS PASS; E3 DESKTOP ACCEPTANCE UNVERIFIED',
            'executed_at_utc':datetime.now(timezone.utc).isoformat(),
            'method':'Repository files, Python, Microsoft schemas and metadata-only TOM; no GUI control',
            'native_tmdl_tables':len(reports['tmdl_validation.json']['tables']),
            'measures':reports['pbir_validation.json']['measure_count'],
            'relationships':len(reports['tmdl_validation.json']['relationships']),
            'pbir_files':len(reports['pbir_validation.json']['checked_files']),
            'visuals':reports['pbir_validation.json']['visual_count'],
            'regression_tests':tests,'passed_tests':tests['tests']-tests['skipped'],
            'backup_manifests_verified':len(backups),'first_original_backup':str(backups[0].relative_to(ROOT)).removesuffix('_manifest.json'),
            'source_side_reconciliation':'PASS; not a Power BI measure execution result',
            'power_bi_open_refresh_dax_render_interaction':'UNVERIFIED — manual steps in powerbi/README.md',
            'staged_files':subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT,text=True).splitlines()}
    assert not result['staged_files']
    write('execution_summary.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
