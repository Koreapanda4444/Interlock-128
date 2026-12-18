"""Build and reproduce both research phases from a fresh, exact Git checkout."""

# Allow direct script execution and qualified package imports from any working directory.
import sys as _sys
from pathlib import Path as _Path
_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))
from research.common.layout import resolve as _relocate, glob_paths as _glob_paths, command_arg as _command_arg
import argparse
import base64
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import zlib
from research.evidence.verify_baseline import BASE, verify
from research.evidence.exact_records import RESULT_FILES, canonical_hash, findings, observations, verify_records


def sha(path):
    return hashlib.sha256(_relocate(Path(path)).read_bytes()).hexdigest()


def accept(args):
    source, work = args.source.resolve(), args.work.resolve()
    if (not work.is_relative_to(source) or
        not work.relative_to(source).parts[0].startswith('build') or _relocate(work).exists()):
        raise ValueError('use a fresh child of an ignored build* directory')
    if not re.fullmatch('[0-9a-f]{40}', args.commit):
        raise ValueError('supply an exact full Git commit SHA')
    _relocate(work).mkdir(parents=True)
    started = time.monotonic()
    report = {'status': 'running', 'commit': args.commit,
        'started_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'host': platform.platform(), 'python': platform.python_version(),
        'driver_sha256': sha(__file__), 'commands': [],
        'dependencies': {name: importlib.metadata.version(name) for name in
                         ('numpy', 'scipy', 'psutil', 'z3-solver')},
        'clone_method': 'local git clone --no-hardlinks --no-checkout; exact detached SHA; remote equality checked separately',
        'security_approval': False}

    def flush():
        _relocate(args.output.parent).mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_suffix(args.output.suffix + '.tmp')
        _relocate(temporary).write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        os.replace(temporary, args.output)

    def run(label, command, env=None, allowed=(0,), timeout=600):
        before = time.monotonic()
        result = subprocess.run([str(_command_arg(x)) for x in command], capture_output=True, text=True,
                                encoding='utf-8', errors='replace', env=env, timeout=timeout)
        log = work / (label + '.log')
        _relocate(log).write_text(result.stdout + result.stderr)
        entry = {'check': label, 'returncode': result.returncode,
                 'elapsed_seconds': round(time.monotonic() - before, 6), 'log_sha256': sha(log)}
        if 'ctest' in label:
            match = re.search(r'100% tests passed(?:, 0 tests failed)? out of (\d+)', result.stdout)
            if match:
                entry['tests_passed'] = int(match[1])
            elif result.returncode == 0:
                raise AssertionError('ctest did not report an executed, passing inventory')
        report['commands'].append(entry)
        flush()
        print(label + ': exit ' + str(_command_arg(result.returncode)), flush=True)
        if result.returncode not in allowed:
            raise RuntimeError(label + ' failed; see ' + str(_command_arg(log)))
        return result

    try:
        checkout = work / 'checkout'
        run('clone', ['git', 'clone', '--no-hardlinks', '--no-checkout', source, checkout])
        run('checkout', ['git', '-C', checkout, 'checkout', '--detach', args.commit])
        head = run('head', ['git', '-C', checkout, 'rev-parse', 'HEAD']).stdout.strip()
        if head != args.commit:
            raise AssertionError('exact checkout commit mismatch')
        for label in ('initial-status',):
            if run(label, ['git', '-C', checkout, 'status', '--porcelain']).stdout.strip():
                raise AssertionError('fresh checkout is dirty')
        run('baseline-ancestor', ['git', '-C', checkout, 'merge-base', '--is-ancestor', BASE, head])
        if int(run('baseline-history', ['git', '-C', checkout, 'rev-list', '--count', BASE]).stdout) != 33:
            raise AssertionError('original33-commit history changed')
        report['frozen_baseline'] = verify(checkout)
        recorded = verify_records(checkout / 'research/phase2/results')
        for path, expected in recorded['provenance']['source_sha256'].items():
            content = subprocess.run(['git', '-C', str(_command_arg(checkout)), 'show',
                recorded['source_commit'] + ':' + path], capture_output=True, check=True).stdout
            if hashlib.sha256(content).hexdigest() != expected:
                raise AssertionError('recorded source hash does not match its Git commit: ' + path)
        report['recorded_evidence_integrity'] = {'stages': len(recorded['stages']),
            'source_commit': recorded['source_commit'], 'all_stage_file_hashes_checked': True,
            'source_files_match_recorded_commit': len(recorded['provenance']['source_sha256'])}
        cmake = args.cmake.resolve()
        ctest = cmake.with_name('ctest.exe' if os.name == 'nt' else 'ctest')
        python = Path(sys.executable).absolute()
        release = checkout / 'build-release'
        common = ['-DCMAKE_BUILD_TYPE=Release', '-DPython3_EXECUTABLE=' + str(_command_arg(python))]
        run('release-configure', [cmake, '-S', checkout, '-B', release, *common,
            '-DBUILD_TESTING=ON', '-DCRYPTO_BUILD_RESEARCH=ON', '-DCRYPTO_BUILD_BENCHMARKS=ON',
            '-DCRYPTO_BUILD_EXACT_RESEARCH=ON'])
        run('release-build', [cmake, '--build', release, '--config', 'Release', '-j', '2'])
        run('release-ctest', [ctest, '--test-dir', release, '-C', 'Release', '--output-on-failure'])
        run('first-phase-full', [cmake, '--build', release, '--config', 'Release', '--target', 'research-full'])
        legacy = json.loads(_relocate(release / 'research/full.json').read_text())
        original = json.loads(_relocate(checkout / 'research/results/full-baseline.json').read_text())
        if legacy['status'] != 'complete' or any(v['status'] != 'complete' for v in legacy['experiments'].values()):
            raise AssertionError('first-phase research incomplete')
        for stage in ('harness', 'recovery', 'constraints', 'components'):
            if legacy['experiments'][stage]['data'] != original['experiments'][stage]['data']:
                raise AssertionError('first-phase exact result changed: ' + stage)
        for stage, fields in (
            ('discovery', ('selected_candidates', 'registration_sha256', 'completed_pairs')),
            ('holdout', ('aggregate', 'cohorts', 'completed_pairs', 'frozen_candidates'))):
            for field in fields:
                if legacy['experiments'][stage]['data'][field] != original['experiments'][stage]['data'][field]:
                    raise AssertionError('first-phase sample/selection changed: ' + stage + ':' + field)
        report['first_phase'] = {'status': 'complete', 'stages': len(legacy['experiments']),
            'all_original_numeric_results_match': True, 'report_sha256': sha(release / 'research/full.json')}
        for profile in ('smoke', 'full'):
            run('second-phase-' + profile, [cmake, '--build', release, '--config', 'Release',
                '--target', 'phase2-' + profile], timeout=125 if profile == 'smoke' else 14405)
            result = json.loads(_relocate(release / ('phase2-' + profile) / 'report.json').read_text())
            supervisor = json.loads(_relocate(release / ('phase2-' + profile) / 'supervisor.json').read_text())
            if result['status'] != 'complete' or set(result['stages']) != set(RESULT_FILES):
                raise AssertionError('second-phase ' + profile + ' required stages incomplete')
            if (supervisor['termination_reason'] or supervisor['worker_returncode'] or
                supervisor['peak_aggregate_rss_bytes'] > 8 * 1024**3 or
                supervisor['wall_seconds'] > (120 if profile == 'smoke' else 14400)):
                raise AssertionError('second-phase ' + profile + ' resource budget not met')
            report['second_phase_' + profile] = {'status': result['status'],
                'stages': {k: v['status'] for k, v in result['stages'].items()},
                'report_sha256': sha(release / ('phase2-' + profile) / 'report.json'),
                'provenance': result['provenance'], 'supervisor': supervisor,
                'solver_unresolved': result['stages']['impossible']['data']['unresolved_queries']}
            if profile == 'full':
                if not result['mandatory_attempts_executed']:
                    raise AssertionError('full run mandatory execution flag missing')
                provenance = result['provenance']
                if canonical_hash(provenance['source_sha256']) != provenance['source_manifest_sha256']:
                    raise AssertionError('source manifest digest mismatch')
                for path, expected in provenance['source_sha256'].items():
                    if sha(checkout / path) != expected:
                        raise AssertionError('executed source hash differs from checkout: ' + path)
                for name, entry in recorded['stages'].items():
                    value = result['stages'][name]
                    if canonical_hash(observations(value)) != entry['observations_sha256']:
                        expected = json.loads(_relocate(checkout / 'research/phase2/results' / entry['file']).read_text())
                        _relocate(work / ('mismatch-' + name + '.json')).write_text(json.dumps({'expected': observations(expected), 'actual': observations(value)}, indent=2))
                        raise AssertionError('fresh full observations differ: ' + name)
                for query in result['stages']['impossible']['data']['queries']:
                    raw = zlib.decompress(base64.b64decode(query['smt2_zlib_base64']))
                    if len(raw) != query['smt2_bytes'] or hashlib.sha256(raw).hexdigest() != query['smt2_sha256']:
                        raise AssertionError('raw SMT query integrity failure')
                report['second_phase_full'].update(
                    all_recorded_observations_match=True, findings=findings(result),
                    source_manifest_sha256=result['provenance']['source_manifest_sha256'])
        product = checkout / 'build-product'
        run('product-configure', [cmake, '-S', checkout, '-B', product, *common,
            '-DBUILD_TESTING=OFF', '-DCRYPTO_BUILD_RESEARCH=OFF', '-DCRYPTO_BUILD_BENCHMARKS=OFF', '-DCRYPTO_BUILD_EXACT_RESEARCH=OFF'])
        run('product-build', [cmake, '--build', product, '--config', 'Release', '-j', '2'])
        run('product-consumer', [python, checkout / 'tests/check_consumer.py', '--cmake', cmake,
            '--parent-build', product, '--work', product / 'consumer-check', '--config', 'Release'])
        for installed in (release / 'consumer-check/relocated-prefix',
                          product / 'consumer-check/relocated-prefix'):
            if not _relocate(installed).is_dir():
                raise AssertionError('installed consumer evidence missing')
            if any((p.name.startswith(('phase2_', 'il_test_')) or p.name == 'internal.h' for p in _glob_paths(installed, '*', recursive=True))):
                raise AssertionError('private phase-two interface installed')
        report['installed_private_interfaces_absent'] = True
        phase_only = checkout / 'build-phase2-only'
        run('phase-only-configure', [cmake, '-S', checkout, '-B', phase_only, *common,
            '-DBUILD_TESTING=OFF', '-DCRYPTO_BUILD_RESEARCH=OFF', '-DCRYPTO_BUILD_BENCHMARKS=OFF', '-DCRYPTO_BUILD_EXACT_RESEARCH=ON'])
        run('phase-only-build', [cmake, '--build', phase_only, '--config', 'Release', '-j', '2'])
        sanitize = checkout / 'build-sanitize'
        run('sanitize-configure', [cmake, '-S', checkout, '-B', sanitize,
            '-DCMAKE_BUILD_TYPE=Debug', '-DPython3_EXECUTABLE=' + str(_command_arg(python)),
            '-DBUILD_TESTING=ON', '-DCRYPTO_BUILD_RESEARCH=ON', '-DCRYPTO_BUILD_EXACT_RESEARCH=ON',
            '-DCRYPTO_ENABLE_SANITIZERS=ON'])
        run('sanitize-build', [cmake, '--build', sanitize, '-j', '2'])
        env = os.environ.copy()
        env.update(ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
        probe = run('lsan-probe', [sanitize / 'test_platform'], env=env, allowed=(0, 1))
        if probe.returncode:
            if 'LeakSanitizer does not work under ptrace' not in probe.stderr:
                raise AssertionError('unexpected leak-sanitizer probe failure')
            report['local_lsan'] = 'blocked by ptrace; not a leak-detection pass'
            env['ASAN_OPTIONS'] = 'detect_leaks=0:halt_on_error=1'
        else:
            report['local_lsan'] = 'enabled for sanitizer tests'
        run('sanitize-ctest', [ctest, '--test-dir', sanitize, '--output-on-failure'], env=env)
        report['sanitizer_scope'] = 'CTest with ASan/UBSan; supervised experiment pipeline uses an unsanitized Release binary because RLIMIT_AS conflicts with ASan shadow address space'
        if run('final-status', ['git', '-C', checkout, 'status', '--porcelain']).stdout.strip():
            raise AssertionError('checkout changed during acceptance')
        report['checkout_clean_before_and_after'] = True
        report['status'] = 'complete'
    except Exception as exc:
        report.update(status='failed', error={'type': type(exc).__name__, 'message': str(_command_arg(exc))})
        raise
    finally:
        report['elapsed_seconds'] = round(time.monotonic() - started, 6)
        flush()
    print(json.dumps({'status': report['status'], 'commit': args.commit,
                      'elapsed_seconds': report['elapsed_seconds']}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'work', 'cmake', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--commit', required=True)
    accept(parser.parse_args())
