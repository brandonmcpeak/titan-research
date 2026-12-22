---
type: reference
skill: titan-research
module: search-engine-selection
phase: "Phase 0.5 (search strategy) + Phase 1/2 (discovery)"
usage: "Load when assigning engines to pillars, writing a miner prompt, or before treating any 'no results' as a real negative."
---

# Source-Engine Selection

How to choose where each pillar searches. The choice depends on two things: the kind of question, and the tools you have. Built-in `WebSearch` and `WebFetch` are enough for a full run. Everything else on this page is an optional extra.

## Take stock first

Before you assign engines, list what this session can really use:

1. **Built-in tools:** `WebSearch` and `WebFetch`.
2. **Connected MCP servers and connectors:** look at the tool list. Search servers (Exa, Brave, Firecrawl), library-docs servers and paper indexes all help.
3. **Command-line tools:** check with `command -v firecrawl` and `command -v gh`.

Write the list in the brief's Search Strategy section. Never plan a pillar around a tool you have not seen answer. A tool with a key that is missing, expired or out of credits counts as not available.

## Routing

| Job | Start with | If you have it | Do not |
|---|---|---|---|
| General, technical or company question | `WebSearch` | a second search engine, for what the first one missed | pay for a search the built-in tool answers |
| Find the primary source | `WebSearch` with the organisation's own domain (`site:example.com`) | Exa | cite a blog post that summarises it |
| Fresh news, or the date matters | `WebSearch` with the month and year in the query, then check the date on the page | Brave or another engine that returns dates | trust a result that shows no date |
| Community signal (forums, reviews, first-hand accounts) | `WebSearch` with the community named in the query | Brave, Exa or Firecrawl search | read "nothing found" as "nobody says this" |
| Read a page for a fact | `WebFetch` | any page reader | quote from it: it may return a summary |
| Read a page for exact words | `curl -sL "<url>"` in Bash, then find the passage | `firecrawl scrape "<url>" --only-main-content`, or Exa page contents | put quotation marks on a summary |
| Read a page built by JavaScript, or one that blocks plain readers | another copy of the same source (PDF, press release, filing) | Firecrawl scrape, or a browser tool | guess what the page says |
| Research papers | `WebSearch` with `site:arxiv.org`, or the field's own index (PubMed, SSRN, Semantic Scholar) | a paper-search server, or the Firecrawl research index (recipes below) | rank papers by a similarity score alone |
| Code and design discussion | `WebSearch` with `site:github.com`, then the README, issues and releases | the `gh` CLI; Firecrawl developer search | rely on a tutorial when the source is open |
| Library and API documentation | the official docs through `WebFetch` | a library-docs MCP server such as Context7 | answer from memory about a version you have not checked |
| Law and regulation | `WebSearch` limited to the official site, then the primary text | a legal or government index | cite a law firm's summary as the rule |

## What the optional extras are good for

| Tool | Best at | Watch for |
|---|---|---|
| **Firecrawl** (CLI or MCP server) | reading hard pages, site crawls, a research-paper index, an agent that searches widely by itself | billed in credits; the agent costs far more than a search |
| **Exa** (MCP server or API) | primary sources, company and people research, exact page text | a monthly allowance or a bill, depending on your plan |
| **Brave Search** (MCP server or API) | recent, dated results; forum and community threads | a monthly allowance or a bill; it may overlap a lot with the built-in search |
| **A library-docs server** (for example Context7) | current library and API documentation | code libraries only |

Plans and prices change. Check the vendor's page before you tell the user what a run will cost.

**Who can call what.** The pillar helpers (`titan-research:sonnet-reader`, `titan-research:haiku-reader`) have `WebSearch`, `WebFetch` and Bash. They can run a command-line tool but cannot reach an MCP server. The orchestrator runs MCP searches before dispatch and saves the results for the pillar (`agent-allocation.md`, "Model routing").

## Why one engine is not always enough

Every search index has gaps. Very recent pages, forum threads and social posts are the usual ones. A search tool can also say "no reports found" with full confidence when a different engine finds the page at once. So:

- **A "nothing found" is provisional.** Before it goes in a report, try different words, then a different engine if you have one. In the report, say which engines were searched.
- **Two engines on the same index are one engine.** A second opinion only counts when it comes from a different index.

## Engine selection is profile-driven

First detect the **research profile** (Phase 0: propose it, let the user correct it). The profile decides which engines apply and which questions to ask. Starting set:

| Profile | Where to look | Not useful |
|---|---|---|
| **Technical / implementation** (code, AI systems, algorithms) | the three layers below | general news |
| **Historical** (events, how ideas or institutions changed) | primary sources, archives, scholarly works (JSTOR-type databases) | arXiv, GitHub |
| **Textual / exegetical** (what a text says; how it was read) | the text itself, translations, commentaries, original-language sources | arXiv, GitHub |
| **Market / business** (industry, competitors, adoption) | company pages, filings (10-K and similar), industry reports, news, customer reviews | arXiv and GitHub, usually |
| **Scientific (not computing)** | the field's own database (PubMed, SSRN and so on); arXiv if the field posts there | GitHub |

If no profile fits, ask where the best people in this field publish and argue, build the engine set from that, and confirm it with the user. Different profiles also ask different questions. A textual question, for example, splits into what the text says, what later readers said it says, and how that belief changed.

**One extra setting (not a profile).** If the research is about something that already partly exists and will be improved, such as a Claude Code skill, rule, hook or agent, set the starting position to **EVOLVE** (`input-dor.md`, DOR Phase 2.5, Step A).

## The 3-engine research substrate

The default for **technical / implementation** pillars. It is not the default for every question. The three layers match the triangulation rule: a fact counts as confirmed when three different kinds of source agree. Assign layers **by pillar type, not evenly:**

| Layer | What it answers | Built-in way | Optional extra |
|---|---|---|---|
| **Academic / mechanism** | Why does this work? What was measured? | `WebSearch` on `site:arxiv.org` or the field's index, then read the paper | paper index (recipes below) |
| **Implementation / design discussion** | How is it really built? What broke? What is argued about? | `WebSearch` on `site:github.com`, then README, issues, RFCs, releases | `gh` CLI, developer search |
| **Practitioner / community** | Who uses it, and what do they say after a month? | `WebSearch` with the community named | a second search engine |

**Widest net (optional).** A search agent such as `firecrawl agent` can cover ground the three layers miss. Use it only on the highest-stakes pillar. The orchestrator starts it, never a pillar helper.

### Recipes for Firecrawl users (optional)

These need your own Firecrawl key in `FIRECRAWL_API_KEY`. Skip this part if you do not have one.

```bash
# Papers by meaning (arXiv). Returns title, abstract and arXiv id.
curl -s "https://api.firecrawl.dev/v2/search/research/papers?query=<URL-ENCODED-QUERY>&k=10" \
  -H "Authorization: Bearer $FIRECRAWL_API_KEY"

# Papers close to one you already have. The score shows how often papers are cited together, not relevance.
curl -s "https://api.firecrawl.dev/v2/search/research/similar?paperId=<PAPER-ID>&k=10" \
  -H "Authorization: Bearer $FIRECRAWL_API_KEY"

# Repositories, docs and design discussion.
curl -s "https://api.firecrawl.dev/v2/search/developer?query=<URL-ENCODED-QUERY>&k=10" \
  -H "Authorization: Bearer $FIRECRAWL_API_KEY"

# Wide search by an agent. Always set a credit limit.
firecrawl agent "<research prompt>" --max-credits 50 --wait --json
```

Check `success` in the answer before you trust an empty list: an endpoint that was moved or removed also returns no results. If a call fails, look at the vendor's current documentation, then fall back.

## Search-angle floor

At least **8 distinct query angles per pillar, 10 for a high-priority pillar**. A distinct angle asks a different question or uses different words; a reworded query does not count. The floor holds whatever engines you have. Each pillar file reports `searches_run`, `angles_run`, `engines_used` and `floor_met` (`agent-allocation.md`).

Ways to find another angle: the critic's words, the buyer's words, the academic term, the older name for the same thing, the failure case, the closest competitor, the regulator, a different country.

## Graceful degradation ladder

The core path, `WebSearch` plus `WebFetch`, must always be enough to finish.

1. **An optional tool is missing, out of credits or rate-limited:** drop to the next tool in the job's row, then to the built-in ones. Never fail a pillar because an extra is missing.
2. **One engine errors or times out in the middle of a pillar:** finish the pillar on the others. The failure stays inside that pillar.
3. **A page cannot be read:** look for the same source elsewhere (PDF, press release, filing). If there is none, write "could not read" beside the source. Do not cite it as read.
4. **Built-in search is down too:** the pillar returns `ENGINE_DOWN: <error>`. The orchestrator retries later or tells the user. It never fills the gap from memory.

Put any lost layer in the report's Blind Spots section, so the reader knows what was not searched.

## Cost discipline

- **Volume is the cost.** Pillars times angles times results per search is what adds up. Cut results per call before you cut angles.
- **Free first.** Use a paid tool only for what the built-in ones cannot do.
- **Say it before you spend it.** The likely spend goes in the alignment-floor question (`SKILL.md`), once for the whole run.
- **Paid or capped runs belong to the orchestrator.** Parallel pillars cannot see what the others have spent.
- **Set the limit in the call** (`--max-credits` or the tool's own setting) when the tool has one.
