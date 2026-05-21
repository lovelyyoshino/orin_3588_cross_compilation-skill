# Orin / RK3588 Cross Compilation Skill

我们提供这套 **Orin / RK3588 交叉编译 skill 能力**，仓库地址：

https://github.com/lovelyyoshino/orin_3588_cross_compilation-skill.git

这套内容面向 **NVIDIA Jetson Orin** 和 **Rockchip RK3588**，覆盖：

- Docker 交叉编译
- 宿主机 no-Docker 交叉编译
- ROS1 Noetic / ROS2 Humble
- sysroot 提取、修复、版本留痕
- SSH / SCP 自动化
- RKNN / RKLLM 运行时集成
- 多轮对话式流程选择

## 适合谁

- 想在 x86 主机上给 Orin 或 RK3588 做 aarch64 交叉编译的人
- 想把 sysroot、toolchain、CMake、ROS、Docker 做成可复现流程的人
- 想让 Codex 或 Claude Code 自动生成工程骨架、拉取 sysroot、回传产物的人

## 支持矩阵

| 目标 | 推荐系统 | 推荐 ROS | 推荐工具链 | 典型路线 |
| --- | --- | --- | --- | --- |
| AGX Orin / Orin NX JP5 | Ubuntu 20.04 | ROS1 Noetic | NVIDIA Bootlin GCC 9.3 | no-Docker 或 Docker |
| AGX Orin / Orin NX JP6 | Ubuntu 22.04 | ROS2 Humble | GCC 11 级别工具链 | Docker 或 both |
| RK3588 / RK3588S | Ubuntu 20.04 | ROS1 Noetic 或 none | vendor GCC 9 / Ubuntu cross GCC 9 | no-Docker |
| RK3588 / RK3588S | Ubuntu 22.04 | ROS2 Humble 或 none | vendor GCC 11 / Ubuntu cross GCC 11 | Docker 或 both |

## 怎么用

在 Codex 或 Claude Code 里直接说：

```text
Use $orin-3588-cross-compilation to help me choose and generate an Orin or RK3588 cross-compilation workflow.
```

更具体一点：

```text
Use $orin-3588-cross-compilation to set up AGX Orin Ubuntu 20.04 ROS1 Noetic with SSH sysroot extraction.
```

## 推荐流程

1. 先选目标 profile
2. 再选 Docker / no-Docker
3. 如需自动化，补 SSH 信息
4. 自动拉 sysroot 或使用已有 tarball
5. 生成 `env-*.sh`、`toolchain.cmake`、构建脚本
6. 必要时自动 `scp` 回传 `install/`
7. 做 `ldd`、`readelf`、目标机 smoke test

如果已经有目标机 SSH 权限，推荐的自动化链路是：

```text
check -> pull-sysroot -> repair-sysroot -> scaffold/update -> build -> push-install -> smoke-test
```

如果没有目标机在线，也可以使用离线 tarball：把 `sysroot.tar.gz`、vendor SDK、toolchain 放进独立工作区，再走本地 no-Docker 或 Docker 构建。

## 目录说明

- `SKILL.md` - 供模型读取的主指令
- `references/dialogue-flow.md` - 多轮问答状态机
- `references/profile-matrix.md` - profile / toolchain / ROS 对照表
- `references/remote-automation.md` - SSH / SCP 自动化约定
- `scripts/scaffold_cross_compile.py` - 生成工程骨架
- `scripts/remote_ops.py` - SSH / SCP / smoke test 辅助

## 生成工程

示例：

```bash
python scripts/scaffold_cross_compile.py \
  --output ./cross_sdk \
  --platform orin \
  --ubuntu 20.04 \
  --ros noetic \
  --mode no-docker \
  --packages twrt:src/twrt,LocUtils:src/loc_lib/LocUtils,msf_loc:src/loc_lib/msf_loc
```

## 远程自动化

SSH 可用时，优先让工具帮你做这些事：

```bash
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS check
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS pull-sysroot --output arch/sysroot.tar.gz --ros noetic
python scripts/remote_ops.py --host <HOST> --user <USER> --password-env SSHPASS push-install --local install/<profile> --remote /home/user/cross_compile_ws/install/<profile>
```

密码认证只建议作为临时方式使用。更推荐配置 SSH key；如果必须使用密码，使用 `SSHPASS` 或当前进程内的临时变量，不写入 README、session、脚本或 git。

## 安全边界

- 不把密码写进仓库
- 不把交叉编译库安装到宿主机 `/usr` 或 `/usr/local`
- 不把 sysroot 和 Docker 上下文混到系统目录里
- 不在没有目标机的情况下假装完成 target-side 验证

## 工作区建议

建议把工作区放在独立目录，例如：

```text
~/cross_compile_sdks/rk3588_orin/
```

这样平时不会影响主系统，只有你主动进入这个目录并执行脚本时，交叉编译环境才会生效。
