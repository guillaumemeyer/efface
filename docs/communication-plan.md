# Communication plan: EFFACE and watermarks-remover

**Status:** draft.
**Owner:** Guillaume Meyer.
**Channels:** X and LinkedIn.
**Window:** three weeks around the arXiv announcement (T-0).
**Primary goal:** research credibility and a public professional profile for job applications.
**Secondary goal:** show `watermarks-remover` as the practical implementation of the paper's method.

## 1. Goal and success criteria

The paper is the credential. The tool is the proof that the method runs.

Success criteria for the first 30 days:

1. Ten substantive conversations with researchers.
2. Five hundred visits to the paper or code from social links.
3. Fifty new GitHub stars on `watermarks-remover`.
4. Three inbound messages about research or collaboration.
5. One research brief ready for job applications.

Treat these numbers as direction. Social reach is noisy.

## 2. Audience

**Primary:** AI researchers working on watermarking, detection, evaluation, and provenance.
They care about the estimand, the detector, the semantic floor, the held-out split, and reproducibility.
They distrust hype and claims about production systems.

**Secondary:** research engineers and applied scientists who hire.
They care about execution, code quality, evaluation design, and clear writing.

**Tertiary:** Trust & Safety and policy staff.
They care about what a mark survives and what compliance can assume.

## 3. Positioning

One sentence: **EFFACE measures how much SynthID-Text-class watermark survives meaning-preserving rewriting under a fixed meaning floor. `watermarks-remover` ships that method as an open tool.**

Three messages:

1. Removal is a matter of degree. The paper maps the removal–preservation frontier.
2. Order matters. A pair or triple can beat a single tactic, and the paper reports the gain from each extra step.
3. The work is reproducible. Preregistration, code, configs, and aggregate results are public.

Disclosure line for the launch post:
"I maintain `watermarks-remover`, an MIT tool that removes provenance marks from content its users own. The paper discloses this competing interest."

Claims to avoid:

- "Defeats SynthID." The detector is the MarkLLM reimplementation.
- "Works on Google or Anthropic production detectors." The paper makes no such claim.
- "Removes any watermark from any text." The tool targets content the user owns.
- "Peer-reviewed." It is a preprint.

## 4. Channel roles

### X

- **Job:** fast technical reach, researcher conversation, thread as the canonical summary.
- **Format:** one launch thread, then short posts with one figure or one claim.
- **Cadence:** two posts per week after launch, plus replies.
- **Tone:** direct, technical, first person.

### LinkedIn

- **Job:** professional credibility, recruiter discovery, narrative.
- **Format:** longer posts, one idea each, link in the post and first comment.
- **Cadence:** two posts per week.
- **Tone:** first person, plain language, evidence first.

### Profile changes, one week before launch

1. X bio: "Independent researcher. Text watermark robustness. EFFACE preprint. Maintainer of watermarks-remover."
2. LinkedIn headline: "Independent researcher — text watermarking robustness | Author of EFFACE | Maintainer of watermarks-remover."
3. LinkedIn Featured: paper, code, tool, ORCID.
4. Pin the launch thread on X. Pin the launch post on LinkedIn.
5. Add the paper and tool links to the CV and personal site.

## 5. Three-week calendar

Use T-0 for the arXiv announcement day. Confirm the paper is live before the T-0 posts.

| Day | X | LinkedIn | Asset |
| --- | --- | --- | --- |
| T-7 | Teaser: the question, no link | Teaser: why measurement matters | Plain-language figure |
| T-0 | Launch thread, 8 to 10 posts | Launch post, 900 to 1,300 characters | Frontier figure, paper link, tool link |
| T+2 | Figure post: the frontier | Post: what the frontier shows | Annotated figure |
| T+5 | Order matters, with one example | Post: why chain order matters | Small table |
| T+9 | What the paper does not show | Post: limits and responsible use | Quote from §9 |
| T+14 | How to reproduce, with commands | Post: open science and code | Repository screenshot |
| T+18 | What I learned building it | Post: research process and skills | Optional carousel |
| T+21 | Recap and pinned update | Recap and call for feedback | Link hub |

Rules:

- One link per post.
- Add alt text to every figure.
- Reply to substantive comments for 72 hours after each post.
- Post at 09:00 CET on LinkedIn and 16:00 CET on X.
- Do not argue in quote posts. Reply once, then stop.

## 6. Draft copy

### X launch thread, opener

"I spent months measuring one question: given a fixed meaning budget, how much SynthID-style text watermark survives a rewrite?

The answer is a frontier. Preprint and code today. 🧵"

Thread outline:

1. Watermarks live in token choices. A mark is spread across the whole passage.
2. One edited sentence changes little. Removal needs a large share of the tokens replaced.
3. The paper fixes the meaning floor first, then searches 12 tactics in four families, plus a control.
4. The search covers ordered chains of up to three tactics.
5. Result 1: [best single tactic and removal rate at the floor].
6. Result 2: [best pair and the gain over the best single].
7. Result 3: [the third step's marginal gain, or its absence].
8. The detector is MarkLLM's SynthID reimplementation. The paper makes no claim about vendor detectors.
9. Paper: [link]. Code: [link]. Tool: [link]. I maintain `watermarks-remover`, and the paper discloses that.
10. If you work on watermarking or evals, I want your critique. What would you test next?

Fill the bracketed results from the paper on launch day. Do not invent numbers.

### LinkedIn launch post

"Most discussions of AI text watermarks ask a binary question: can it be removed?

My new preprint asks a better question: how much can it be removed, at a fixed cost in meaning?

EFFACE is an independent measurement study of SynthID-Text-class watermarks. It searches 12 rewriting tactics and ordered chains of up to three, under a semantic floor fixed before the runs. The output is a removal–preservation frontier.

Three things I learned:

1. [Finding 1.]
2. [Finding 2.]
3. [Finding 3.]

I preregistered the study. Code, configs, and aggregate results are open. The detector is a research reimplementation, so the paper makes no claim about production systems.

I also maintain `watermarks-remover`, an MIT tool that applies the method to content its users own. That is a competing interest, and the paper discloses it.

Paper: [link]
Code: [link]
Tool: [link]

I would value critique from researchers working on watermarking, detection, and evaluation."

### T+9 post, limits

"One rule for this launch: state the limits as clearly as the findings.

What EFFACE does not show:

- It does not measure Google's or Anthropic's production detectors.
- It does not evaluate image, audio, or video marks.
- It does not include a human rating study.
- It does not release the attacked corpus.
- It measures one scheme family.

A result is useful when you know where it stops. The paper's §9 has the full list."

### T+18 post, job-relevant reflection

"Building EFFACE taught me more than the result.

I learned to freeze an analysis plan before seeing data. I learned to design a search that stays inside a budget, and to report uncertainty in a way a reader can audit. I also learned to write down a conflict of interest before someone asks.

If your team needs someone who can run an evaluation end to end, I would like to talk."

Use this post only if you are comfortable with a direct job signal.

## 7. Assets

1. Frontier figure, PNG, 1600×900, labels readable on a phone.
2. Plain-language diagram: "watermark = rigged randomness." One panel.
3. Annotated results table: best single, best pair, best triple, with the floor.
4. Repository screenshot or short GIF: one command, one output. Optional.
5. One-page research brief PDF for job applications.
6. Link hub: arXiv, GitHub, Zenodo DOI, ORCID.

Effort: about 6 to 9 hours in total. Most time goes to the figures and the research brief.

## 8. Job-search layer

Do these tasks in parallel with the launch:

1. Add two CV bullets. First: "Designed and ran a preregistered evaluation of text-watermark removal across 18,278 search cells." Second: "Released an MIT harness and tool with reproducible configs and aggregate results."
2. Write a one-page brief: question, method, three findings, artifact links, skills shown.
3. Update LinkedIn Featured with the brief, paper, and code.
4. Contact five researchers for feedback. Ask one specific question about the method.
5. After two weeks, contact five teams with a short note and the brief.

Do not send a job request in a first message. The paper is the reason to talk. The job ask comes after a reply.

## 9. Risks and replies

| Risk | Reply |
| --- | --- |
| "This helps people cheat." | "The paper measures a known capability. It adds an organised search, not a new primitive. The corpus stays private, and the tool targets content the user owns." |
| "This does not apply to production SynthID." | "Yes. The detector is MarkLLM's reimplementation. The paper states that limit in the abstract, §9, and the README." |
| "Watermarking is pointless." | "The paper measures degree. A mark raises the cost of removal, and the frontier shows that cost." |
| "Is this peer-reviewed?" | "It is a preprint under review. The preregistration, code, and results are open for audit." |
| "You have a conflict of interest." | "Yes. I maintain `watermarks-remover`, and the paper discloses it. EFFACE ships no service." |

Rules:

- Answer the method, not the motive.
- Link the ethics record when the question concerns responsible use.
- Stop after one reply to a hostile post. Mute the account and stop.

## 10. Metrics

Record these numbers each week:

1. Impressions and profile visits, per platform.
2. Link clicks to paper, code, and tool.
3. GitHub stars, forks, and clones on `watermarks-remover`.
4. Substantive replies and messages from researchers.
5. Inbound job or collaboration conversations.

Review at T+21. Keep the actions that produced researcher replies. Drop the actions that produced only impressions.

## 11. Pre-publication checklist

1. Send the disclosure notice at least 10 days before posting, or receive written no-objection.
2. Confirm the arXiv link resolves and the PDF matches the tag.
3. Confirm the DOI resolves.
4. Run the reproduction commands on a clean checkout.
5. Confirm the README has the responsible-use notice and the competing-interest line.
6. Add alt text to every figure.
7. Fill every bracketed result placeholder from a result file.

## 12. Open items

1. Set T-0 after the disclosure window closes.
2. Fill the bracketed results from result files.
3. Decide whether to use the job-signal post.
4. Record baseline follower counts and GitHub stars before launch.
