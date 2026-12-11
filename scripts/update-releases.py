#!/usr/bin/env python3
"""Prepare the next upstream release in publication order."""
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
    release = newer[0]
    tag = release['tag_name']
    if not re.fullmatch(r'v[0-9A-Za-z][0-9A-Za-z.+-]*', tag):
        raise RuntimeError(f'Unexpected release tag: {tag!r}')
    assets = {asset['name']: asset for asset in release['assets']}
    for name in ASSETS:
        asset = assets.get(name + '.tar.gz')
        if not asset:
            raise RuntimeError(f'{tag} is missing {name}.tar.gz')
        output = run('nix', 'store', 'prefetch-file', '--json', asset['browser_download_url'])
        digest = json.loads(output)['hash']
        pattern = r'(assetName = "' + re.escape(name) + r'";\s*hash = ")[^"]+(";)'
        contents, count = re.subn(pattern, lambda m: m.group(1) + digest + m.group(2), contents)
        if count != 1:
            raise RuntimeError(f'Could not update hash for {name}')
    contents, count = re.subn(r'version = "[^"]+";', f'version = "{tag}";', contents, count=1)
    if count != 1:
        raise RuntimeError('Could not update version')
    FLAKE.write_text(contents)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print(f'tag={tag}', file=output)
        print(f'more={str(len(newer) > 1).lower()}', file=output)


if __name__ == '__main__':
    main()
