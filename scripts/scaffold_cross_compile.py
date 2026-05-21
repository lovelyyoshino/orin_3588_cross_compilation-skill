#!/usr/bin/env python3
"""Scaffold Orin/RK3588 aarch64 cross-compilation workspaces."""

from __future__ import annotations

import argparse
import textwrap
from pathlib import Path


def profile_name(platform: str, ubuntu: str, ros: str) -> str:
    os_tag = "ubuntu" + ubuntu.replace(".", "")
    if platform == "orin":
        board = "orin_jp5" if ubuntu == "20.04" else "orin_jp6"
        return f"{board}_{os_tag}_{ros}"
    return f"rk3588_{os_tag}_{ros}"


def default_toolchain(platform: str, ubuntu: str) -> tuple[str, str, str]:
    if platform == "orin" and ubuntu == "20.04":
        return ("toolchain/orin_jp5_gcc9", "aarch64-buildroot-linux-gnu-", "nvidia-bootlin-gcc9")
    if platform == "orin" and ubuntu == "22.04":
        return ("toolchain/orin_jp6_gcc11", "aarch64-buildroot-linux-gnu-", "nvidia-bootlin-gcc11")
    if ubuntu == "20.04":
        return ("/usr", "aarch64-linux-gnu-", "ubuntu-cross-gcc9-or-vendor")
    return ("/usr", "aarch64-linux-gnu-", "ubuntu-cross-gcc11-or-vendor")


def ros_path(ros: str) -> str:
    return "" if ros == "none" else f"/opt/ros/{ros}"


def parse_packages(raw: str) -> list[tuple[str, str]]:
    packages: list[tuple[str, str]] = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" in item:
            name, path = item.split(":", 1)
        elif "=" in item:
            name, path = item.split("=", 1)
        else:
            name, path = item, f"src/{item}"
        packages.append((name.strip(), path.strip()))
    return packages


def write(path: Path, content: str, force: bool) -> None:
    if path.exists() and not force:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(content).lstrip(), encoding="utf-8")


def env_file(profile: str, platform: str, ubuntu: str, ros: str) -> str:
    toolchain_dir, prefix, toolchain_name = default_toolchain(platform, ubuntu)
    toolchain_expr = toolchain_dir if toolchain_dir.startswith("/") else f"$CROSS_ROOT/{toolchain_dir}"
    ros_env = ""
    if ros == "noetic":
        ros_env = 'export ROS_PACKAGE_PATH="$CROSS_ROOT/src"\n'
    if ros == "humble":
        ros_env = 'export AMENT_PREFIX_PATH="$TARGET_SYSROOT/opt/ros/humble:$TARGET_OVERLAY"\n'
    return f"""
    # Generated cross-compilation profile: {profile}
    export CROSS_ROOT="${{CROSS_ROOT:-$(pwd)}}"
    export TARGET_PROFILE="{profile}"
    export TARGET_PLATFORM="{platform}"
    export TARGET_UBUNTU="{ubuntu}"
    export TARGET_ROS="{ros}"
    export TARGET_TOOLCHAIN="{toolchain_name}"
    export TARGET_SYSROOT="$CROSS_ROOT/sysroot_base/$TARGET_PROFILE"
    export TARGET_OVERLAY="$CROSS_ROOT/install/$TARGET_PROFILE"
    export TOOLCHAIN_DIR="{toolchain_expr}"
    export CROSS_COMPILE="$TOOLCHAIN_DIR/bin/{prefix}"
    export CC="${{CROSS_COMPILE}}gcc"
    export CXX="${{CROSS_COMPILE}}g++"
    export PATH="$TOOLCHAIN_DIR/bin:$PATH"

    export PKG_CONFIG_SYSROOT_DIR="$TARGET_SYSROOT"
    export PKG_CONFIG_PATH="$TARGET_OVERLAY/lib/pkgconfig:$TARGET_SYSROOT{ros_path(ros)}/lib/pkgconfig:$TARGET_SYSROOT/usr/lib/aarch64-linux-gnu/pkgconfig:$TARGET_SYSROOT/usr/share/pkgconfig:$TARGET_SYSROOT/usr/local/lib/pkgconfig"
    export CMAKE_PREFIX_PATH="$TARGET_OVERLAY:$TARGET_SYSROOT{ros_path(ros)}:$TARGET_SYSROOT/usr/local:$TARGET_SYSROOT/usr"
    {ros_env}
    """


def toolchain_file(profile: str, ros: str) -> str:
    rpath_ros = f'${{CMAKE_SYSROOT}}{ros_path(ros)}/lib' if ros != "none" else ""
    return f"""
    set(CMAKE_SYSTEM_NAME Linux)
    set(CMAKE_SYSTEM_PROCESSOR aarch64)
    set(CMAKE_LIBRARY_ARCHITECTURE aarch64-linux-gnu)

    set(CMAKE_SYSROOT $ENV{{TARGET_SYSROOT}})
    set(TARGET_OVERLAY $ENV{{TARGET_OVERLAY}})
    set(TOOLCHAIN_DIR $ENV{{TOOLCHAIN_DIR}})

    if(EXISTS "${{TOOLCHAIN_DIR}}/bin/aarch64-buildroot-linux-gnu-gcc")
      set(CMAKE_C_COMPILER "${{TOOLCHAIN_DIR}}/bin/aarch64-buildroot-linux-gnu-gcc")
      set(CMAKE_CXX_COMPILER "${{TOOLCHAIN_DIR}}/bin/aarch64-buildroot-linux-gnu-g++")
    else()
      set(CMAKE_C_COMPILER aarch64-linux-gnu-gcc)
      set(CMAKE_CXX_COMPILER aarch64-linux-gnu-g++)
    endif()

    set(CMAKE_FIND_ROOT_PATH
      ${{TARGET_OVERLAY}}
      ${{CMAKE_SYSROOT}}
      ${{CMAKE_SYSROOT}}{ros_path(ros)}
      ${{CMAKE_SYSROOT}}/usr/local
      ${{CMAKE_SYSROOT}}/usr
    )

    set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
    set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
    set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE BOTH)
    set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE BOTH)

    set(CMAKE_C_FLAGS "--sysroot=${{CMAKE_SYSROOT}} ${{CMAKE_C_FLAGS}}" CACHE STRING "" FORCE)
    set(CMAKE_CXX_FLAGS "--sysroot=${{CMAKE_SYSROOT}} ${{CMAKE_CXX_FLAGS}}" CACHE STRING "" FORCE)

    set(_AARCH64_LIB "${{CMAKE_SYSROOT}}/usr/lib/aarch64-linux-gnu")
    set(_USR_LIB "${{CMAKE_SYSROOT}}/usr/lib")
    set(_LOCAL_LIB "${{CMAKE_SYSROOT}}/usr/local/lib")
    set(_OVERLAY_LIB "${{TARGET_OVERLAY}}/lib")
    set(_ROS_LIB "{rpath_ros}")
    set(CMAKE_EXE_LINKER_FLAGS
      "--sysroot=${{CMAKE_SYSROOT}} -Wl,-rpath-link,${{_OVERLAY_LIB}},-rpath-link,${{_ROS_LIB}},-rpath-link,${{_AARCH64_LIB}},-rpath-link,${{_USR_LIB}},-rpath-link,${{_LOCAL_LIB}}"
      CACHE STRING "" FORCE)

    set(ENV{{PKG_CONFIG_SYSROOT_DIR}} "${{CMAKE_SYSROOT}}")
    set(ENV{{PKG_CONFIG_PATH}} "$ENV{{PKG_CONFIG_PATH}}")
    set(Python3_EXECUTABLE /usr/bin/python3)
    set(BUILD_TESTING OFF CACHE BOOL "")
    """


def extract_sysroot_script(ros: str) -> str:
    dirs = [
        "/usr/include",
        "/usr/lib/aarch64-linux-gnu",
        "/lib/aarch64-linux-gnu",
        "/usr/local/include",
        "/usr/local/lib",
        "/usr/share/pkgconfig",
        "/usr/lib/pkgconfig",
        "/usr/share/eigen3",
    ]
    if ros != "none":
        dirs.append(f"/opt/ros/{ros}")
    dirs_literal = "\n".join(f'  "{d}"' for d in dirs)
    return f"""
    #!/usr/bin/env bash
    set -euo pipefail

    HOST=""
    USER=""
    PASSWORD=""
    OUT="arch/sysroot.tar.gz"

    while [[ $# -gt 0 ]]; do
      case "$1" in
        --host) HOST="$2"; shift 2 ;;
        --user) USER="$2"; shift 2 ;;
        --password) PASSWORD="$2"; shift 2 ;;
        --output) OUT="$2"; shift 2 ;;
        *) echo "unknown arg: $1"; exit 1 ;;
      esac
    done

    test -n "$HOST" && test -n "$USER" && test -n "$PASSWORD"
    mkdir -p "$(dirname "$OUT")"

    ssh_exec() {{
      sshpass -p "$PASSWORD" ssh -o StrictHostKeyChecking=no "$USER@$HOST" "$@"
    }}

    DIRS=(
    {dirs_literal}
    )

    VERSION_INFO=$(ssh_exec "echo extract_time: $(date -Iseconds); uname -a; cat /etc/os-release; gcc --version | head -1; ldd --version | head -1; cat /etc/nv_tegra_release 2>/dev/null || true")
    echo "$VERSION_INFO"

    REMOTE_DIRS=""
    for d in "${{DIRS[@]}}"; do
      if ssh_exec "test -e $d"; then
        REMOTE_DIRS="$REMOTE_DIRS $d"
      fi
    done

    ssh_exec "echo '$VERSION_INFO' > /tmp/sysroot_version.txt"
    ssh_exec "echo '$PASSWORD' | sudo -S tar czf /tmp/sysroot.tar.gz --warning=no-file-changed /tmp/sysroot_version.txt $REMOTE_DIRS 2>/dev/null || true"
    sshpass -p "$PASSWORD" scp -o StrictHostKeyChecking=no "$USER@$HOST:/tmp/sysroot.tar.gz" "$OUT"
    ssh_exec "echo '$PASSWORD' | sudo -S rm -f /tmp/sysroot.tar.gz /tmp/sysroot_version.txt"
    """


def fix_symlinks_script() -> str:
    return """
    #!/usr/bin/env bash
    set -euo pipefail
    SYSROOT="${1:?sysroot path}"
    if command -v symlinks >/dev/null 2>&1; then
      symlinks -cr "$SYSROOT" || true
      exit 0
    fi
    while IFS= read -r link; do
      target="$(readlink "$link")"
      if [[ "$target" == /* ]]; then
        link_dir="$(dirname "$link")"
        rel_prefix="$(python3 -c "import os; print(os.path.relpath('$SYSROOT', '$link_dir'))")"
        ln -snf "${rel_prefix}${target}" "$link"
      fi
    done < <(find "$SYSROOT" -type l)
    """


def compile_script(profile: str, ros: str, packages: list[tuple[str, str]]) -> str:
    if ros == "humble":
        return (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            'ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"\n'
            f'source "$ROOT/profiles/{profile}.env"\n'
            'colcon build --merge-install --install-base "$TARGET_OVERLAY" "$@" --cmake-args \\\n'
            f'  -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/toolchain-{profile}.cmake" \\\n'
            "  -DCMAKE_BUILD_TYPE=Release \\\n"
            "  -DBUILD_TESTING=OFF\n"
        )
    package_lines = "\n".join(f'        build_pkg "{name}" "$ROOT/{path}"' for name, path in packages)
    if not package_lines:
        package_lines = '        for pkg in src/*; do [ -d "$pkg" ] && build_pkg "$(basename "$pkg")" "$pkg"; done'
    case_lines = ""
    for index, (pkg, _path) in enumerate(packages):
        deps = packages[: index + 1]
        dep_lines = "\n".join(f'        build_pkg "{dep_name}" "$ROOT/{dep_path}"' for dep_name, dep_path in deps)
        case_lines += f"""
      {pkg})
{dep_lines}
        ;;
"""
    return (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"\n'
        f'source "$ROOT/profiles/{profile}.env"\n'
        f'TOOLCHAIN_FILE="$ROOT/cmake/toolchain-{profile}.cmake"\n'
        'BUILD_ROOT="$ROOT/build/$TARGET_PROFILE"\n'
        'INSTALL_PREFIX="$TARGET_OVERLAY"\n'
        'PACKAGE="${1:-all}"\n\n'
        "build_pkg() {\n"
        '  local name="$1"\n'
        '  local src="$2"\n'
        '  local build="$BUILD_ROOT/$name"\n'
        '  cmake -S "$src" -B "$build" \\\n'
        '    -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN_FILE" \\\n'
        "    -DCMAKE_BUILD_TYPE=Release \\\n"
        '    -DCMAKE_INSTALL_PREFIX="$INSTALL_PREFIX" \\\n'
        '    -DCMAKE_PREFIX_PATH="$INSTALL_PREFIX;$CMAKE_PREFIX_PATH"\n'
        '  cmake --build "$build" -j"$(nproc)"\n'
        '  cmake --install "$build"\n'
        "}\n\n"
        'case "$PACKAGE" in\n'
        "  all)\n"
        f"{package_lines}\n"
        "    ;;\n"
        f"{case_lines}"
        '  *) build_pkg "$PACKAGE" "$ROOT/src/$PACKAGE" ;;\n'
        "esac\n"
    )


def dockerfile(profile: str, ubuntu: str, ros: str) -> str:
    base = "ubuntu:20.04" if ubuntu == "20.04" else "ubuntu:22.04"
    ros_install = ""
    if ros == "humble":
        ros_install = """
        RUN curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg && \
            echo "deb [arch=amd64 signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu jammy main" > /etc/apt/sources.list.d/ros2.list && \
            apt-get update && apt-get install -y --no-install-recommends ros-humble-ros-core && \
            rm -rf /var/lib/apt/lists/*
        """
    elif ros == "noetic":
        ros_install = """
        # ROS1 Noetic host build tools are intentionally not installed here by default.
        # For production, either install host catkin tools in this stage or use no-Docker
        # with a target sysroot that contains /opt/ros/noetic.
        """
    return f"""
    FROM {base} AS base
    ENV DEBIAN_FRONTEND=noninteractive
    RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake git curl wget ca-certificates python3 python3-pip \
        pkg-config symlinks file rsync gcc-aarch64-linux-gnu g++-aarch64-linux-gnu \
        && rm -rf /var/lib/apt/lists/*
    RUN pip3 install --no-cache-dir colcon-common-extensions vcstool "empy<4" numpy lark
    {ros_install}

    FROM base AS sysroot
    ENV TARGET_SYSROOT=/opt/sysroots/{profile}
    COPY arch/sysroot.tar.gz /tmp/sysroot.tar.gz
    COPY scripts/fix_sysroot_symlinks.sh /tmp/fix_sysroot_symlinks.sh
    RUN mkdir -p ${{TARGET_SYSROOT}} && \
        tar -xzf /tmp/sysroot.tar.gz -C ${{TARGET_SYSROOT}} && \
        bash /tmp/fix_sysroot_symlinks.sh ${{TARGET_SYSROOT}} && \
        rm -f /tmp/sysroot.tar.gz /tmp/fix_sysroot_symlinks.sh

    FROM sysroot AS builder
    WORKDIR /workspace
    ENV TARGET_SYSROOT=/opt/sysroots/{profile}
    COPY cmake /workspace/cmake
    COPY scripts /workspace/scripts
    CMD ["/bin/bash"]
    """


def makefile(profile: str, mode: str) -> str:
    docker_targets = ""
    if mode in {"docker", "both"}:
        docker_targets = (
            "\n"
            "docker-build:\n"
            f"\tdocker build -f docker/Dockerfile.{profile} -t {profile}-cross:latest .\n"
            "\n"
            "docker-run:\n"
            f"\tdocker run --rm -it -v \"$$(pwd)/src:/workspace/src\" -v \"$$(pwd)/install:/workspace/install\" {profile}-cross:latest\n"
        )
    return (
        f"PROFILE ?= {profile}\n\n"
        ".PHONY: setup-sysroot build clean docker-build docker-run\n\n"
        "setup-sysroot:\n"
        "\tmkdir -p sysroot_base/$(PROFILE)\n"
        "\ttar -xzf arch/sysroot.tar.gz -C sysroot_base/$(PROFILE)\n"
        "\tbash scripts/fix_sysroot_symlinks.sh sysroot_base/$(PROFILE)\n\n"
        "build:\n"
        "\tbash scripts/compile.sh\n\n"
        "clean:\n"
        "\trm -rf build/$(PROFILE) install/$(PROFILE)\n"
        f"{docker_targets}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--platform", choices=["orin", "rk3588"], required=True)
    parser.add_argument("--ubuntu", choices=["20.04", "22.04"], required=True)
    parser.add_argument("--ros", choices=["noetic", "humble", "none"], required=True)
    parser.add_argument("--mode", choices=["no-docker", "docker", "both"], required=True)
    parser.add_argument("--profile")
    parser.add_argument("--packages", default="", help="Comma-separated package order. Use name or name:path, e.g. twrt:src/twrt,LocUtils:src/loc_lib/LocUtils,msf_loc:src/loc_lib/msf_loc")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    out = Path(args.output)
    profile = args.profile or profile_name(args.platform, args.ubuntu, args.ros)
    packages = parse_packages(args.packages)
    for d in [
        "arch",
        "toolchain",
        "sysroot_base",
        "third_party_install",
        "cmake",
        "scripts",
        "profiles",
        "src",
        "build",
        "install",
        "logs",
    ]:
        (out / d).mkdir(parents=True, exist_ok=True)

    write(out / "profiles" / f"{profile}.env", env_file(profile, args.platform, args.ubuntu, args.ros), args.force)
    write(out / "cmake" / f"toolchain-{profile}.cmake", toolchain_file(profile, args.ros), args.force)
    write(out / "scripts" / "extract_sysroot.sh", extract_sysroot_script(args.ros), args.force)
    write(out / "scripts" / "fix_sysroot_symlinks.sh", fix_symlinks_script(), args.force)
    write(out / "scripts" / "compile.sh", compile_script(profile, args.ros, packages), args.force)
    write(out / "Makefile", makefile(profile, args.mode), args.force)

    if args.mode in {"docker", "both"}:
        write(out / "docker" / f"Dockerfile.{profile}", dockerfile(profile, args.ubuntu, args.ros), args.force)

    for script in ["extract_sysroot.sh", "fix_sysroot_symlinks.sh", "compile.sh"]:
        path = out / "scripts" / script
        mode = path.stat().st_mode
        path.chmod(mode | 0o755)

    print(f"created scaffold: {out}")
    print(f"profile: {profile}")
    print("next: place arch/sysroot.tar.gz, then run `make setup-sysroot`")


if __name__ == "__main__":
    main()
