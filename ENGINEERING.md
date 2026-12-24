# 复现实验工程

[返回首页](README.md) · [复现实验流程](PROCESS.md)

目标是运行已交付的 RC1 和 RC2 代码，核对固定输入能否得到预期结果。已在 Windows、Python 3.11 环境下完成离线验证。使用 Python 3.10 或以上版本的标准库即可，运行以下命令无需 API 密钥、网络或 GPU。

## 输入材料

- 老师提供的 mq-2.2.1 原项目，由复现者在仓库外准备。
- [两组公开实验报告](examples/reports/)，共 12 份，已随仓库提供。
- [已实现的功能与测试](overlay/)，包括虚构检验数据、RC1 和 RC2 模块及测试脚本。

以下命令适用于克隆的 main 分支。使用 [Release 离线包](https://github.com/melonmusk6/mq-replay/releases/tag/v2.3.0-rc2) 时，输入报告另存为压缩包，按包内《从这里开始.md》运行。

## 复现步骤

解压课程原件，找到直接包含 docker-compose.yml 和 config 的目录。进入本仓库根目录执行以下命令，按实际位置调整原项目路径。Windows 使用 python，Linux 可用 python3。

```bash
python -B -X utf8 tests/test_replay.py
python -B -X utf8 replay.py --base "../mq-materials-expert-system-2.2.1" --reports "examples/reports" --out runs/first
```

再次执行时换一个输出目录。若 Git 克隆改变了文本换行，校验按 LF 统一。原件可包含额外文件，只有清单列出的 71 个文件会被复制。若原件版本或报告内容不同，脚本会报告首个不一致的文件。请保留原始输入。

## 结果检查

| 输出 | 查看内容 |
|---|---|
| runs/first/summary.json | success 为 true，142 项离线测试通过，4 个方向、18 条技能 |
| runs/first/tests.txt | 每项测试的名称、结果和失败位置 |
| runs/first/skills/mq-*/SKILL.md | 可读的专家工作方法、触发词、检查步骤、出处 |
| runs/first/increment/rc1/consult/skills.json | 程序实际加载的结构化技能，重新构建后与交付基准摘要比较 |
| runs/first/consultations.json | 16 道咨询题的实际回答与证据，C03 可看化学和工艺如何合并，C04 可看分歧提示 |
| runs/first/candidates.json | 从报告中筛出的待审核句子，允许同一句归入不同主题 |

## 复现范围

原版代码保存在输出的 mq-2.2.1 目录，新增模块及虚构数据在相邻 increment 目录。脚本校验原件并引用原版专家角色，测试直接执行已有增量源码。不会启动原版 Docker 服务、重跑 Hermes 或让智能体从零重写程序。原版配置文件 VERSION 显示 1.0.0，输入身份由文件清单确定。

142 项包括 RC1 的 113 项和 RC2 的 29 项。部分测试使用模拟向量，网页、在线模型和原版 38 项回归需另测。三个复现工具测试单列。项目没有把历史结果算入本次运行。


## 扩展实验

[第三组案例](自动凝练说明.md) 可从已存档的模型输出离线生成技能文件。重新调用 DeepSeek 生成和复核草稿需另备授权密钥。扩展实验的 9 项检查单独统计。
