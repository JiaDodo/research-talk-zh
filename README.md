# research-talk-zh

中文科研汇报与答辩技能，适用于中文组会、文献汇报、开题、中期、学位答辩和学术会议。

## 在服务器安装

需要 Git。私有仓库需先为服务器配置有权访问本仓库的 GitHub SSH 密钥，或使用已登录的 HTTPS 凭据。

安装到个人技能目录：

```bash
mkdir -p ~/.agents/skills
git clone git@github.com:JiaDodo/research-talk-zh.git ~/.agents/skills/research-talk-zh
```

若服务器使用 HTTPS 认证，将克隆地址替换为 `https://github.com/JiaDodo/research-talk-zh.git`。

也可在项目根目录安装：

```bash
mkdir -p .agents/skills
git clone git@github.com:JiaDodo/research-talk-zh.git .agents/skills/research-talk-zh
```

安装后，在目标项目新开 Codex 会话，使用示例：

```text
请用 $research-talk-zh 把这份材料整理成 15 分钟的中文组会汇报，逐页核对图表和结论，写出演讲者备注。
```

更新个人安装：

```bash
git -C ~/.agents/skills/research-talk-zh pull --ff-only
```

## 文件

- `SKILL.md`：技能说明与工作流程。
- `agents/openai.yaml`：技能界面配置。
- `references/examples.md`：科研汇报改写示例。
- `scripts/read_slides.py`：提取 PPTX 文字和演讲者备注，仅依赖 Python 3 标准库。

## 可选：读取 PPTX 文字

```bash
python3 ~/.agents/skills/research-talk-zh/scripts/read_slides.py talk.pptx --pages 2,4-6
python3 ~/.agents/skills/research-talk-zh/scripts/read_slides.py talk.pptx --notes
```

提取文字不能替代检查实际幻灯片中的图片、图表、公式和排版。制作或渲染 PPTX 需要宿主环境提供相应工具。
