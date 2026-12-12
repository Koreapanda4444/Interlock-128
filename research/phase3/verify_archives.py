"""Independently bind generated compressed SMT bytes to a concrete run report."""
import argparse
import hashlib
import json
from pathlib import Path
import zlib


def verify(work):
    work=Path(work);report_path=work/'report.json';report=json.loads(report_path.read_text())
    rows=[]
    for stage in ('differential_bits','linear_bits'):
        if stage in report['stages']:rows+=report['stages'][stage]['data']['optimized_bounds']
    if 'differential_paths' in report['stages']:
        data=report['stages']['differential_paths']['data']
        rows+=data['exact_optimization']+data['exact_positive_controls']
    assert len(rows)==report['solver_queries']
    checked=0;missing=[]
    for row in rows:
        if 'archive' not in row:
            assert row['result'] in ('unknown','timeout')
            missing.append({'kind':row['kind'],'rounds':row['rounds'],'result':row['result']});continue
        name=row['archive'];assert Path(name).name==name
        expected=row['raw_smt2_bytes'];assert 0<expected<=128*1024**2
        compressed=(work/'queries'/name).read_bytes();assert len(compressed)==row['compressed_bytes']
        decoder=zlib.decompressobj();raw=decoder.decompress(compressed,expected+1)
        assert decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data
        assert len(raw)==expected and hashlib.sha256(raw).hexdigest()==row['raw_smt2_sha256']
        checked+=1
    return {'status':'passed','archive_integrity_only':True,'queries_checked':checked,
        'queries_without_archive_due_to_unresolved_generation':missing,'profile':report['profile'],
        'campaign_execution_complete':report['execution_complete'],'experiment_commit':report['experiment_commit'],
        'run_report_sha256':hashlib.sha256(report_path.read_bytes()).hexdigest(),
        'checker_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'UNSAT_proof_certificate_verified':False}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--if-present',action='store_true');p.add_argument('--output',type=Path)
    args=p.parse_args()
    if args.if_present and not (args.work/'report.json').exists():
        result={'status':'not_run','reason':'run directory absent; archive validation not counted as performed'}
    else:result=verify(args.work)
    if args.output:args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
