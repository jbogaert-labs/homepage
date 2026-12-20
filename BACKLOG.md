# Backlog

The maintainer's working list, most important first. Every item becomes its own pull request; a finished item gets
[x] and its PR number. Rounds 1-34 and the plugin batch of December 2026 are all done; that history (in Dutch, which
the "ronde N nr. M" comments in the code refer to) is in
[BACKLOG.md at f32fcbe](https://github.com/jbogaert-labs/homepage/blob/f32fcbe/BACKLOG.md).

## Review week (from 2026-12-20)

No new features: fix bugs, improve security, keep the app fully bilingual (English and Dutch), test more.

1. [x] **This repository is the source.** Tests, browser tests, leak scan and full CI moved here. (#10)
2. [x] **Browser tests match 0.10-0.11.** Dutch save confirmation is "Opgeslagen." everywhere. (#12)
3. [x] **What's new in English.** Every entry of the in-app history has an English text. (#10)
4. [x] **Dependencies up to date.** Python libraries, svelte, GitHub Actions, nginx 1.31. (#13)
5. [ ] **Vite 8.** Builds and the unit tests pass, but its CSS minifier (Lightning CSS) rewrites the stylesheet
   (media queries in range syntax, shorthands) and one browser test sees the disaster plan 8 px wider than a 393 px
   phone. Find the rule that changes the width, check the oldest browsers we support (Android WebView, Safari 15/16)
   and pin `build.cssTarget` if needed. Dependabot PR #7 stays open until then.
6. [ ] **Review the code of 0.10-0.11 by area**: auth and sessions, SSH/terminal and files, outbound requests
   (SSRF guards), webhooks and push, translations of backend errors.

## Questions for Jonas (bundled)

- Nothing open.
