# 0037 — codex runner 接受较旧的 GPT 型号，路由校验按替代型号读

- **Status**: accepted（2026-11-18 椰椰的要求；随 6.7.0 发布）
- **Date**: 2026-11-18
- **影响范围**:
  - `plugin/scripts/run-codex.mjs`：白名单、省略强度、路由校验所用的型号。
  - `plugin/skills/orchestration/runners.md` 与 `docs/zh/` 孪生、`README.md`：`model` 与 `effort` 条目。
  - `tests/test_runner_contract.py`：旧型号的接受、省略强度与路由读法用例；退役名单去掉 `gpt-6-astra`、`gpt-6.1-sol`。
- **关联**: 修订 [ADR 0021](./0021-tiers-mainstay-crux-rescue.md) 决策 9 的「白名单恰为档案里的 GPT 型号」；`gpt-6-luna` 仍按 [ADR 0036](./0036-claude-only-explorer-specialty-default.md) 决策 2 退役。

## 背景

6.7.0 把档案锚点换成 `gpt-6.2-astra`、`gpt-6.2-sol` 后，白名单只剩这两个。椰椰要求 codex runner 也接受较旧的 `gpt-6-astra`、`gpt-6.1-sol`、`gpt-6.1-terra`，以提高兼容性。只加白名单不够：runner 随后按路由档案校验拨盘，档案里没有这些型号，spec 仍是 `spec_invalid`。

## 决策

1. **白名单加三个旧型号。** spec 写它们时，codex CLI 按原样运行，receipt 的 `model_requested`、`model_used` 记原名。
2. **路由校验按替代型号读。** `gpt-6-astra` 读作 `gpt-6.2-astra`，`gpt-6.1-sol` 与 `gpt-6.1-terra` 读作 `gpt-6.2-sol`；强度照原样。所以旧型号只能出现在列有其替代型号与该强度的格里。`gpt-6.1-terra` 的替代型号由椰椰指定。
3. **省略强度。** `gpt-6-astra` → `medium`，`gpt-6.1-sol` → `high`，与它们在白名单时的值相同；`gpt-6.1-terra` → `high`，椰椰指定。
4. **档案不变。** 旧型号不进锚点列表与填充表；主代理按档案选择时仍写新型号。

## 未采纳

- **只加白名单。** 路由校验仍会拦下，实际跑不了。
- **旧型号跳过拨盘校验。** 旧型号可在任何格子里跑，绕开档位划分。

## 待核验

`gpt-6.1-terra` 在本机 codex 服务端是否可用，没有实测。
