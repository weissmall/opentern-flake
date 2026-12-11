#!/usr/bin/env python3
"""Build and publish upstream releases in publication order."""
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
    for release in newer:
        tag = release['tag_name']
        if not re.fullmatch(r'v[0-9A-Za-z][0-9A-Za-z.+-]*', tag):
            raise RuntimeError(f'Unexpected release tag: {tag!r}')
        assets = {asset['name']: asset for asset in release['assets']}
        hashes = []
        for name in ASSETS:
            asset = assets.get(name + '.tar.gz')
            if not asset:
                raise RuntimeError(f'{tag} is missing {name}.tar.gz')
            output = run('nix', 'store', 'prefetch-file', '--json', asset['browser_download_url'])
            hashes.append(json.loads(output)['hash'])
        contents, count = re.subn(r'version = "[^"]+";', f'version = "{tag}";', contents, count=1)
        if count != 1:
            raise RuntimeError('Could not update version')
        for name, digest in zip(ASSETS, hashes):
            pattern = r'(assetName = "' + re.escape(name) + r'";\s*hash = ")[^"]+(";)'
            contents, count = re.subn(pattern, lambda m: m.group(1) + digest + m.group(2), contents)
            if count != 1:
                raise RuntimeError(f'Could not update hash for {name}')
        FLAKE.write_text(contents)
        for system in ('x86_64-linux', 'aarch64-linux'):
            subprocess.run(['nix', 'build', f'.#packages.{system}.default', '--no-link'], check=True)
        subprocess.run(['git', 'add', 'flake.nix'], check=True)
        subprocess.run(['git', 'commit', '-m', f'chore: update opentern to {tag}'], check=True)
        subprocess.run(['git', 'tag', tag], check=True)
        subprocess.run(['git', 'push', '--atomic', 'origin', 'HEAD:' + os.environ['TARGET_BRANCH'],
                        'refs/tags/' + tag], check=True)


if __name__ == '__main__':
    main()
