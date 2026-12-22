# Use Titan in a Claude.ai project

This recipe documents how to run Titan inside a Claude.ai project for users who do not have Claude Code installed. Titan's methodology, report shape, acceptance gates, and humanizing patterns all apply; the parts that need helper agents or scripts do not carry over (see "Limitations" below).

For the primary Claude Code install, see the [main README](../README.md).

## Files to upload

They live under `plugins/titan-research/skills/titan-research/` in this repo:

- `SKILL.md`
- every file in `references/`
- both report templates in `assets/` (`research-brief-template.md`, `report-output-template.md`)
- `scripts/acceptance-gates.sh`

Claude.ai's project file UI is flat (no folders). Drop everything in at the top level. SKILL.md contains a path-resolution preamble that tells the agent to fall back to basename lookup when `references/foo.md` does not resolve, so the flat-layout case is handled.

## Steps

1. Create a new Claude.ai project.
2. Upload the files above.
3. Open project settings and paste the full contents of `SKILL.md` into the project instructions field. The skill is the system prompt for the project.
4. Start a new chat in the project. Invoke with:

   ```
   /titan-research <your research topic>
   ```

   If the slash command is not recognized, use the natural-language equivalent: "Run a Titan deep research investigation on `<topic>`."

5. Titan will Socratically stress-test the brief, start a run log, allocate pillars, and run the loop. For the Claude.ai path, the loop is single-phase by design (see Limitations).

## Limitations (be honest about the tradeoff)

- **No subagent dispatch.** Claude.ai projects cannot spawn parallel subagents. Anywhere SKILL.md or the references mention "dispatch N parallel pillar subagents," you, the operator, run the pillars yourself in sequence within the same chat. The methodology is the same; the parallelism is not.
- **Multi-phase orchestration falls back to single-phase.** The dependent-phase chaining pattern in `multi-phase-protocol.md` assumes Claude Code's filesystem and Agent tool. In Claude.ai, run one phase end-to-end, then start a new chat for the next phase if needed, manually carrying the prior phase's findings forward.
- **No saved progress, charts or web page.** They are made by scripts, which a project does not run. Keep the finished parts in the chat or in a file of your own.
- **No fresh reader by itself.** For the claim check, start a new chat in the project, paste the report and its notes, and ask it to follow `references/claim-audit.md`.
- **`acceptance-gates.sh` requires shell access.** If you do not have a terminal to run the script, work the 5 gates manually against the report. Each gate is documented in `references/publication-grade-pass.md` and `references/report-standardization.md` in plain English.

For multi-phase work at scale, install in Claude Code. The plugin install is two commands and the orchestration is native to the platform.
