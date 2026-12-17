{
  description = "Certificate images with unique IDs and QR codes, plus a verification page";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f system nixpkgs.legacyPackages.${system});
      pythonFor = pkgs: pkgs.python3.withPackages (ps: [ ps.pillow ps.qrcode ]);
    in
    {
      # nix run . -- --config configs/demo.json examples/people.csv
      packages = forAllSystems (system: pkgs: {
        default = pkgs.writeShellApplication {
          name = "make-certificates";
          runtimeInputs = [ (pythonFor pkgs) ];
          text = ''exec python ${self}/make_certificates.py "$@"'';
        };
      });

      apps = forAllSystems (system: pkgs: {
        default = {
          type = "app";
          program = "${self.packages.${system}.default}/bin/make-certificates";
        };
      });

      # nix develop
      devShells = forAllSystems (system: pkgs: {
        default = pkgs.mkShell { packages = [ (pythonFor pkgs) ]; };
      });
    };
}
