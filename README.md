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

For installation, add the flake to your configuration's inputs:

```nix
inputs.opentern.url = "github:weissmall/opentern-flake";
```

Pass `inputs` to your modules through `specialArgs` for NixOS or `extraSpecialArgs` for Home Manager. Then add the package to your NixOS configuration:

```nix
{ inputs, pkgs, ... }: {
  environment.systemPackages = [
    inputs.opentern.packages.${pkgs.stdenv.hostPlatform.system}.default
  ];
}
```

Or add it to your Home Manager configuration:

```nix
{ inputs, pkgs, ... }: {
  home.packages = [
    inputs.opentern.packages.${pkgs.stdenv.hostPlatform.system}.default
  ];
}
```

The release update workflow runs on a daily cron schedule, so packaged versions may lag behind upstream releases.

## Notice

This flake is tested locally, so it may not yet include every dependency. If something does not work, please open an issue.
