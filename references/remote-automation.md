# Remote Automation

Use this reference when the user wants Codex to connect to a Jetson Orin or RK3588 target and perform SSH or SCP operations automatically.

Core rule: if the user gave enough SSH information, do not make them manually copy sysroot tarballs, build outputs, or install folders. Execute the SSH/SCP steps with the helper script and report what happened.

## Authentication

Prefer SSH keys.

Use password auth only when the user explicitly gives a transient password and no key is available.

Never write the password into the repository, session file, or generated markdown. Keep it in process memory or an environment variable such as `SSHPASS`.

If password auth is used, install `sshpass` on the host machine that runs the automation script.

## Required Fields

Collect these before running remote operations:

- `host`
- `user`
- `port`
- `auth` = `key` or `password`
- `key_path` if key auth is used
- `password_env` or transient password if password auth is used
- `remote_workdir`
- `deploy_path`
- `sudo` mode: `nopasswd`, `password`, or `root`

Ask only for missing fields. If the user supplies a password in chat, treat it as transient input and do not persist it.

## Common Actions

### Check SSH

Verify connectivity and print the board identity:

```bash
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS check
```

### Pull Sysroot

Use a remote tarball, then copy it back:

```bash
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS pull-sysroot --output arch/sysroot.tar.gz --ros noetic
```

After pulling, repair the sysroot locally:

- absolute symlinks must resolve inside the sysroot;
- `.pc` files must not send pkg-config to host `/usr/lib`;
- `.cmake` files must not point CMake at host `/usr/local` or `/opt/ros`;
- version metadata must be stored next to the tarball and inside the unpacked sysroot.

Save at least: board, kernel, OS release, L4T/BSP version, GCC, glibc, ROS distro, OpenCV/PCL, CUDA or RKNN/RKLLM versions when present.

### Push Install

Copy the local `install/<profile>` back to the target:

```bash
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS push-install --local install/<profile> --remote /home/user/cross_compile_ws/install/<profile>
```

### Smoke Test

Run a target-side verification after deployment:

```bash
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS run --command 'cd /home/user/cross_compile_ws && source install/setup.bash && ldd install/lib/<pkg>/<bin> | grep "not found"'
```

## Session Fields

Keep remote state in `.cross_compile/session.yaml`, but exclude secrets.

Example:

```yaml
ssh:
  host: 192.168.1.10
  user: orin
  port: 22
  auth: password
  password_env: SSHPASS
  sudo: password
  remote_workdir: /home/orin/cross_compile_ws
  deploy_path: /home/orin/cross_compile_ws/install
```

## Execution Order

If SSH is available, prefer this order:

1. `check`
2. `pull-sysroot`
3. `fix-sysroot`
4. `build`
5. `push-install`
6. `smoke-test`

If SSH is not available, switch to offline tarball mode and skip remote actions.
