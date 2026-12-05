# 十四数字人

把一段口播文案做成带字幕的 1080P 数字人视频。用 Fish Audio 配音，用飞影驱动数字人，再按成片的实际开口时间对齐字幕。默认交付 1080×1920 竖屏 MP4。

首次使用先看 [使用备忘录](MEMO.md)。里面写了你要准备什么、哪些素材要自己上传，以及 Skill 会替你做什么。

## 安装

将整个仓库放到 Codex 的个人技能目录。下面的命令用于首次安装。

```bash
git clone https://github.com/TobiaEton/shisi-digital-human.git ~/.agents/skills/shisi-digital-human
```

在 Codex 里输入 `$shisi-digital-human`，附上你的文案。例如：

> 用 $shisi-digital-human 把这段话做成竖屏口播：「大家好，今天聊聊我第一次上台的经历。」

公开版使用你账号里的音色和数字人形象。完整工作流程见 [SKILL.md](SKILL.md)。
