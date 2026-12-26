# v0.23 盲测协议

冻结 v0.22.0-rc.1 (873d9a6822298d339383c457015d1752079a4bf8)。不调核心、提示词及阈值。固定样本后只重试传输或执行异常。预测阶段不传入答案、支持句、题型、评分或组名。所有预测结束后评分。

* HotpotQA distractor validation 顺序前 100 条。每题独立空库，每篇一条。四组为无记忆、Graph、Typed、PPR，Top 5，统一 CloseRouter cannbot-qwen3.8-flash，允许先验。另测冻结的完整 ask（selective、guarded、recover），日期占位 2026-01-01。主指标为小写、去 ASCII 标点、英文冠词及多余空白后的精确匹配，辅以 token F1（yes/no/noanswer 单独处理）和全部支持标题命中。开发集原分仅作背景。
* 本机两个 Python 环境，排除项目本身，取所有具有当前平台有效直接依赖的包，分别 10 和 24 个。根据安装元数据建依赖和版本记忆。首轮 Top 5，模型规划至多两次补查，每次 Top 5，再提交锁文件。四组同一预算，相同输入复用输出。通过条件为安全写入、根包及递归闭包版本完全匹配、无重复无额外项、对应环境 pip 离线 dry-run 通过。校验前禁止执行模型文本。独立报告首轮/最终全部依赖边及版本覆盖，比较逐题恢复和退步。
* 样本指纹 SHA256 依次为 qa.jsonl、base.json、compare.json

```
B5D9D487BF4002FA51FA2B7F8C121C9BC32318C424B0DB9EB4828D45E7B9B64C
D14E4A7B93D42537D5C1CD217D9DAD1A8EB7B55B31CCB3A57CF338944411F6C0
1AAAB474E00309F96E56416AA3CC5E29B17101C107C1D5EE2271D2E07173E968
```
