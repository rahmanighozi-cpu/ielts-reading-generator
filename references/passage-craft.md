# Writing passages that read like published academic prose

Goal: a text a university press, science magazine or long-form journal could have published, with enough information density to support 13-14 questions without padding.

## Length and shape
- Measured on Cambridge 19-21 (see calibration-profile.md): P1 761-981 words (median 899), P2 776-1,013 (922), P3 836-1,053 (963); a full test totals about 2,500-3,000 by the validator's count (the stated spec is 2,150-2,750). Aim at the medians; below the P1 minimum the passage reads thin.
- 5-11 paragraphs (not reliably measurable from the PDFs). Vary paragraph length by 40% or more; no two adjacent paragraphs of the same size and function.
- Letter paragraphs A, B, C... when any matching-information or matching-headings task is used. Otherwise leave labels null (as many real passages do).

## Substance rules (the credibility rules)
1. Choose a topic with real, checkable content: history of science or technology, ecology, linguistics, psychology and cognition, archaeology, urban studies, education research, materials, medicine history, economics of everyday life, arts and design history, energy.
2. Research before drafting. If a search tool exists, gather at least two sources per passage, at least one `authoritative` or `primary`, and record them as objects in `meta.sources` (`passage,title,publisher,year,url,tier`). Open the page behind any snippet that supplies a name, date or number. Paraphrase deeply; never copy sentences or distinctive phrasing.
   Keep the claim ledger in `meta.claims` (`passage,text,source,status`): every named person, date, figure and study finding, each tied to a source index. A fact check that contradicts the draft wins; rewrite the sentence. Common traps: "first time" and "only" claims, who led a team versus who wrote the paper, rounded figures, and causal words ("because", "led to") that the source does not use.
3. Never invent studies, researchers, quotations, institutions or statistics, and never rely on a secondary summary alone for a named study, name, date or figure. Named people and numbers appear only if verified in sources you actually retrieved. Without search, stay with well-established knowledge, use hedged generalities ("a survey of several hundred households") only when plainly illustrative, and say in the delivery note that facts were not live-verified.
4. Do not reproduce any Cambridge/IELTS passage or its structure paragraph by paragraph. Reference books teach style and mechanics, not content.
5. A passage needs an argument or an explanatory spine, not a list of facts: a problem, an explanation, complications, a debate, an open question.

## Register and style
- Natural academic English: nominalisation and abstract nouns in moderation, hedging (suggests, appears to, tends to), concession (although, yet, even so), reference chains (this approach, such systems), occasional parenthetical clause, embedded quotation of a named expert only when verified.
- Sentence length varies from 8 to 45 words; mean around 20-25. Mix simple, compound and complex sentences. Avoid fragments, rhetorical questions and second person.
- Vocabulary difficulty comes from precision and abstraction, not rare words. Technical terms are explained in the text or in a glossary line (max 3 per passage).
- British spelling unless the user asks otherwise.

## Machine-text tells to remove (the validator flags many)
Opening with a sweeping generalisation about "the modern world"; "delve", "tapestry", "testament", "pivotal", "multifaceted", "shed light on", "in conclusion"; triplets in every paragraph; every paragraph beginning with a topic sentence and ending with a moral; uniform paragraph length; em-dash everywhere; no concrete example, date or place; a tidy summary final paragraph. Real passages often end on an unresolved point, a limitation or a new question.

## Build in the question hooks while drafting
Plan the questions first, then write sentences that can carry them: a claim with a qualifier (for T/F/NG), a plausible-but-absent detail (for NG), a paragraph with one dominant idea (for headings), parallel views by named sources (for matching features), a process (for flow-chart), a classification (for table), a cause-effect chain (for sentence endings), an attitude marker (for Y/N/NG). Place ungrounded-but-natural neighbours near each NG item so it is tempting but unsupported.
