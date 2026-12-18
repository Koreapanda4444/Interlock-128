"""Fresh-checkout integration, reusing the frozen phase-two acceptance runner."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, glob_paths as _glob_paths, command_arg as _command_arg
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import time
import psutil
from research.common.structure_inputs import BASE, frozen, digest
from research.evidence.structure_records import observation
from research.common.structure_runtime import atomic


def sha(path):return hashlib.sha256(_relocate(Path(path)).read_bytes()).hexdigest()


def accept(args):
    source=args.source.resolve();work=args.work.resolve();cmake=args.cmake.resolve()
    if not work.is_relative_to(source) or not work.relative_to(source).parts[0].startswith('build') or _relocate(work).exists():
        raise ValueError('use a fresh work directory under ignored build*')
    if not re.fullmatch('[0-9a-f]{40}',args.commit):raise ValueError('an exact commit SHA is required')
    _relocate(work).mkdir(parents=True);started=time.monotonic();peak=0
    report={'status':'running','commit':args.commit,'driver_sha256':sha(__file__),
        'host':platform.platform(),'commands':[],'whole_elapsed_limit_seconds':21600,
        'memory_limit_bytes':8*1024**3,'no_cached_build_or_samples_reused':True,'security_approval':False}
    env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    def flush():atomic(args.output,report)
    def run(label,command,environment=None,allowed=(0,),limit=1800):
        nonlocal peak
        before=time.monotonic();log=work/(label+'.log');reason=None
        with _relocate(log).open('wb') as handle:
            process=subprocess.Popen([str(_command_arg(x)) for x in command],stdout=handle,stderr=subprocess.STDOUT,
                env=environment or env,start_new_session=os.name=='posix')
            root=psutil.Process(process.pid)
            while process.poll() is None:
                try:peak=max(peak,sum(p.memory_info().rss for p in [psutil.Process(),root,*root.children(recursive=True)] if p.is_running()))
                except (psutil.NoSuchProcess,psutil.AccessDenied):pass
                if peak>8*1024**3:reason='aggregate process-tree memory ceiling exceeded'
                if time.monotonic()-started>21600 or time.monotonic()-before>limit:reason='whole acceptance/command elapsed budget exhausted'
                if reason:
                    if os.name=='posix':os.killpg(process.pid,signal.SIGTERM)
                    else:
                        for p in root.children(recursive=True):p.terminate()
                        root.terminate()
                    try:process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        if os.name=='posix':os.killpg(process.pid,signal.SIGKILL)
                        else:process.kill()
                    break
                time.sleep(.05)
            code=process.wait()
        text=_relocate(log).read_text(errors='replace')
        entry={'check':label,'returncode':code,'seconds':time.monotonic()-before,'log_sha256':sha(log)}
        if 'ctest' in label:
            match=re.search(r'100% tests passed(?:, 0 tests failed)? out of (\d+)',text)
            if match:entry['tests_passed']=int(match[1])
            elif code==0:raise AssertionError('CTest ran no passing inventory')
        report['commands'].append(entry);flush();print(label+': exit '+str(_command_arg(code)),flush=True)
        if reason:raise TimeoutError(reason)
        if code not in allowed:raise RuntimeError(label+' failed; see '+str(_command_arg(log)))
        return text,code
    try:
        # This established runner independently clones and checks the original
        # regressions, phase1/2 full data, installation and sanitizer baselines.
        legacy=work/'legacy.json'
        run('legacy-acceptance',[sys.executable,source/'research/experiments/checkout_acceptance.py',
            '--source',source,'--commit',args.commit,'--cmake',cmake,'--work',work/'legacy','--output',legacy],limit=3600)
        old=json.loads(_relocate(legacy).read_text());assert old['status']=='complete'
        report['legacy_acceptance']={'status':old['status'],'sha256':sha(legacy),
            'first_phase_numeric_results_match':old['first_phase']['all_original_numeric_results_match'],
            'second_phase_observations_match':old['second_phase_full']['all_recorded_observations_match'],
            'local_lsan':old['local_lsan'],'commands':old['commands']}
        checkout=work/'checkout'
        run('clone',['git','clone','--no-hardlinks','--no-checkout',source,checkout])
        run('checkout',['git','-C',checkout,'checkout','--detach',args.commit])
        head,_=run('head',['git','-C',checkout,'rev-parse','HEAD']);assert head.strip()==args.commit
        status,_=run('initial-status',['git','-C',checkout,'status','--porcelain']);assert not status.strip()
        run('base-ancestor',['git','-C',checkout,'merge-base','--is-ancestor',BASE,args.commit])
        count,_=run('base-history',['git','-C',checkout,'rev-list','--count',BASE]);assert int(count)==62
        report['frozen_baseline']=frozen(checkout)
        recorded=json.loads(_relocate(checkout / 'research/phase3/results/manifest.json').read_text())
        assert not recorded['source_worktree_dirty']
        for name,value in recorded['provenance']['source_sha256'].items():
            raw=subprocess.check_output(['git','-C',str(_command_arg(checkout)),'show',recorded['experiment_commit']+':'+name])
            assert hashlib.sha256(raw).hexdigest()==value,name
        report['recorded_sources_match_clean_commit']=recorded['experiment_commit']
        ctest=cmake.with_name('ctest.exe' if os.name=='nt' else 'ctest')
        # pip's cmake entry point and ctest may live in different directories.
        if not _relocate(ctest).exists():
            import cmake as package
            ctest=Path(package.CMAKE_BIN_DIR)/('ctest.exe' if os.name=='nt' else 'ctest')
        release=checkout/'build-release'
        options=['-DBUILD_TESTING=ON','-DCRYPTO_BUILD_RESEARCH=ON','-DCRYPTO_BUILD_EXACT_RESEARCH=ON',
                 '-DCRYPTO_BUILD_STRUCTURAL_RESEARCH=ON','-DCRYPTO_BUILD_BENCHMARKS=ON','-DPython3_EXECUTABLE='+sys.executable]
        run('release-configure',[cmake,'-S',checkout,'-B',release,'-DCMAKE_BUILD_TYPE=Release',*options])
        run('release-build',[cmake,'--build',release,'-j','4'])
        run('release-ctest',[ctest,'--test-dir',release,'--output-on-failure'])
        for profile in ('smoke','full'):
            run('phase3-'+profile,[cmake,'--build',release,'--target','phase3-'+profile],limit=125 if profile=='smoke' else 21600)
            folder=release/('phase3-'+profile);value=json.loads(_relocate(folder / 'report.json').read_text())
            assert value['status']=='complete' and not value['source_worktree_dirty']
            if profile=='smoke':assert not value['execution_complete'] and value['registered_smoke_complete']
            else:
                assert value['execution_complete'] and set(value['stages'])==set(recorded['observation_sha256'])
                assert digest(json.loads(_relocate(checkout / 'research/phase3/registration/protocol.json').read_text()))==value['registration_sha256']
                for name,h in recorded['observation_sha256'].items():
                    assert digest(observation(value['stages'][name]))==h,('fresh observations differ',name)
                for name,h in value['provenance']['source_sha256'].items():assert sha(checkout/name)==h
                assert sha(release/'research_oracle')==value['provenance']['binary_sha256']
            supervisor=json.loads(_relocate(folder / 'supervisor.json').read_text())
            assert supervisor['returncode']==0 and supervisor['termination_reason'] is None
            assert supervisor['peak_process_tree_rss']<=8*1024**3
            report['phase3_'+profile]={'status':value['status'],'execution_complete':value['execution_complete'],
                'source_commit':value['experiment_commit'],'source_worktree_dirty':value['source_worktree_dirty'],
                'supervisor':supervisor,'report_sha256':sha(folder/'report.json'),
                'provenance':value['provenance'],'solver_queries':value['solver_queries'],
                'deterministic_observations_match':profile=='full',
                'conditional_not_run':value['conditional_not_run']}
        run('research-structure-verify',[cmake,'--build',release,'--target','research-structure-verify'])
        product=checkout/'build-product'
        run('product-no-python-configure',[cmake,'-S',checkout,'-B',product,'-DCMAKE_BUILD_TYPE=Release',
            '-DBUILD_TESTING=OFF','-DCRYPTO_BUILD_RESEARCH=OFF','-DCRYPTO_BUILD_EXACT_RESEARCH=OFF','-DCRYPTO_BUILD_STRUCTURAL_RESEARCH=OFF',
            '-DCRYPTO_BUILD_BENCHMARKS=OFF','-DCMAKE_DISABLE_FIND_PACKAGE_Python3=TRUE'])
        run('product-build',[cmake,'--build',product,'-j','4'])
        run('product-consumer',[sys.executable,checkout/'tests/check_consumer.py','--cmake',cmake,
            '--parent-build',product,'--work',product/'consumer-check','--config','Release'])
        for installed in (product/'consumer-check/relocated-prefix',release/'consumer-check/relocated-prefix'):
            assert _relocate(installed).is_dir()
            assert sorted((p.name for p in _glob_paths(installed, '*.h', recursive=True)))==['interlock.h']
            assert not any((p.name.startswith(('phase2_', 'phase3_', 'il_test_')) or p.name == 'internal.h' for p in _glob_paths(installed, '*', recursive=True)))
        report['product_no_python_install_relocation_private_isolation']=True
        alone=checkout/'build-phase3-only'
        run('phase3-only-configure',[cmake,'-S',checkout,'-B',alone,'-DCMAKE_BUILD_TYPE=Release',
            '-DBUILD_TESTING=OFF','-DCRYPTO_BUILD_RESEARCH=OFF','-DCRYPTO_BUILD_EXACT_RESEARCH=OFF','-DCRYPTO_BUILD_STRUCTURAL_RESEARCH=ON',
            '-DCRYPTO_BUILD_BENCHMARKS=OFF','-DPython3_EXECUTABLE='+sys.executable])
        run('phase3-only-build',[cmake,'--build',alone,'-j','4'])
        sanitizer=checkout/'build-sanitize'
        run('sanitize-configure',[cmake,'-S',checkout,'-B',sanitizer,'-DCMAKE_BUILD_TYPE=Debug',
            '-DCRYPTO_ENABLE_SANITIZERS=ON',*options])
        run('sanitize-build',[cmake,'--build',sanitizer,'-j','4'])
        sanitizing=env.copy();sanitizing.update(ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
        text,code=run('lsan-probe',[sanitizer/'test_platform'],environment=sanitizing,allowed=(0,1))
        if code:
            assert 'LeakSanitizer does not work under ptrace' in text
            sanitizing['ASAN_OPTIONS']='detect_leaks=0:halt_on_error=1';report['local_lsan']='blocked by ptrace; not a leak-check pass'
        else:report['local_lsan']='enabled'
        run('sanitize-ctest',[ctest,'--test-dir',sanitizer,'--output-on-failure'],environment=sanitizing)
        report['sanitizer_scope']='all configured CTest; supervised phase3 smoke/failure-path test omitted because its AS ceiling conflicts with ASan shadow reservation; that test passes in Release'
        status,_=run('final-status',['git','-C',checkout,'status','--porcelain']);assert not status.strip()
        report.update(status='complete',checkout_clean_before_and_after=True)
    except Exception as exc:
        report.update(status='incomplete' if isinstance(exc,TimeoutError) else 'blocked' if isinstance(exc,(ImportError,FileNotFoundError)) else 'failed',
            error={'type':type(exc).__name__,'message':str(_command_arg(exc))})
        raise
    finally:
        report.update(elapsed_seconds=time.monotonic()-started,peak_process_tree_rss=peak,
            memory_measurement='50ms sampled process-tree RSS across parent and all command descendants; not cgroup instantaneous proof')
        flush()
    print(json.dumps({'status':report['status'],'commit':args.commit,'seconds':report['elapsed_seconds']}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','work','output','cmake'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--commit',required=True);accept(p.parse_args())
