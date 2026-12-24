# MTR 3 / 4 车辆制作与修车

这是供编程助手使用的技能。请放在助手的技能目录，勿放入 Minecraft 的 resourcepacks 或 mods。分享整个 ZIP 即可，里面不含列车模型、贴图、模组、录像或启动器凭据。

## 安装与调用

- Codex 用户解压后把完整的 `mtr-vehicle-workshop` 放进 `$CODEX_HOME/skills/`，未设置时通常为 `~/.codex/skills/`。目录内应直接包含 `SKILL.md`。将旧修车技能移到扫描目录外备份，保留个人修改。新开会话确认能发现新名称。`agents/openai.yaml` 提供界面信息。
- Claude Code 用户可放入 `~/.claude/skills/` 或项目的 `.claude/skills/`，使用 `/mtr-vehicle-workshop`。参见 [Claude Code 官方 Skills 文档](https://code.claude.com/docs/en/skills)，以本机版本和组织策略为准。
- DSH 或其他助手如支持 Agent Skills，导入完整目录。也可请具有文件权限的助手先读 `mtr-vehicle-workshop/SKILL.md`，再按症状读取相对链接。纯聊天环境要上传所需文件，无法凭提示词直接访问本地实例。

## 调用示例

```text
请用 $mtr-vehicle-workshop 查这辆 MTR 3.2.2 + NTE 机车。
进站时司机门向外开，关门突然跳回。对照两侧站台和换向录像修复，
同时核对轮对转速及速度表读数。说明哪些动作已在游戏中验证。
```

```text
请用 $mtr-vehicle-workshop 检查 Minecraft 1.21.1 NeoForge、
MTR 4.1.0-beta.2 的列车包。餐车两端间距偏大，驾驶室进不去。
保留原包，生成独立修订并说明是否需要重建编组。
```

```text
用 $mtr-vehicle-workshop 根据模型和实车照片做普通版与纪念版。
MTR 3.2.2 + NTE 和 MTR 4 分别出包，每包两种可选涂装。
对照开启与关闭光影的驾驶室、车外玻璃及灯罩，分版本列出验证结果。
```

## 输入与环境

提供你有权使用的 ZIP、模型、配置、参考图或问题截图。注明目标 Minecraft、MTR 完整版本、加载器、扩展和光影。可提供目标发布 JAR、启用包顺序和本次日志。不要上传令牌、启动凭据或私人服务器数据。自动修改需要文件权限，运行 Java 检查需匹配的 JDK，实测需能访问对应游戏环境。

## 只读检查

在技能目录以 Python 3.9 或更高版本运行，无需第三方库。每次输入一个目标实例内同时启用的列车包。路径含空格时加引号。

```text
python scripts/audit_pack.py SS8_0001_MTR322_NTE_Dual.zip
python scripts/audit_pack.py SS8_0001_MTR4_Dual.zip SS9_0074_MTR4_v6.zip
```

- 输出文件 SHA-256、注册 ID 和引用数。检查 ZIP 路径与重复项、根级 `pack.mcmeta`、`assets/mtr/mtr_custom_resources.json` 的结构与重复键、重号及同路径不同内容。注册表按车型 ID 比较，跨包加载顺序仍看目标版本。
- MTR 3 读取 `custom_trains` 中的 `script_files`。MTR 4 读取 `vehicles` 的 `models`、`bogie1Models`、`bogie2Models` 内显式声明的模型、贴图、模型属性和位置定义资源 ID。仅接受显式命名空间。缺失资源可能来自模组或其他依赖，结合实测定位。
- 返回码 `0` 表示本次检查无提示，`1` 表示错误或结构不在支持范围，`2` 表示存在需复核的警告。单包声明解压总量上限 2 GiB，单个注册或元数据文件上限 32 MiB。
- 脚本不解压到磁盘，不执行车包代码。它不验证完整 schema、JS 拼接路径、OBJ / MTL 内部引用、旧版原生部件、乘坐行为或游戏兼容性。其他格式另按目标加载器检查。

更新时保留可编辑源和技能备份。车型成品的分享范围取决于原作者许可。
