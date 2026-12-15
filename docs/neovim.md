# Neovim：LazyVim 配置

[文档索引](../README.md) · [配置说明](../dot_config/nvim/README.md) · [开发工具链](dev-tools.md)

`dot_config/nvim/` 是 chezmoi 管理的静态 LazyVim 配置，部署到
`~/.config/nvim/`。首次启动可能联网安装 lazy.nvim 与插件；离线验证不会执行这个
bootstrap。当前验证使用 Neovim 0.12.6；本机 LazyVim 16.0.1 要求 Neovim ≥ 0.11.2
（LuaJIT）。由于插件未由仓库锁定，最低版本应同时核对上游要求。

[TOC]

## 本地配置

[插件声明](../dot_config/nvim/lazyvim.json)与[本地覆盖](../dot_config/nvim/lua/plugins/)分别管理。
插入模式按 `jk` 退出。按 Ctrl-C 退出时不会触发 InsertLeave，因此光标行高亮需要跟随模式变化。

## 插件与更新边界

- `lazy-lock.json` 不入库，各机运行时生成；浮动安装不能保证跨机相同版本。
- `:Lazy update` 更新插件并写入本机 lock；`:Lazy restore` 按本机 lock 恢复；
  `:Lazy sync` 安装、清理、更新。
- Mason 与 LSP 运行时下载依赖外部 registry，静态 Lua 解析不证明下载或服务可用。
- Shell 的 `update-all` 不更新 Neovim 插件；两个通道独立。
- 新增本地 spec 放入 `lua/plugins/`；声明 extras 修改 `lazyvim.json` 或使用 `:LazyExtras`
  后把目标端改动合并回源。

## 验证

```sh
python3 docs/validation/check.py --strict
```

包括逐文件 Lua 解析、真实 Neovim 输入产生的模式转换、窗口切换与重复加载，以及
本地 options/keymaps/plugin specs 的运行时断言。测试启动 `nvim -u NONE -i NONE -n`，
只加载指定源文件，**不会**安装或初始化真实 LazyVim 插件。

详见 [离线验证](validation/README.md)、[兼容性说明](optimization.md) 和
[子目录安装概览](../dot_config/nvim/README.md)。
