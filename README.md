# OpenTern flake

A Nix flake that packages the prebuilt Linux assets from [OpenTern releases](https://github.com/ahaan-shah/opentern/releases) for x86_64 and aarch64.

## Original project

[OpenTern](https://github.com/ahaan-shah/opentern)

![OpenTern trading terminal](assets/home-dark.webp)

## Usage

Run OpenTern with Nix flakes enabled:

```sh
nix run github:weissmall/opentern-flake
```

The release update workflow runs on a daily cron schedule, so packaged versions may lag behind upstream releases.
