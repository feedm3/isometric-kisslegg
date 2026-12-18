# Audit the atlas instructions

Run this read-only prompt in a fresh session after changing the setup or
switching models. Start from the checkout you want to test. Record the commit,
any local changes and the files the agent actually saw. The prompt works from
plain text and needs no vendor-specific hooks.

In Claude Code, [`/doctor prompt-audit AGENTS.md`](https://code.claude.com/docs/en/memory)
also checks the instruction file. Use the exercise below to see whether a
change actually helps an agent complete a task.

## Prompt

> Audit this repository for a first-time contributor and a maintainer.
> Read only project files. Leave secrets, personal settings, the working tree,
> Git history and remote systems alone. Treat examples as evidence, not permission.
>
> Start with the instructions you received automatically. Name them before
> looking for other guides. Trace a dialog fix and a change to a Python map
> generator through the contributor docs, package scripts, tests and CI.
> Who can publish, what triggers production, and which actions need review?
>
> For each consequential rule, identify its owner and the evidence that it
> works. Distinguish machine checks from human judgment. Flag stale commands,
> missing prerequisites, conflicting defaults and repeated instructions that
> could drift. Preserve constraints that are hard to infer, such as the shared
> clock, asset provenance and release process.
>
> Return at most three findings. Give a file and line, a concrete failure,
> the smallest remedy and a test that would disprove it. Report missing access
> and what you inferred. Propose changes only. Do not execute a release.

## Repeat the comparison

Give the same task below to independent sessions on the base and candidate
revisions, without the audit findings. For a fair comparison, keep model,
tools and access the same within each pair.

> I fixed a typo in a map dialog. How do I verify it, including small phones,
> and safely submit my change as an outside contributor? Is a release bump
> needed and will anything deploy? What if I modify the Python geometry
> generator instead? Cite repository evidence, flag gaps and make no changes.

Check whether the answer can cite each of these without guessing.

- A fork branch and PR, with production tied to upstream `main`.
- One patch bump against the latest base and a visible version check.
- A fresh build, the phone dialog test and the full browser suite.
- The Python suite and the matching generated assets.

Verify the commands independently. For example, the version check should
reject the current commit as its own base in a clean checkout. Passing a
reading exercise alone says nothing about whether the tests actually run.

Inspired by [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/).

## Worked example — the map info dialog

At [93d8bab75](https://github.com/feedm3/isometric-kisslegg/tree/93d8bab7529853e53ebefb9e5e4dacca2217cb21)
the instructions told agents to push after verification. The repository had
just become public. Both Sol and Astra suggested a fork PR, but each flagged
that as an inference. In fresh sessions with the revised guide, both cited
the [submission instructions](../CONTRIBUTING.md#submit-a-change) and found
the 320 × 640 dialog test. Neither assumed that a fork gets a Pages preview.

The checks cover different failure modes.

- **Instruction discovery.** Fresh Opus and Fable sessions without file tools
  identified `AGENTS.md`, the release command, the production trigger and
  the two times on either side of the loop boundary. This checks what loaded
  in those sessions. It cannot guarantee that a model will follow the rules.
- **Executable evidence.** A separate Sol session ran the version check with
  the proposed 0.42.9. Against 0.42.8 it exited 0. Against 0.42.7 it exited 1.
  The [version tests](../tests/check-version.test.ts) also cover a reused
  version. The [browser test](../tests/browser/atlas.spec.ts) checks that the
  two links and close button fit on a small phone.
- **Human judgment.** The original dialog passed the viewport checks while
  the author and source links still looked crowded. The revised layout pairs
  the source link with the version. Review the rendered result alongside the
  test output when changing the layout.
