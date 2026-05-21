#!/usr/bin/env python3
"""Run SSH/SCP operations for Orin/RK3588 cross-compilation workflows."""

from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import shutil
from pathlib import Path


def build_ssh_base(args: argparse.Namespace) -> list[str]:
    base = ["ssh", "-p", str(args.port), "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=10"]
    if args.key_path:
        base.extend(["-i", args.key_path])
    if args.user:
        base.append(f"{args.user}@{args.host}")
    else:
        base.append(args.host)
    return base


def build_scp_base(args: argparse.Namespace) -> list[str]:
    base = ["scp", "-P", str(args.port), "-o", "StrictHostKeyChecking=accept-new"]
    if args.key_path:
        base.extend(["-i", args.key_path])
    return base


def with_login_password(cmd: list[str], args: argparse.Namespace, *, dry_run: bool = False) -> list[str]:
    password = args.password or os.environ.get(args.password_env or "SSHPASS")
    if not password:
        return cmd
    if not dry_run and shutil.which("sshpass") is None:
        raise SystemExit("sshpass is required for password auth")
    if os.environ.get("SSHPASS") != password:
        os.environ["SSHPASS"] = password
    return ["sshpass", "-e", *cmd]


def run(cmd: list[str], *, input_text: str | None = None, dry_run: bool = False) -> None:
    printable = " ".join(shlex.quote(part) for part in cmd)
    if dry_run:
        print(printable)
        if input_text:
            print("[stdin omitted]")
        return
    subprocess.run(cmd, input=input_text, text=True, check=True)


def remote_command(args: argparse.Namespace, command: str, *, sudo: bool = False, dry_run: bool = False) -> None:
    ssh_cmd = build_ssh_base(args)
    ssh_cmd = with_login_password(ssh_cmd, args, dry_run=dry_run)
    if sudo:
        sudo_password = args.sudo_password or args.password or os.environ.get(args.sudo_password_env or args.password_env or "SSHPASS")
        if sudo_password:
            ssh_cmd.append(f"sudo -S bash -lc {shlex.quote(command)}")
            run(ssh_cmd, input_text=sudo_password + "\n", dry_run=dry_run)
        else:
            ssh_cmd.append(f"sudo -n bash -lc {shlex.quote(command)}")
            run(ssh_cmd, dry_run=dry_run)
    else:
        ssh_cmd.append(command)
        run(ssh_cmd, dry_run=dry_run)


def scp_upload(args: argparse.Namespace, local_path: Path, remote_path: str, dry_run: bool = False) -> None:
    scp_cmd = build_scp_base(args)
    scp_cmd = with_login_password(scp_cmd, args, dry_run=dry_run)
    scp_cmd.extend(["-r", str(local_path), f"{args.user}@{args.host}:{remote_path}"])
    run(scp_cmd, dry_run=dry_run)


def scp_download(args: argparse.Namespace, remote_path: str, local_path: Path, dry_run: bool = False) -> None:
    local_path.parent.mkdir(parents=True, exist_ok=True)
    scp_cmd = build_scp_base(args)
    scp_cmd = with_login_password(scp_cmd, args, dry_run=dry_run)
    scp_cmd.extend([f"{args.user}@{args.host}:{remote_path}", str(local_path)])
    run(scp_cmd, dry_run=dry_run)


def cmd_check(args: argparse.Namespace) -> None:
    remote_command(args, "uname -a; cat /etc/os-release; cat /etc/nv_tegra_release 2>/dev/null || true", dry_run=args.dry_run)


def cmd_pull_sysroot(args: argparse.Namespace) -> None:
    dirs = args.dirs or [
        "/usr/include",
        "/usr/lib/aarch64-linux-gnu",
        "/lib/aarch64-linux-gnu",
        "/usr/local/include",
        "/usr/local/lib",
        "/usr/share/pkgconfig",
        "/usr/lib/pkgconfig",
        "/usr/share/eigen3",
        f"/opt/ros/{args.ros}" if args.ros != "none" else "",
    ]
    dirs = [d for d in dirs if d]
    remote_tar = args.remote_tmp or "/tmp/sysroot.tar.gz"
    remote_dir_str = " ".join(shlex.quote(d) for d in dirs)
    command = f"tar czf {shlex.quote(remote_tar)} --warning=no-file-changed {remote_dir_str}"
    if args.sudo:
        remote_command(args, command, sudo=True, dry_run=args.dry_run)
    else:
        remote_command(args, command, dry_run=args.dry_run)
    scp_download(args, remote_tar, Path(args.output), dry_run=args.dry_run)
    cleanup = f"rm -f {shlex.quote(remote_tar)}"
    if args.sudo:
        remote_command(args, cleanup, sudo=True, dry_run=args.dry_run)
    else:
        remote_command(args, cleanup, dry_run=args.dry_run)


def cmd_push_install(args: argparse.Namespace) -> None:
    scp_upload(args, Path(args.local), args.remote, dry_run=args.dry_run)


def cmd_run(args: argparse.Namespace) -> None:
    remote_command(args, args.command, sudo=args.sudo, dry_run=args.dry_run)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Remote SSH/SCP helper for Orin/RK3588 workflows")
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--key-path")
    parser.add_argument("--password")
    parser.add_argument("--password-env", default="SSHPASS")
    parser.add_argument("--sudo-password")
    parser.add_argument("--sudo-password-env", default="SSHPASS")
    parser.add_argument("--dry-run", action="store_true")

    sub = parser.add_subparsers(dest="action", required=True)

    p = sub.add_parser("check")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("pull-sysroot")
    p.add_argument("--output", required=True)
    p.add_argument("--remote-tmp", default="/tmp/sysroot.tar.gz")
    p.add_argument("--ros", default="noetic")
    p.add_argument("--sudo", action="store_true", default=True)
    p.add_argument("--dirs", nargs="*", default=None)
    p.set_defaults(func=cmd_pull_sysroot)

    p = sub.add_parser("push-install")
    p.add_argument("--local", required=True)
    p.add_argument("--remote", required=True)
    p.set_defaults(func=cmd_push_install)

    p = sub.add_parser("run")
    p.add_argument("--command", required=True)
    p.add_argument("--sudo", action="store_true")
    p.set_defaults(func=cmd_run)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
