# OpenLepus 第三方源码

[English](README.md)

从[发布页](https://github.com/openlepus/openlepus-sources/releases)获取固件使用的第三方源码。按固件清单中的直链和 SHA-256 选择对应版本的 **.tar 附件**。GitHub 自动生成的仓库快照仅包含归档工具和清单。

每个依赖版本可供多次固件发布复用。解包后进入对应目录执行 `sha256sum -c SHA256SUMS`。各上游文件沿用原许可证。

- BPI-R3 的 Linux 归档包含基础源码、稳定版补丁、内核配置和构建输入。以 6.18.67 为例，解开基础源码后执行 `xz -dc patch-6.18.67.xz | patch --batch --fuzz=0 -p1 -d linux-6.18`。[构建脚本](https://github.com/openlepus/openlepus/blob/5c7bf4e9/tools/build.mbtx#L302-L361)记录编译参数和目标板。
- Alpine 按源码包名称及修订号归档，包含 APKBUILD、补丁及下载文件。使用 Alpine aarch64 构建环境和 `abuild`。libncursesw 对应 ncurses 源码包。

## 增加依赖版本

准备 Python 3.11 或更高版本、curl、Git 和 GitHub CLI。在 [catalog.json](catalog.json) 增加条目，填写配方地址、输入文件的 SHA-256 和 HTTPS 镜像地址或 configs 下的本地路径。保留已有版本。

运行 `python3 archive.py TAG`，检查 dist 中的文件，把输出摘要填入 archive_sha256，重跑验证。离线模式使用 `--cache DIRECTORY`，缓存文件以 SHA-256 命名。

[自动归档工作流](.github/workflows/archive.yml)在 main 上检查已有附件的摘要，只发布缺失版本。遇到冲突会停止，输入变更应增加修订号。临时失败可重新运行。
