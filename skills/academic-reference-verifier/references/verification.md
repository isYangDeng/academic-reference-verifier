# Verifying a record

## Identity comes first

1. Follow the DOI to its landing page. Cross-check the title, ordered authors and publication against the publisher or official proceedings. A real DOI for a different article is a critical conflict. Confirm which work was intended before changing any identifier. Never rewrite a title to fit a stray DOI.
2. For an optional read-only comparison, run `python3 -B "<skill-dir>/scripts/doi_record.py" "10.…/…"` for a public DOI. Add `--bib "refs.bib"` to compare matching local entries for title, name order, given names, venue, date, volume, issue, edition and page differences where supplied. Review update notices and preprint links even if the key and title agree. Empty hints do not establish identity. This sends only the identifier to Crossref. Compare the returned metadata with the entry. Use DataCite for relevant works. An absent record or a service error leaves the lookup unresolved. Respect rate limits and switch to publisher records if blocked.
3. For missing DOIs search by exact title, lead author, method and year. Check publisher corrections and retraction notices. Use DBLP and other secondary indexes to corroborate records and label secondary-only evidence. Preserve contradictory sources in the report.
4. Check every preprint using the arXiv record, linked identifier, author list, official proceedings and alternate titles. Where names differ, compare abstracts, methods, contributions and authors. Require an explicit link or corroborating evidence for the same work. Separate a different paper or extended journal edition. Acceptance and workshop presentation alone do not establish a proceedings record.
5. For software and datasets, check the credited creator, release tag, release date and version-specific persistent identifier. Repository ownership alone does not establish authorship. Never invent an access date.

## Helper protocol

- In offline mode run only `check_bib.py`. The JSON includes `arxiv_ids`, literal fields, unresolved macros, alerts, identity changes and optional citation coverage. The scripts are read-only. Keep raw JSON local, as it may include private notes.
- With public metadata and network access, use `python3 -B "<skill-dir>/scripts/arxiv_record.py" "YYMM.NNNNN"` with the actual ID. Check any pinned version and use the current record separately when necessary. Serialise arXiv requests with at least three seconds between them and respect server instructions. Do not send private files. A journal reference, acceptance comment or DOI is a lead. Verify it against the publication. Search by title, author and method even if all three fields are empty.
- If a service is blocked or incomplete, try the relevant official landing page, proceedings, registration agency or independent index. Preserve remaining gaps. Do not copy third-party metadata blindly. Check notices in both directions on the publisher's pages.
- Auxiliary checks read only files explicitly supplied. They support ordinary BibTeX citation records and common BibLaTeX cite records. They do not expand commands or determine reference-section scope. Treat wildcard inclusion and missing explicit cites separately. Verify suspicious results using the actual backend and rendered document.
- `--baseline` compares key frequencies. Any key changes block edits. Separately review each changed title, author or DOI to catch substitutions under unchanged keys. An approved correction may legitimately appear in this list.

## Field checks

- Check author order, full names, accents, particles, suffixes and compound surnames. Distinguish source omissions from style-driven truncation. For a corporate author, use `author = {{Example Vision Lab}}` when appropriate.
- Inspect entry type, date, venue, editors, publisher, volume, issue, pages, article number, DOI and URL according to the active backend. Check online-first and issue dates separately. DOI text does not determine publication year.
- Check CVF Open Access, IEEE Xplore, ACM DL, PMLR, NeurIPS, OpenReview, ACL Anthology or the relevant publisher. Prefer the record for the edition cited. Preserve consistent valid CVF pagination even if IEEE paginates differently. Avoid inventing pages for an article number.
- Protect terms such as `{DINOv2}`, `{ImageNet}`, `{3D}` and `{LoRA}` where the style changes case. Keep ordinary words available to the style. Check the rendered PDF before treating braces as a defect. Retain official title spelling.
- Standard page ranges use `123--135`. Preserve internal hyphens in `II-143--II-150`. Distinguish literal punctuation from LaTeX escaping, especially inside URL and DOI fields.
- Inspect crossref, xdata, strings, concatenation, aliases and custom fields with the actual backend. The helper provides review candidates, including possible duplicates. Never edit from an automated flag alone.

## Example evidence ledger (fictional)

| Key | Coverage | Evidence | Action |
| --- | --- | --- | --- |
| river | Partial | Proceedings title agrees, author order unresolved | Hold author change |
| prism | Unverified | No official record accessible | Retain preprint |

In a real audit include the exact source URLs and fields checked. Separate evidence gaps from disagreements. Missing permission to change a verified record does not lower the evidence quality.
