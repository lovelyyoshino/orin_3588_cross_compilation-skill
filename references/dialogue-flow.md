# Dialogue Flow

Use this reference when the user wants guided multi-turn setup, says “对话选择”, says “自动化”, or has not decided between Docker and no-Docker.

## State Machine

The flow should move through these states in order. If `.cross_compile/session.yaml` already exists, load it first and skip states that are already complete.

1. Resume from saved session
2. Target profile
3. Build mode
4. Remote access
5. Inputs and package order
6. Plan and execute

Never ask for later-state details before earlier-state details are known.

## Turn 1: Target Profile

Ask one concise question:

```text
你要适配哪类目标？可选：Orin Ubuntu20 ROS1 Noetic、Orin Ubuntu22 ROS2 Humble、RK3588 Ubuntu20、RK3588 Ubuntu22、自定义。
```

Map the answer to `references/profile-matrix.md`.

## Turn 2: Build Mode

Ask one concise question:

```text
你希望走哪条路线？可选：no-Docker 宿主机交叉编译、Docker 镜像交叉编译、两者都生成。
```

Default to `both` when the user wants reusable docs, CI-ready output, or long-term maintenance.

## Turn 3: Remote Access

If the user selected `no-docker`, `both`, or asks for automatic copy/deploy, ask for remote access details. Treat “我不想自己操作”, “远程 ssh”, “scp 回传”, and “全部自动化” as signals that remote automation is required.

Ask only missing fields, one short message at a time:

```text
目标机的 SSH 信息是什么？请给我 host、user、port、认证方式（key 或 password）。
```

If `password` auth is chosen, ask separately for a transient password or `SSHPASS` env name. Do not persist the password into git files.

If `key` auth is chosen, ask for the private key path and whether it needs a passphrase.

Also ask for:

- remote workdir
- deploy target path
- whether sudo is needed for sysroot extraction
- whether the target can be used for smoke tests

When enough fields are known, run `scripts/remote_ops.py check` before any sysroot pull or deployment. Do not ask the user to manually run `ssh`, `scp`, or `tar` when the helper script can perform the action.

## Turn 4: Inputs

Ask only missing artifact questions:

```text
你现在有什么输入？可选：目标机 SSH、已有 sysroot.tar.gz、厂商 SDK/toolchain、已有 Dockerfile、已有 CMake/ROS 工程。
```

If SSH is available, prefer automatic extraction and deployment. If tarballs already exist, skip SSH extraction and go straight to workspace generation.

If a ROS1/catkin project has dependency order, ask for package order. Example:

```text
包的编译顺序是什么？例如 twrt -> LocUtils -> msf_loc。也可以给路径：twrt:src/twrt,LocUtils:src/loc_lib/LocUtils。
```

## Turn 5: Execution Plan

Before changing files, summarize:

- profile
- mode
- remote access status
- toolchain source
- sysroot source
- package order
- workspace root
- files to create
- remote operations to run
- verification that still requires target hardware

Then implement.

When SSH is available, the preferred execution chain is:

```text
check -> pull-sysroot -> repair-sysroot -> scaffold/update -> build -> push-install -> smoke-test
```

## Session State

Persist the latest decisions in `.cross_compile/session.yaml`:

```yaml
platform: orin
profile: agx_orin_jp5_ubuntu2004_noetic
mode: no-docker
target_os: ubuntu20.04
ros: noetic
toolchain: nvidia-bootlin-gcc9
sysroot_source: ssh
ssh:
  host: 192.168.1.10
  user: orin
  port: 22
  auth: password
  password_env: SSHPASS
  sudo: password
  remote_workdir: /home/orin/cross_compile_ws
  deploy_path: /home/orin/cross_compile_ws/install
sysroot:
  tarball: arch/sysroot.tar.gz
  metadata: arch/sysroot.version.txt
packages:
  - twrt
  - LocUtils
  - msf_loc
```

On later turns, read this file first and ask only for fields that are missing or changed.
