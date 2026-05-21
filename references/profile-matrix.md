# Profile Matrix

Use this reference when selecting cross-compilation profiles.

## Orin

| Profile | Target | OS | ROS | Toolchain | Notes |
| --- | --- | --- | --- | --- | --- |
| `agx_orin_jp5_ubuntu2004_noetic` | AGX Orin / Orin NX JP5 | Ubuntu 20.04 | ROS1 Noetic | NVIDIA Bootlin GCC 9.3 | Good default for ROS1 legacy projects. |
| `orin_jp6_ubuntu2204_humble` | AGX Orin / Orin NX JP6 | Ubuntu 22.04 | ROS2 Humble | Bootlin GCC 11.3 or `gcc-aarch64-linux-gnu` | Good default for ROS2 projects. |
| `orin_jp6_ubuntu2204_noetic` | Orin JP6 | Ubuntu 22.04 | ROS1 Noetic | GCC 11 profile | Avoid unless the user accepts custom source maintenance. |

Version anchors:

- Jetson Linux R35.x commonly maps to Ubuntu 20.04, glibc 2.31, GCC 9 profile.
- Jetson Linux R36.x commonly maps to Ubuntu 22.04, glibc 2.35, GCC 11 profile.

## RK3588

| Profile | Target | OS | ROS | Toolchain | Notes |
| --- | --- | --- | --- | --- | --- |
| `rk3588_ubuntu2004_noetic` | RK3588 / RK3588S | Ubuntu 20.04 | ROS1 Noetic | vendor GCC 9 or Ubuntu cross GCC 9 | Extract board sysroot; include RGA/MPP/RKNN if used. |
| `rk3588_ubuntu2204_humble` | RK3588 / RK3588S | Ubuntu 22.04 | ROS2 Humble | vendor GCC 11 or Ubuntu cross GCC 11 | Prefer for modern ROS2 apps. |
| `rk3588_debian_custom` | RK3588 / RK3588S | Debian / vendor rootfs | custom | vendor SDK | Use exact vendor sysroot and runtime libs. |

## Mode Selection

Choose **no-Docker** when:

- The user wants minimal host setup.
- They are debugging third-party library compilation.
- They already have SDK/toolchain/sysroot tarballs.
- They need scripts that do not require Docker permissions.

Choose **Docker** when:

- The environment must be reproducible across a team or CI.
- ROS/OpenCV/PCL/GTSAM/RKNN/RKLLM dependencies are large.
- The build should not depend on host-installed packages.
- The user needs image export/import or object-storage sysroot downloads.

Choose **both** when:

- Starting a new platform port.
- The user wants host experiments first, then stable Docker packaging.
- The project will be maintained long term.

## Sysroot Extras

Orin extras:

- `cat /etc/nv_tegra_release`
- Jetson OpenCV under `/usr/lib/libopencv*.so*`, `/usr/lib/cmake/opencv4`, `/usr/include/opencv4`
- CUDA and TensorRT only when the application links them at build time
- ROS under `/opt/ros/noetic` or `/opt/ros/humble`

RK3588 extras:

- RGA: `librga.so*`, `rga.h`, vendor include directory
- MPP: `librockchip_mpp.so*`, MPP headers
- RKNN: `librknnrt.so*`, RKNN headers
- RKLLM: `librkllmrt.so*`, RKLLM headers and sample config
- GStreamer plugins when media pipelines are compiled or runtime-tested

## Verification Matrix

| Check | Host only | Needs target |
| --- | --- | --- |
| Toolchain exists | yes | no |
| Sysroot extracted | yes | no |
| CMake configure | yes | no |
| Binary architecture via `file` / `readelf` | yes | no |
| `ldd` complete against target runtime | partial | yes |
| ROS node launch | no | yes |
| CUDA/RKNN/RKLLM runtime inference | no | yes |
