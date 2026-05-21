---
name: orin-3588-cross-compilation
description: Use when building or adapting cross-compilation environments for NVIDIA Jetson Orin or Rockchip RK3588, including Docker or host SDK workflows, sysroot extraction and repair, SSH/SCP automation, ROS1/ROS2, CMake toolchains, third-party overlays, RKNN/RKLLM integration, and multi-turn route selection.
---

# Orin / RK3588 Cross Compilation

Repository: https://github.com/lovelyyoshino/orin_3588_cross_compilation-skill.git

Use this skill to guide an agent through Orin and RK3588 cross-compilation setup. Support both Codex and Claude Code by using normal files, shell commands, Python scripts, and Markdown. Do not rely on product-specific APIs.

When starting a guided setup, briefly tell the user that this skill capability is available and provide the repository link above, then move into the target/mode/remote selection flow.

## Core Rule

Match the **target runtime**, not just `aarch64`.

Always identify:

- Target board: AGX Orin, Orin NX, RK3588, RK3588S.
- Target OS: Ubuntu 20.04, Ubuntu 22.04, Debian, Yocto, Buildroot.
- Runtime stack: L4T/JetPack for Orin, vendor BSP for RK3588.
- ROS version: ROS1 Noetic, ROS2 Humble, or none.
- Build mode: no-Docker host SDK, Docker, or both.
- Required hardware libraries: CUDA/L4T, OpenCV, PCL, Livox, RKNN, RKLLM, RGA, MPP.

Never install cross-built libraries into host `/usr`, `/usr/local`, or `/opt/ros`. Keep SDKs, sysroots, overlays, generated scripts, models, and Docker contexts inside the project or a dedicated workspace such as `~/cross_compile_sdks/<project>/`.

## Multi-Turn Dialogue

If required facts are missing, ask up to three concise questions and wait. Prefer choices.

Ask in this order:

1. **Target profile**: Orin Ubuntu20 ROS1 Noetic, Orin Ubuntu22 ROS2 Humble, RK3588 Ubuntu20, RK3588 Ubuntu22, or custom.
2. **Build mode**: no-Docker host SDK, Docker image, or both.
3. **Available artifacts**: target SSH access, sysroot tarball, vendor SDK/toolchain, existing Dockerfile, existing CMake project.

After the user answers, record decisions in `.cross_compile/session.yaml` or an equivalent project-local file:

```yaml
platform: orin
target_os: ubuntu20.04
ros: noetic
mode: no-docker
toolchain: nvidia-bootlin-gcc9
sysroot_source: ssh
target_host: null
```

Continue in later turns from this file when present.

Read `references/dialogue-flow.md` when the user wants a guided multi-turn setup, says “对话选择”, or has not yet decided between Docker and no-Docker.

Read `references/remote-automation.md` when the user wants SSH/SCP automation, remote sysroot extraction, install deployment, or smoke tests on a target board.

## Execution Spine

When the user wants a real implementation instead of a discussion, follow this order:

1. Load the current session state if `.cross_compile/session.yaml` exists.
2. Resolve target profile and build mode.
3. Resolve remote access only if SSH/SCP automation or target-side extraction is needed.
4. If SSH is available, use `scripts/remote_ops.py check` before asking the user to run any remote command manually.
5. Pull or unpack the sysroot, then repair absolute symlinks, `.pc` paths, `.cmake` paths, and save version metadata.
6. If generating a new workspace, call `scripts/scaffold_cross_compile.py` with the resolved profile, mode, ROS version, and package order.
7. If the user wants automatic pull/push, use `scripts/remote_ops.py pull-sysroot` and `scripts/remote_ops.py push-install`.
8. Keep secrets out of disk files and out of git.
9. Finish with the exact commands used, files changed, and remaining hardware-dependent checks.

## Profile Selection

Read `references/profile-matrix.md` when choosing toolchains, ROS combinations, or Docker base images.

Default mappings:

- Orin JP5 / L4T 35.x / Ubuntu 20.04: Bootlin GCC 9.3, glibc 2.31, ROS1 Noetic.
- Orin JP6 / L4T 36.x / Ubuntu 22.04: Bootlin GCC 11.3 or Ubuntu GCC 11 cross, ROS2 Humble.
- RK3588 Ubuntu 20.04: GCC 9-compatible toolchain, board sysroot, ROS1 Noetic if ROS is used.
- RK3588 Ubuntu 22.04: GCC 11-compatible toolchain, board sysroot, ROS2 Humble if ROS is used.

Warn before mixing ROS1 Noetic with Ubuntu 22.04. Treat it as a custom source-maintenance route, not the default.

## No-Docker Workflow

Use for direct host cross-compilation.

1. Create an isolated workspace:

```bash
mkdir -p cross_sdk/{downloads,toolchain,sysroot,third_party_src,third_party_install,cmake,script,build,install,logs}
```

2. Download or locate the matching toolchain.
3. Extract sysroot from the target board or vendor rootfs into `sysroot/<profile>`.
4. If SSH is available, run `scripts/remote_ops.py check` first and pull the sysroot automatically.
5. Repair absolute symlinks and absolute paths in `.cmake` and `.pc` files.
6. Generate `env-<profile>.sh`, `cmake/toolchain-<profile>.cmake`, and build scripts.
7. Build third-party libraries into `third_party_install/<profile>`, not host `/usr/local`.
8. Build the application and deploy `install/<profile>` to the target.

For a new scaffold, run:

```bash
python scripts/scaffold_cross_compile.py \
  --output ./cross_sdk \
  --platform orin \
  --ubuntu 20.04 \
  --ros noetic \
  --mode no-docker \
  --packages twrt:src/twrt,LocUtils:src/loc_lib/LocUtils,msf_loc:src/loc_lib/msf_loc
```

## Docker Workflow

Use for reproducible team or CI builds.

1. Keep Docker context in the project, not system paths.
2. Use an x86 base image matching target Ubuntu when doing pure cross-compilation.
3. Add the aarch64 toolchain in the base stage.
4. Add target sysroot tarballs in the sysroot stage.
5. Repair symlinks, `.cmake`, and `.pc` paths inside the image.
6. Add builder scripts and CMake toolchain file.
7. Mount only source/output directories at runtime.
8. If remote SSH is available, use `scripts/remote_ops.py` to pull/push artifacts so the user does not need to copy them manually.

Prefer three stages: `base`, `sysroot`, `builder`.

For Orin ROS2, mirror the pattern from `orin_cross_compile_ws`: target native setup, sysroot extraction, extra CMake config extraction, OpenCV extraction, path repair, then `compile.sh`.

## Sysroot Rules

Extract at least:

```text
/usr/include
/usr/lib/aarch64-linux-gnu
/lib/aarch64-linux-gnu
/usr/local/include
/usr/local/lib
/usr/share/pkgconfig
/usr/lib/pkgconfig
/usr/share/eigen3
/opt/ros/<distro>
```

For Orin, also capture Jetson-native OpenCV if installed under `/usr/lib/libopencv*.so*` and `/usr/lib/cmake/opencv4`.

For RK3588, also capture RGA, MPP, RKNN, RKLLM, GStreamer plugins, and vendor OpenCV if used.

Always save version metadata: board, L4T/BSP, Ubuntu/Debian version, kernel, GCC, glibc, ROS distro, OpenCV, PCL, CUDA/RKNN/RKLLM versions.

After extraction, always complete these three hygiene steps before building:

1. Repair absolute symlinks such as `/lib/aarch64-linux-gnu/libm.so.6` so they resolve inside the sysroot.
2. Repair absolute paths in `.pc` and `.cmake` files so CMake/pkg-config do not resolve host `/usr/lib` or `/usr/local`.
3. Store metadata next to the sysroot tarball and inside the unpacked sysroot so Docker image tags and release artifacts can be traced back to the target board version.

## CMake Rules

Use a toolchain file. Set:

- `CMAKE_SYSTEM_NAME Linux`
- `CMAKE_SYSTEM_PROCESSOR aarch64`
- `CMAKE_SYSROOT`
- target compiler
- `CMAKE_FIND_ROOT_PATH`
- `CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER`
- `CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY`
- `CMAKE_FIND_ROOT_PATH_MODE_INCLUDE BOTH`
- `CMAKE_FIND_ROOT_PATH_MODE_PACKAGE BOTH` or `ONLY`, depending on ROS build tool needs.

Keep host tools executable on x86, but target libraries from sysroot.

## ROS Rules

For ROS1 Noetic:

- Prefer Orin/RK3588 Ubuntu 20.04.
- Build dependent packages in order when package configs are generated during install.
- Example order: `twrt -> LocUtils -> msf_loc`.
- Pass package order to scaffold scripts with `--packages twrt,LocUtils,msf_loc` when known.

For ROS2 Humble:

- Prefer Orin/RK3588 Ubuntu 22.04.
- Use `colcon build` with `--cmake-args -DCMAKE_TOOLCHAIN_FILE=...`.
- Use host ROS2 tools for Python/message generation while target libraries come from sysroot.

## RKLLM / RKNN Integration

Treat model conversion as a delivery stage, not ordinary C++ cross-compilation.

- Run RKLLM-Toolkit or RKNN-Toolkit in an isolated x86 Python environment.
- Put runtime headers and libraries into `third_party_install/<profile>` or sysroot overlay.
- Keep `.rkllm` / `.rknn` models under `models/<profile>/<model>/<version>`.
- Smoke test runtime on RK3588 before integrating into ROS nodes.

## Verification

Before saying the environment works, run relevant checks:

```bash
file install/**/* 2>/dev/null | head
readelf -h path/to/binary | grep Machine
readelf -d path/to/binary | grep NEEDED
```

On target:

```bash
ldd path/to/binary | grep "not found" && exit 1 || true
source install/setup.bash 2>/dev/null || source install/setup.sh 2>/dev/null || true
```

Report what was verified and what still requires target hardware.

## Remote Automation

When SSH details are known, do not ask the user to manually run `ssh`, `scp`, or `tar` steps.

Ask for missing connection details in the dialogue flow, then execute the operations directly. Prefer key auth; if the user supplies a password, keep it transient or in `SSHPASS` and never write it to `.cross_compile/session.yaml`.

Use the remote helper script:

```bash
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS check
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS pull-sysroot --output arch/sysroot.tar.gz --ros noetic
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS push-install --local install/<profile> --remote /home/user/cross_compile_ws/install/<profile>
```

If the user gives a password, keep it transient and pass it through `SSHPASS` or equivalent environment variable instead of writing it into files.

## Output Contract

When finished, provide:

- Selected profile and why.
- Files created or changed.
- How to extract or place sysroot.
- How to build.
- How to deploy.
- Verification commands and results.
- Remaining hardware-dependent checks.
