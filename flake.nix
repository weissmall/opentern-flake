{
  description = "Opentern trading terminal";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
    in
    {
      packages = nixpkgs.lib.genAttrs systems (
        system:
        let
          pkgs = import nixpkgs { inherit system; };
          baseUrl = "https://github.com/ahaan-shah/opentern/releases/download";
          version = "v0.3.17";
          release =
            {
              x86_64-linux = {
                arch = "x86_64";
                assetName = "opentern-x86_64-unknown-linux-gnu";
                hash = "sha256-8XqvnhmgbCc35HpJ2F5bFVA0j+z9RlUf1CCHACyiYdY=";
              };
              aarch64-linux = {
                arch = "arm64";
                assetName = "opentern-aarch64-unknown-linux-gnu";
                hash = "sha256-C6YVTxF2VwCs8tQhrBm526v/2spltsDV842jF7gRrTk=";
              };
            }
            .${system};

          opentern = pkgs.stdenv.mkDerivation {
            pname = "opentern";
            inherit version;

            src = pkgs.fetchurl {
              url = "${baseUrl}/${version}/${release.assetName}.tar.gz";
              inherit (release) hash;
            };

            nativeBuildInputs = with pkgs; [
              autoPatchelfHook
              makeWrapper
            ];

            buildInputs = with pkgs; [
              stdenv.cc.cc.lib
              libglvnd
              vulkan-loader
              wayland
              libxkbcommon
              libxcb
            ];

            sourceRoot = ".";
            dontBuild = true;
            dontStrip = true;

            installPhase = ''
              runHook preInstall

              install -Dm755 ${release.assetName}/opentern "$out/bin/opentern"

              install -Dm644 ${release.assetName}/opentern.desktop "$out/share/applications/opentern.desktop"
              substituteInPlace "$out/share/applications/opentern.desktop" \
                --replace-fail 'Exec=opentern' "Exec=$out/bin/opentern"

              install -Dm644 ${release.assetName}/opentern.svg "$out/share/pixmaps/opentern.svg"
              install -Dm644 ${release.assetName}/opentern-16.svg "$out/share/pixmaps/opentern-16.svg"
              install -Dm644 ${release.assetName}/opentern-24.svg "$out/share/pixmaps/opentern-24.svg"

              install -Dm644 -t "$out/share/licenses/opentern" ${release.assetName}/LICENSE
              install -Dm644 -t "$out/share/licenses/opentern" ${release.assetName}/THIRD-PARTY-LICENSES.txt

              wrapProgram $out/bin/opentern \
                --prefix LD_LIBRARY_PATH : "${
                  pkgs.lib.makeLibraryPath [
                    pkgs.libglvnd
                    pkgs.vulkan-loader
                    pkgs.wayland
                    pkgs.libxkbcommon
                    pkgs.libxcb
                  ]
                }:/run/opengl-driver/lib"

              runHook postInstall
            '';

            meta = {
              description = "Open-source TradingView alternative";
              homepage = "https://github.com/ahaan-shah/opentern";
              license = pkgs.lib.licenses.gpl3Only;
              platforms = systems;
              mainProgram = "opentern";
            };
          };
        in
        {
          inherit opentern;
          default = opentern;
        }
      );
    };
}
