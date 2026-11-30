# Notes for agents

@README.md

- The plan is [docs/plan.md](docs/plan.md). It is also the handover between sessions: read it to the end before you start, carry on from the first unchecked box under "Build order", and record what you did and found there in the same PR as the work.
- The site's requirements are in `site-contract-tengwar.md`, outside this repo in Mark's `personal_website` folder (`../site-contract-tengwar.md` from this clone), and in the [demo-kit README](https://github.com/Mark-Bugden/demo-kit#readme). Follow the contract's rules.
- Other sessions work in this repo, the site ([Mark-Bugden.github.io](https://github.com/Mark-Bugden/Mark-Bugden.github.io)), demo-kit and the other project repos at the same time. Run the site's `scripts/status.sh` before you change or describe a project, and again before you report back, and don't rely on what you saw earlier. It lists this repo only once the site's `data/projects.yaml` does; until then, also run `gh pr list` and `git branch -r` here. An open PR, or a branch with commits that aren't in main, usually means someone is working there. Pull before you edit, and don't run `npm ci` or `npm install` while another session's dev server is running in the same clone.
- Mark writes the English copy himself. Use his wording as given, and don't write new prose about him or his work.
- Each change is one PR, and merging it puts it live. Never push to `main`. A PR that changes the demo bumps `version` in `demo/package.json`, or CI fails. Merging it releases `v<version>` and starts the site's deploy. Never push tags by hand.
- Don't open a pull request until CI's checks pass locally: every failed CI run emails Mark. Here they are `uv run pytest`, and `npm test`, `npm run build` and `npx demo-kit validate dist/` in `demo/`.
- The demo runs on Mark's public site: no analytics, cookies, third-party fonts or external scripts, and it saves and sends nothing. The collection mode for Mark's drawings stays out of the published bundle.
- Record the licence of every font and tool used to make data in the README. Commit a font only if its licence allows redistribution, and ask Mark before using anything whose licence is unclear. Nothing comes from Tolkien's books or the films: everything the demo shows comes from fonts and this repo's code.
