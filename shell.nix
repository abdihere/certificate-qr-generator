# Without flakes: run `nix-shell` in this folder, then `python -m certqr ...`
{ pkgs ? import <nixpkgs> { } }:

pkgs.mkShell {
  packages = [
    (pkgs.python3.withPackages (ps: [ ps.pillow ps.qrcode ps.openpyxl ps.pytest ]))
  ];
}
