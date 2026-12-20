{
  description = "certqr: certificate images with unique IDs and QR codes, plus a static verification website";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f system nixpkgs.legacyPackages.${system});
    in
    {
      # nix run github:abdihere/certificate-qr-generator -- init myevent
      packages = forAllSystems (system: pkgs: rec {
        certqr = pkgs.python3Packages.buildPythonApplication {
          pname = "certqr";
          version = "1.1.0";
          pyproject = true;
          src = self;
          build-system = [ pkgs.python3Packages.setuptools ];
          dependencies = with pkgs.python3Packages; [ pillow qrcode openpyxl ];
          nativeCheckInputs = [ pkgs.python3Packages.pytestCheckHook ];
          pythonImportsCheck = [ "certqr" ];
          meta = {
            description = "Certificate images with unique IDs and QR codes, plus a static verification website";
            homepage = "https://github.com/abdihere/certificate-qr-generator";
            license = pkgs.lib.licenses.mit;
            mainProgram = "certqr";
          };
        };
        default = certqr;
      });

      apps = forAllSystems (system: pkgs: {
        default = {
          type = "app";
          program = "${self.packages.${system}.default}/bin/certqr";
        };
      });

      # nix develop  ->  python -m certqr ..., pytest
      devShells = forAllSystems (system: pkgs: {
        default = pkgs.mkShell {
          packages = [ (pkgs.python3.withPackages (ps: [ ps.pillow ps.qrcode ps.openpyxl ps.pytest ])) ];
        };
      });
    };
}
