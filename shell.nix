# NixOS / Nix: run `nix-shell` in this folder, then use python as normal.
{ pkgs ? import <nixpkgs> { } }:

pkgs.mkShell {
  packages = [
    (pkgs.python3.withPackages (ps: [ ps.pillow ps.qrcode ]))
  ];
}
