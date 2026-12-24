# MQ 单人组复现实验

本仓库交付的是 RC1 和 RC2 的离线功能增量、五个开发角色的工作规则与测试。老师已有的 mq-2.2.1 从外部读入。两组实验报告已放在 examples/reports 目录。只需 Python 3.10 以上的标准库，已在 Windows Python 3.11 测试。运行时不用 API 密钥、联网或 GPU。

[下载完整离线包和示例结果](https://github.com/melonmusk6/mq-replay/releases/tag/v2.3.0-rc2)

## 新案例自动凝练

[第三组材料与自动凝练说明](自动凝练说明.md) 单独演示 DeepSeek 生成技能、复核、本地核对和调用。可以直接用存档离线检查。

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

## 重新组织开发

将 [AGENTS.md](AGENTS.md) 和 [迭代说明](workflows/sprints.md) 交给可分派任务的开发助手，从原版、需求和测试开始。脚本复跑与重新开发两种方式分别记录。新开发的代码可不同，验收依据是用例与行为。新增报告的筛选、审核与技能生成规则见 [蒸馏说明](skills/distill/SKILL.md)。
