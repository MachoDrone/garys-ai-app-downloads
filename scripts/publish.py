#!/usr/bin/env python3
"""Reconcile signed public APK releases; this repository never holds signing keys."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = 'MachoDrone/garys-ai-app-downloads'
APK = 'Garys-AI-App.apk'
FILES = (APK, 'update.json', 'SHA256SUMS')
MAX_APK = 30 * 1024 * 1024


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_manifest(manifest, tag):
    name = manifest.get('versionName')
    match = re.fullmatch(r'1\.1\.(\d+)-(\d{8})\.(\d{6})', name or '')
    code = manifest.get('versionCode')
    if not match or type(code) is not int or not 1001 <= code <= 2100000000:
        raise ValueError('Invalid automatic release version')
    if code != 1000 + int(match.group(1)) or tag != 'v' + name:
        raise ValueError('Version code/tag does not match workflow run number')
    timestamp = datetime.strptime(manifest.get('buildTimestampUtc', ''), '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    if timestamp.strftime('%Y%m%d.%H%M%S') != match.group(2) + '.' + match.group(3):
        raise ValueError('Version name and timestamp differ')
    if manifest.get('minSdk') != 21 or type(manifest.get('minSdk')) is not int:
        raise ValueError('Unexpected minimum Android version')
    if not re.fullmatch('[0-9a-f]{64}', manifest.get('sha256', '')):
        raise ValueError('Invalid APK checksum')
    if not re.fullmatch('[0-9a-f]{40}', manifest.get('sourceCommit', '')):
        raise ValueError('Invalid source commit')
    if manifest.get('apkUrl') != f'https://github.com/{REPOSITORY}/releases/download/{tag}/{APK}':
        raise ValueError('APK URL is not this immutable release')
    return code


def inspect_candidate(folder):
    if folder.is_symlink() or not folder.is_dir() or set(p.name for p in folder.iterdir()) != set(FILES):
        raise ValueError('Release directory must contain exactly the three release assets')
    if any((folder / name).is_symlink() or not (folder / name).is_file() for name in FILES):
        raise ValueError('Release assets must be regular files')
    if not 0 < (folder / APK).stat().st_size <= MAX_APK or (folder / 'update.json').stat().st_size > 65536:
        raise ValueError('Release asset size is invalid')
    manifest = json.loads((folder / 'update.json').read_text())
    validate_manifest(manifest, folder.name)
    if sha256(folder / APK) != manifest['sha256']:
        raise ValueError('APK checksum mismatch')
    if (folder / 'SHA256SUMS').read_text() != manifest['sha256'] + '  ' + APK + '\n':
        raise ValueError('Checksum file mismatch')
    return manifest


def verify_apk(folder, manifest):
    sdk = Path(os.environ.get('ANDROID_HOME') or os.environ['ANDROID_SDK_ROOT']) / 'build-tools/35.0.0'
    pin = (ROOT / 'signing-certificate.sha256').read_text().strip().lower()
    if not re.fullmatch('[0-9a-f]{64}', pin):
        raise ValueError('Missing pinned app signing certificate')
    output = subprocess.check_output([str(sdk / 'apksigner'), 'verify', '--print-certs',
        '--min-sdk-version', '21', str(folder / APK)], text=True)
    signers = re.findall(r'Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]+)', output)
    if [s.lower() for s in signers] != [pin]:
        raise ValueError('APK was not signed by the original app key')
    badging = subprocess.check_output([str(sdk / 'aapt'), 'dump', 'badging', str(folder / APK)], text=True)
    package = re.search(r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'", badging, re.M)
    minimum = re.search(r"^sdkVersion:'(\d+)'", badging, re.M)
    if not package or package.groups() != ('com.garyai.weather', str(manifest['versionCode']), manifest['versionName']):
        raise ValueError('APK identity/version mismatch')
    if not minimum or minimum.group(1) != '21' or 'application-debuggable' in badging:
        raise ValueError('APK is incompatible or debuggable')


def api(path, allow_missing=False):
    process = subprocess.run(['gh', 'api', path], text=True, capture_output=True)
    if process.returncode:
        try:
            missing = str(json.loads(process.stdout).get('status')) == '404'
        except (ValueError, AttributeError):
            missing = False
        if allow_missing and missing:
            return None
        raise RuntimeError('GitHub API failed for ' + path + ': ' + process.stderr.strip())
    return json.loads(process.stdout)


def find_release(tag):
    # The authenticated list endpoint includes drafts, unlike published-tag lookups.
    for page in range(1, 101):
        releases = api(f'repos/{REPOSITORY}/releases?per_page=100&page={page}')
        matches = [release for release in releases if release['tag_name'] == tag]
        if len(matches) > 1:
            raise ValueError('Duplicate release tags require manual reconciliation')
        if matches:
            return matches[0]
        if len(releases) < 100:
            return None
    raise ValueError('Release listing exceeds the supported bound')


def published_code(release):
    assets = [a for a in release.get('assets', []) if a['name'] == 'update.json']
    expected = f"https://github.com/{REPOSITORY}/releases/download/{release['tag_name']}/update.json"
    if len(assets) != 1 or assets[0]['browser_download_url'] != expected:
        raise ValueError('Latest release has no unique expected update manifest')
    request = urllib.request.Request(expected, headers={'Accept': 'application/json', 'User-Agent': 'Gary-App-Publisher'})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read(65537)
    if len(body) > 65536:
        raise ValueError('Published manifest exceeds limit')
    code = json.loads(body).get('versionCode')
    if type(code) is not int or not 1 <= code <= 2100000000:
        raise ValueError('Latest release has invalid version code')
    return code


def verify_existing_assets(release, folder):
    names = set()
    for asset in release.get('assets', []):
        name = asset['name']
        if name not in FILES or name in names:
            raise ValueError('Existing release contains unexpected or duplicate assets')
        names.add(name)
        if asset.get('state') != 'uploaded':
            raise ValueError('Existing release has an incomplete asset; reconcile it before retrying')
        expected = sha256(folder / name)
        digest = asset.get('digest')
        if digest:
            if digest != 'sha256:' + expected:
                raise ValueError('Existing release asset differs; refusing overwrite')
        else:
            with tempfile.TemporaryDirectory(prefix='gary-asset-check-') as directory:
                subprocess.run(['gh', 'release', 'download', release['tag_name'], '--repo', REPOSITORY,
                    '--pattern', name, '--dir', directory], check=True)
                if sha256(Path(directory) / name) != expected:
                    raise ValueError('Existing release asset differs; refusing overwrite')
    return names


def newer_than_latest(code):
    latest = api(f'repos/{REPOSITORY}/releases/latest', allow_missing=True)
    if latest is None:
        return True
    previous = published_code(latest)
    if previous == code:
        raise ValueError('Another release already uses this Android version code')
    return code > previous


def publish(folder, manifest):
    tag = folder.name
    release = find_release(tag)
    existing = verify_existing_assets(release, folder) if release else set()
    if release and not release['draft']:
        if existing != set(FILES):
            raise ValueError('Published release is incomplete; manual reconciliation required')
        print('Already published and verified: ' + tag)
        return
    if not newer_than_latest(manifest['versionCode']):
        print('Skipping superseded staged version: ' + tag)
        return
    if release is None:
        notes = (f"Gary's AI App {manifest['versionName']}\n\n"
            'Download the APK on Android 5.0 or newer. Android asks you to approve installation.\n'
            'Source code is maintained in a separate private repository.\n\n'
            f"Built {manifest['buildTimestampUtc']}.\n")
        with tempfile.NamedTemporaryFile('w', suffix='.md') as body:
            body.write(notes)
            body.flush()
            subprocess.run(['gh', 'release', 'create', tag, '--repo', REPOSITORY, '--target', 'main',
                '--draft', '--title', "Gary's AI App " + manifest['versionName'], '--notes-file', body.name], check=True)
    missing = [str(folder / name) for name in FILES if name not in existing]
    if missing:
        subprocess.run(['gh', 'release', 'upload', tag, '--repo', REPOSITORY, *missing], check=True)
    draft = find_release(tag)
    if draft is None or verify_existing_assets(draft, folder) != set(FILES):
        raise ValueError('Release upload is incomplete')
    # Recheck after upload in case a maintainer published another version meanwhile.
    if not newer_than_latest(manifest['versionCode']):
        print('A newer release appeared; leaving this version as a draft: ' + tag)
        return
    subprocess.run(['gh', 'release', 'edit', tag, '--repo', REPOSITORY, '--draft=false', '--latest'], check=True)
    print('Published: ' + tag)


def main():
    if api('repos/' + REPOSITORY)['private']:
        raise ValueError('Distribution repository must be public')
    incoming = ROOT / 'incoming'
    if not incoming.is_dir():
        print('No staged releases')
        return
    candidates = [(path, inspect_candidate(path)) for path in incoming.iterdir()]
    candidates.sort(key=lambda pair: pair[1]['versionCode'])
    for folder, manifest in candidates:
        verify_apk(folder, manifest)
        publish(folder, manifest)


if __name__ == '__main__':
    main()
