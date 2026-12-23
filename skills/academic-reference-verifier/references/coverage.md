# What each check can establish

Use this checklist on every audit. **Local** means a reproducible review hint. **Record** means evidence from a public metadata service. **Review** requires the agent to inspect an authoritative source or the actual output. A hint alone never authorises a change. For each applicable row mark the check complete, blocked or unresolved, with evidence. Mark irrelevant rows inapplicable.

| Risk | Local or record signal | Required review |
| --- | --- | --- |
| A plausible but fictitious reference or a DOI for the wrong work | Syntax, repeated DOI, DOI–URL conflict, Crossref title and ordered authors | Confirm the intended work from the publisher. Search the title independently. A failed lookup alone cannot establish fabrication. |
| Missing, duplicated, inverted or swapped authors | AUTH flags, author count, surname sequence and given-name comparison | Compare every position with the final author list. Check identical names, transliteration, accents, particles, suffixes, hyphenation and corresponding-author markers. Resolve initials using primary records and ORCID if available. |
| Manual “et al.” or an unprotected group | AUTH.TRUNCATED, AUTH.GROUP, AUTH.SEPARATOR | Inspect the actual author list and style. Preserve a legitimate consortium as one name using an extra brace pair. Never expand names from guesses. |
| Changed preprint title or contributors | arXiv ID extraction, conflicts, versions, Crossref relation links | Require an official link or corroboration through abstracts, distinctive methods, results and authors. Record the old and published titles. A shared author list alone is insufficient. |
| Claimed acceptance without a proceedings record | PREPRINT.STATUS, arXiv comment and journal reference | A conference header, template, acceptance note, workshop talk or poster alone cannot justify a conversion. Check the actual proceedings, track and year. Keep the preprint if unresolved. |
| Author's own paper, anonymous submission or unpublished material | Review only | Do not expose confidential titles, search private material or infer status. Flag for the author, preserve anonymisation and avoid inventing a venue. |
| Two versions of the same work | PREPRINT.REPEAT, repeated title or DOI, FIELD.MIXED and BASE comparison | Distinguish preprints, proceedings, journal extensions, translations, versions, editions and corrections. Preserve intentional version-specific citations. Never merge automatically. |
| Retraction, withdrawal, correction or expression of concern | NOTICE.STATUS and directional metadata notices when present | Check the publisher's current status, original DOI and notice DOI. Determine which item updates which. Never classify a notice as the affected paper. Escalate a confirmed retraction, retain the entry and explain. Missing notices cannot prove a clean history. |
| Incorrect journal year, volume or issue | DATE checks and Crossref date alternatives | Compare online-first, accepted, posted and issue dates. Use the date for the version cited. Replace provisional pages only after confirming final assignment. |
| Truncated, descending, prefixed or article-number pagination | PAGE checks and Crossref comparison | Verify both endpoints, electronic locators and article identifiers. Preserve internal hyphens and valid abbreviated ranges. Do not infer an end page from the number of PDF sheets. |
| Proceedings metadata and inconsistent venue names | VENUE flags for selected series, venue variants and missing fields | Apply the venue notes below. Use the project's selected style, including valid abbreviations. Check event title, series, publisher, year and location separately. |
| Chapter cited as a book, working paper or website | FIELD.TYPE, FIELD.CHAPTER, FIELD.EDITOR and record type | Verify chapter author vs volume editor, chapter vs book title, edition, publisher, place and page span. Where changing the cited source would require checking the argument, refer it to the author. |
| Missing creator, title, parent publication or institution | FIELD flags, native backend | Check books, theses, reports and conference papers by type. Resolve inherited values and aliases before proposing edits. |
| Software, dataset or repository attribution | RESOURCE.VERSION and DATE.WEB | Read the citation file, release metadata and archive record. Separate owner, creator and maintainer. Check the exact release, version DOI vs concept DOI, tag and year. Creation date, last update and access date are distinct. |
| Broken URL or missing publication/access date | URL checks and date hints | For a public link check the final destination and resource identity. Remove irrelevant tracking only if the destination is unchanged. Preserve meaningful version parameters. Never follow private or local URLs. Use a real access date only. |
| Case loss or excessive protection | CASE.TERM, CASE.BLOCK and PDF review | Check mixed case, initialisms, model names, datasets, tasks, symbols such as W+, ID, GANs, T2I, DiT and hyphenated names. Inspect proper nouns and ordinary words that heuristics cannot recognise. Protect only necessary tokens. |
| Import and encoding artefacts | TEX.SPECIAL and backend diagnostics | Inspect HTML entities, copied markup, mojibake, smart punctuation, TeX escapes, accents, maths, URLs, duplicate fields, placeholder values and doubled DOI prefixes. Do not escape URL strings indiscriminately. |
| Missing, mismatched or repeated keys | Key multiset, case collisions, auxiliary citation keys and identity changes | Compare across all active bibliographies, included chapters, supplementary material and reference sections. Account for aliases, wildcards, inheritance and intentional uncited entries. Never delete unused entries. |
| Correct database, wrong rendered references | Native build and PDF review | Check style-driven truncation, numbering, broken links, overflows, italics, labels, final page count and reference length in comparable builds. Never edit the generated bibliography. |

## Venue and edition decisions

- **CVPR / ICCV** · Compare the CVF and IEEE records for the same paper and track. Preserve a consistent valid page system even when a DOI links to the other edition. Do not combine two different page ranges.
- **NeurIPS / AAAI** · Use the proceedings for the correct year. Check volume, applicable issue, pages and edition. Explain differences with Crossref. Do not silently modernise a historical venue name.
- **ICML / PMLR** · Verify which series published that edition. Check PMLR spelling, volume, page span and editors where applicable. Keep the conference and series distinct.
- **ICLR / OpenReview** · Check the accepted track and official conference record. A submission page alone is insufficient. Do not manufacture page numbers.
- **CEUR-WS and workshops** · Check the workshop name, proceedings volume, paper number, pages if assigned and the actual PDF. A paper identifier need not be a page.
- **LREC / ELRA / ACL / Interspeech** · Check anthology, publisher and event location against the proceedings. Compare printed pagination in the paper when an index omits it.
- **ACM / IEEE / journal articles** · Check article number vs pages vs number of pages, issue, early access, publisher and DOI. Distinguish a conference paper from its later journal extension.
- **Other venues** · Identify the publisher's own record and the target bibliography style. Treat missing optional fields as suggestions. Document any inaccessible evidence.

## Primary guidance and further reading

- [Study of reference errors, including author and title errors](https://health.oregonstate.edu/research/publications/10117709610006231224437)
- [Zotero guidance on imported metadata and names](https://www.zotero.org/support/adding_items_to_zotero)
- [NLM Citing Medicine](https://www.ncbi.nlm.nih.gov/books/NBK7256/) for type-specific fields. The target venue governs presentation.
- [Crossref REST metadata](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) and [Retraction Watch](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/)
- [arXiv API manual](https://info.arxiv.org/help/api/user-manual.html) and [terms](https://info.arxiv.org/help/api/tou.html)
- [FORCE11 software citation principles](https://force11.org/info/software-citation-principles-published-2016/)
