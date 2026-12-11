#!/usr/bin/env python3
"""Prepare upstream releases in publication order."""
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

FLAKE = Path('flake.nix')
REPOSITORY = 'ahaan-shah/opentern'
ASSETS = ('opentern-x86_64-unknown-linux-gnu', 'opentern-aarch64-unknown-linux-gnu')

def run(*args):
    return subprocess.check_output(args, text=True).strip()

def releases():
    result = []
    page = 1

    while True:
        request = urllib.request.Request(
            f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=100&page={page}',
            headers={'Accept': 'application/vnd.github+json',
                     'Authorization': f'Bearer {os.environ["GH_TOKEN"]}',
                     'X-GitHub-Api-Version': '2022-11-28'},
        )

        with urllib.request.urlopen(request) as response:
            batch = json.load(response)

        if not batch:
            return result

        result.extend(r for r in batch if not r['draft'])
        page += 1

def main():
    contents = FLAKE.read_text()
    current = re.search(r'version = "([^"]+)";', contents).group(1)
    all_releases = releases()
    baseline = next((r for r in all_releases if r['tag_name'] == current), None)
    if baseline is None:
        raise RuntimeError(f'Current version {current} is not an upstream release')

    newer = sorted((r for r in all_releases if r['published_at'] > baseline['published_at']),
                   key=lambda r: (r['published_at'], r['id']))

    if not newer:
        print('No new releases')
        return

    prepared = Path('prepared-releases')
    prepared.mkdir()
    tags = []

    for release in newer:
        tag = release['tag_name']
        if (not re.fullmatch(r'v[0-9A-Za-z][0-9A-Za-z.+-]*', tag)
                or subprocess.run(['git', 'check-ref-format', f'refs/tags/{tag}'],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode):
            print(f'Skipping unsupported release tag: {tag!r}')
            continue

        assets = {asset['name']: asset for asset in release['assets']}
        missing = [name + '.tar.gz' for name in ASSETS if name + '.tar.gz' not in assets]
        if missing:
            print(f'Skipping {tag}: missing {", ".join(missing)}')
            continue

        candidate = contents

        try:
            for name in ASSETS:
                asset = assets[name + '.tar.gz']
                output = run('nix', 'store', 'prefetch-file', '--json', asset['browser_download_url'])
                digest = json.loads(output)['hash']
                pattern = r'(assetName = "' + re.escape(name) + r'";\s*hash = ")[^"]+(";)'
                candidate, count = re.subn(pattern, lambda m: m.group(1) + digest + m.group(2), candidate)
                if count != 1:
                    raise RuntimeError(f'Could not update hash for {name}')
        except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError) as error:
            print(f'Skipping {tag}: could not prefetch release assets: {error}')
            continue

        contents, count = re.subn(r'version = "[^"]+";', f'version = "{tag}";', candidate, count=1)
        if count != 1:
            raise RuntimeError('Could not update version')

        (prepared / f'{len(tags):06d}.nix').write_text(contents)
        tags.append(tag)

    if not tags:
        print('No usable releases')
        return

    (prepared / 'tags.txt').write_text(''.join(tag + '\n' for tag in tags))

    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print(f'count={len(tags)}', file=output)

if __name__ == '__main__':
    main()
