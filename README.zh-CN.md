# Codex 图片上下文压缩插件

[![CI](https://github.com/wi162yyxq/codex-image-context-compressor/actions/workflows/ci.yml/badge.svg)](https://github.com/wi162yyxq/codex-image-context-compressor/actions/workflows/ci.yml)

**简体中文** | [English](README.md)

这是一个本地 Codex 插件。在 Codex 使用 `view_image` 把图片加入对话上下文之前，
插件会自动生成一张高质量 WebP 副本并替换图片路径。

原图不会被修改，文本历史不会被摘要，压缩缓存全部保存在本机。

## 解决什么问题

Codex 在后续对话中会重新发送已经进入会话的图片。长时间的视觉任务可能因此超过
上游网关的请求体大小限制，即使模型 token 窗口还没有接近上限。

本插件在图片进入上下文之前减少图片字节数，同时保留文本原文。

实测示例：

- 原图：`2.89 MiB` PNG，分辨率 `1536 × 1024`
- 压缩图：`0.44 MiB` WebP，分辨率不变
- 完整测试会话：从约 `4.1 MB` 降到约 `0.69 MB`

## 环境要求

- 支持插件市场的 Codex Desktop 或 Codex CLI
- Python 3.10 或更高版本
- Pillow

Windows 和 Unix 安装脚本会在系统 Python 没有 Pillow 时，自动创建独立虚拟环境并
安装依赖，不会修改项目环境。

## 推荐安装

先克隆仓库，再运行对应平台的安装脚本。

### Windows

```powershell
git clone https://github.com/wi162yyxq/codex-image-context-compressor.git
cd codex-image-context-compressor
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### macOS / Linux

```sh
git clone https://github.com/wi162yyxq/codex-image-context-compressor.git
cd codex-image-context-compressor
sh ./install.sh
```

安装脚本会：

1. 检查 Python，必要时创建私有虚拟环境并安装 Pillow。
2. 把当前仓库注册为 `image-context-tools` 插件市场。
3. 安装 `image-context-compressor@image-context-tools`。
4. 安全合并用户级 `PreToolUse` hook 到 `$CODEX_HOME/hooks.json`。
5. 保留并备份已有的其他 hook，不会直接覆盖。

安装完成后需要重启 Codex，然后打开：

```text
Settings > Hooks
```

审核并信任 `Compressing image for context`。Codex 会出于安全原因跳过未信任的
非托管 hook，这一步无法由插件自动绕过。

兼容 hook 会引用当前克隆目录。请不要在安装后移动或删除该目录；如果移动了，
重新运行一次安装脚本即可。

## 通过 Marketplace 安装

也可以直接注册 GitHub 仓库并安装插件：

```powershell
codex plugin marketplace add wi162yyxq/codex-image-context-compressor
codex plugin add image-context-compressor@image-context-tools
```

也可以固定到指定版本：

```powershell
codex plugin marketplace add wi162yyxq/codex-image-context-compressor@v0.2.2
codex plugin add image-context-compressor@image-context-tools
```

当前 Codex 版本中，marketplace 方式主要用于安装插件；如果需要注册兼容的用户级
hook，仍推荐运行仓库里的 `install.ps1` 或 `install.sh`。

## 处理规则

- 小于 `64 KiB` 的图片不处理。
- 最长边不超过 `4096 px` 时保持原分辨率。
- 默认使用 WebP 质量 `92`。
- 如果结果仍然过大，质量回退到 `88`。
- 仍超过限制时，最长边最多缩到 `3072 px`。
- 压缩失败时直接回退原图，不阻断 `view_image`。
- 默认缓存上限为 `512 MiB`。
- 插件不会摘要或压缩文本历史。

## 覆盖范围

支持：

- Codex 通过 `view_image` 读取的本地图片
- 截图、渲染图、流程图和照片参考
- Windows、macOS 和 Linux
- 包含中文和空格的图片路径

不覆盖：

- 用户直接粘贴到消息里的图片
- 不经过 `view_image` 的 MCP 或托管工具图片输出
- 已经因为历史图片而超限的旧会话

如果旧会话已经超过上游请求体限制，请新建会话。插件无法追溯替换已经进入历史
记录的图片。

## 可选配置

支持以下环境变量：

```text
CODEX_IMAGE_COMPRESSOR_QUALITY=92
CODEX_IMAGE_COMPRESSOR_FALLBACK_QUALITY=88
CODEX_IMAGE_COMPRESSOR_MAX_SIDE=4096
CODEX_IMAGE_COMPRESSOR_MIN_BYTES=65536
CODEX_IMAGE_COMPRESSOR_CACHE_LIMIT_BYTES=536870912
```

压缩完全在本地执行。插件不会上传图片，也不会调用远程 API。

## 卸载

### Windows

```powershell
.\uninstall.ps1
```

### macOS / Linux

```sh
sh ./uninstall.sh
```

卸载后重启 Codex，使 hook 列表重新加载。

## 开发与测试

```powershell
python -m pip install Pillow
python -m unittest discover -s plugins/image-context-compressor/tests -p "test_*.py" -v
python -m unittest discover -s tests -p "test_*.py" -v
```

GitHub Actions 会在 Windows 和 Linux、Python 3.10 和 3.12 上验证 JSON、Python
语法、压缩器、启动器和 hook 合并逻辑。

## 安全

安装任何仓库的 hook 前都应先审核脚本。详细说明见
[SECURITY.md](SECURITY.md)。

## 许可证

MIT
