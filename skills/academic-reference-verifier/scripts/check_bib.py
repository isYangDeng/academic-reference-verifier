"""Read-only BibTeX inventory, issue hints and citation-key comparison."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

from rules import normalise_doi, review, venue_variants


class Reader:
    """Scan literal fields without expanding TeX, strings or inheritance."""

    def __init__(self, text):
        self.text = text
        self.pos = 0

    def error(self, reason):
        line = self.text.count("\n", 0, self.pos) + 1
        raise ValueError(f"line {line}: {reason}")

    def take(self, pattern):
        match = re.compile(pattern).match(self.text, self.pos)
        if not match:
            self.error(f"expected {pattern}")
        self.pos = match.end()
        return match.group()

    def space(self):
        self.take(r"(?:\s+|%[^\n]*)*")

    def peek(self):
        return self.text[self.pos:self.pos + 1]

    def group(self):
        opener = self.take(r'["{(]')
        end = {'"': '"', '{': '}', '(': ')'}[opener]
        start = self.pos
        depth = 0
        while self.pos < len(self.text):
            char = self.peek()
            self.pos += 1
            if char == end and depth == 0:
                return self.text[start:self.pos - 1]
            if char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth < 0:
                    self.error("unexpected closing brace")
        self.error(f"unterminated {opener} group")

    def value(self):
        parts = []
        literal = True
        while True:
            self.space()
            if self.peek() in ('"', '{'):
                parts.append(self.group())
            else:
                token = self.take(r'[^,\s#{}()"]+')
                literal &= token.isdigit()
                parts.append(token)
            self.space()
            if self.peek() != '#':
                return ''.join(parts).strip(), literal
            self.pos += 1

    def entries(self):
        header = re.compile(r'(?m)^[ \t]*%[^\n]*|@([a-zA-Z][\w-]*)\s*(?=[{(])')
        while True:
            match = header.search(self.text, self.pos)
            if not match:
                return
            self.pos = match.end()
            if not match[1]:
                continue
            kind = match[1].lower()
            if kind in ('comment', 'preamble', 'string'):
                self.group()
                continue
            end = '}' if self.take(r'[{(]') == '{' else ')'
            self.space()
            key = self.take(r'[^,\s{}()]+')
            self.space()
            fields, alerts, unresolved = {}, [], []
            while self.peek() == ',':
                self.pos += 1
                self.space()
                if self.peek() == end:
                    break
                field = self.take(r'[\w.:-]+').lower()
                self.space()
                self.take('=')
                value, literal = self.value()
                if field in fields:
                    alerts.append('duplicate field ' + field)
                fields[field] = value
                if not literal:
                    unresolved.append(field)
            self.take(re.escape(end))
            yield dict(key=key, type=kind, fields=fields, unresolved=unresolved,
                       alerts=alerts)


def inspect(text):
    rows = list(Reader(text.lstrip('\ufeff')).entries())
    if not rows:
        raise ValueError("no entries detected")
    seen = {}
    for row in rows:
        fields, alerts = row['fields'], row['alerts']
        if not fields.get('title') and row['type'] not in ('xdata', 'set'):
            alerts.append('check missing or inherited title')
        alerts.extend(review(row))
        doi = normalise_doi(fields.get('doi', ''))
        if doi and 'doi' not in row['unresolved'] and not re.fullmatch(r'10\.\d{4,9}/\S+', doi):
            alerts.append('check DOI syntax')
        title = re.sub(r'[{}\s]+', ' ', fields.get('title', '')).strip().casefold()
        for field, value in [('key', row['key']), ('doi', doi), ('title', title)]:
            if not value or field in row['unresolved']:
                continue
            identity = (field, value)
            if identity in seen:
                alerts.append('repeated ' + field + ' with ' + seen[identity])
            else:
                seen[identity] = row['key']
    venue_variants(rows)
    known = {}
    seen_preprints = {}
    for row in rows:
        key = row['key'].casefold()
        if key in known and known[key] != row['key']:
            row['alerts'].append('KEY.CASE case collision with ' + known[key])
        known[key] = row['key']
        for identifier in {re.sub(r'v\d+$', '', v) for v in row['arxiv_ids']}:
            if identifier in seen_preprints:
                row['alerts'].append('PREPRINT.REPEAT compare versions with ' + seen_preprints[identifier])
            seen_preprints[identifier] = row['key']
    return rows


def read(path):
    return inspect(path.read_text(encoding='utf-8-sig'))


def regressions(original, rows):
    changes = []
    by_key = {row['key']: row for row in original}
    for row in rows:
        if row['key'] not in by_key:
            continue
        previous = by_key[row['key']]['fields']
        current = row['fields']
        for key in ('title', 'doi', 'author'):
            if not previous.get(key):
                continue
            normal = normalise_doi if key == 'doi' else identity_text
            if normal(previous[key]) != normal(current.get(key, '')):
                changes.append((row['key'], key))
    return changes


def identity_text(value):
    return re.sub(r'[\s{}]', '', value).casefold()


def citation_coverage(paths, rows):
    # Only read explicitly supplied auxiliary files. Never follow \@input paths.
    citations = set()
    for path in paths:
        data = path.read_text(encoding='utf-8-sig')
        for group in re.findall(r'(?m)^\s*\\(?:citation|abx@aux@cite(?:\{[^}]*\})?)\{([^}]+)\}', data):
            citations.update(s.strip() for s in group.split(',') if s.strip())
    if not citations:
        raise ValueError('no supported citation records in supplied auxiliary files')
    wildcard = '*' in citations
    citations.discard('*')
    keys = {row['key'] for row in rows}
    aliases = {v.strip() for row in rows for v in row['fields'].get('ids', '').split(',')}
    return dict(wildcard=wildcard, missing=sorted(citations - keys - aliases),
                not_explicitly_cited=sorted(keys - citations))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bib', type=Path)
    parser.add_argument('--baseline', type=Path, help='original bibliography')
    parser.add_argument('--aux', action='append', type=Path, help='compare explicit citation keys, repeat for included aux files')
    parser.add_argument('--json', action='store_true', help='include all entry fields')
    args = parser.parse_args()
    try:
        rows = read(args.bib)
        keys = Counter(row['key'] for row in rows)
        original = read(args.baseline) if args.baseline else []
        before = Counter(row['key'] for row in original) if args.baseline else keys
        changes = regressions(original, rows)
        coverage = citation_coverage(args.aux, rows) if args.aux else None
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    findings = [(row['key'], issue) for row in rows for issue in row['alerts']]
    if coverage:
        findings.extend((k, 'CITE.MISSING citation absent from this file') for k in coverage['missing'])
    result = dict(identity_changes=changes, coverage=coverage, entries=len(rows), unique_keys=len(keys),
                  doi_fields=sum(bool(r['fields'].get('doi')) for r in rows),
                  findings=len(findings), removed=dict(before - keys),
                  added=dict(keys - before), records=rows)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{len(rows)} entries | {len(keys)} unique keys | {len(findings)} review items")
        for key, issue in findings:
            print(f"  {key}: {issue}")
        if coverage:
            print('Wildcard inclusion:', coverage['wildcard'])
            print('Without explicit citation:', ', '.join(coverage['not_explicitly_cited']) or 'none')
        for key, field in changes:
            print(f"  {key}: confirm changed {field} against original")
        if args.baseline:
            print("Keys unchanged" if before == keys else
                  f"KEY DRIFT: removed {result['removed']}, added {result['added']}")
    if before != keys:
        return 2
    return int(bool(findings))


if __name__ == '__main__':
    sys.exit(main())
