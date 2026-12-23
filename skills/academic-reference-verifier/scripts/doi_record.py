"""Retrieve one public Crossref record for comparison. No files are written."""

import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

from check_bib import read
from rules import normalise_doi, split_names


def lookup(value):
    doi = normalise_doi(value)
    if not re.fullmatch(r'10\.\d{4,9}/\S+', doi):
        raise ValueError('expected a DOI such as 10.1234/example')
    url = 'https://api.crossref.org/works/' + quote(doi, safe='')
    request = Request(url, headers={'User-Agent': 'AcademicReferenceVerifier/1.0 '
                       '(https://github.com/isYangDeng/academic-reference-verifier)'})
    with urlopen(request, timeout=15) as response:
        record = json.load(response)['message']
    if normalise_doi(record['DOI']) != doi:
        raise ValueError('returned DOI differs from requested DOI')
    fields = ('DOI', 'title', 'author', 'container-title', 'publisher', 'type',
              'published-print', 'published-online', 'issued', 'volume', 'issue',
              "page", "article-number", "update-to", "updated-by", "relation", "URL",
              "subtitle", "editor", "event", "published", "edition-number")
    return {'source': url, 'metadata': {k: record[k] for k in fields if k in record}}


def normal(text):
    return re.sub(r'[\W_]', '', text.casefold())


def author_checks(value, people):
    local = list(split_names(value))
    if not local or not people:
        yield 'author comparison unavailable'
        return
    if len(local) != len(people):
        yield 'check author count'
    for index, (entry, person) in enumerate(zip(local, people), 1):
        if person.get('name'):
            if normal(entry) != normal(person['name']):
                yield f'check corporate author at position {index}'
            continue
        if not person.get('family'):
            yield 'author comparison unavailable'
            continue
        surname = normal(person['family'])
        if ',' in entry:
            family, given = entry.split(',', 1)
            matches = normal(family) == surname
            given = given.split(',')[-1]
        else:
            words = entry.split()
            size = len(person['family'].split())
            matches = normal(' '.join(words[-size:])) == surname
            given = ' '.join(words[:-size])
        if not matches:
            yield 'check surnames and author order'
            continue
        given = normal(given)
        remote = normal(person.get('given') or '')
        if remote and (given[:1] != remote[:1] or
                       (min(len(given), len(remote)) > 2 and given != remote)):
            yield f'check given name at position {index}'


def publication_checks(fields, metadata):
    dates = set()
    for key in ('published-print', 'published-online', 'issued', 'published'):
        parts = (metadata.get(key) or {}).get('date-parts')
        if parts and parts[0] and parts[0][0]:
            dates.add(str(parts[0][0]))
    year = (fields.get('year') or fields.get('date', ''))[:4]
    if dates and year not in dates:
        yield 'check publication year'
    elif len(dates) > 1:
        yield 'compare online and issue years before selecting edition'
    for local, remote in [('volume', 'volume'), ('number', 'issue'),
                          ('pages', 'page'), ('edition', 'edition-number')]:
        expected = metadata.get(remote)
        if not expected:
            continue
        actual = fields.get(local) or fields.get(remote)
        if not actual:
            if local == 'pages' and (fields.get('eid') or fields.get('articleno')):
                continue
            yield 'check missing ' + local
        elif re.sub(r'[-–—]+', '-', str(actual).strip()).casefold() != re.sub(
                r'[-–—]+', '-', str(expected).strip()).casefold():
            yield 'compare pagination and edition' if local == 'pages' else 'check ' + local
    article = metadata.get('article-number')
    if article and str(article) not in (fields.get('eid'), fields.get('articleno'),
                                        fields.get('article-number'), fields.get('pages')):
        yield 'check article identifier'
    venues = metadata.get('container-title') or []
    venue = fields.get('journal') or fields.get('journaltitle') or fields.get('booktitle')
    if venues and normal(venue or '') not in [normal(v) for v in venues]:
        yield 'check venue and accepted abbreviations'
    if metadata.get('type') == 'book-chapter':
        yield 'verify chapter, parent book, editors and publisher'
    if fields.get('publisher') and metadata.get('publisher'):
        if normal(fields['publisher']) != normal(metadata['publisher']):
            yield 'check publisher and imprint'


def notices(metadata):
    for key in ('update-to', 'updated-by'):
        for notice in metadata.get(key) or []:
            yield f"review {key} {notice.get('type', 'notice')} {notice.get('DOI', '')}".strip()
    relations = metadata.get('relation') or {}
    for key in ('is-preprint-of', 'has-preprint', 'is-version-of', 'has-version',
                'is-correction-of', 'is-corrected-by', 'is-retraction-of', 'is-retracted-by'):
        for related in relations.get(key) or []:
            yield f"verify {key} {related.get('id', '')}".strip()


def compare(fields, metadata):
    """Compare a local entry with candidate evidence. Never infer a match."""
    hints = []
    titles = metadata.get('title') or []
    if not titles or not fields.get('title'):
        hints.append('title unavailable')
    else:
        subtitle = (metadata.get('subtitle') or [''])[0]
        if normal(fields['title'] + fields.get('subtitle', '')) != normal(titles[0] + subtitle):
            hints.append('check title and work identity')
    hints.extend(author_checks(fields.get('author', ''), metadata.get('author')))
    hints.extend(publication_checks(fields, metadata))
    hints.extend(notices(metadata))
    return list(dict.fromkeys(hints))


def report(doi, bib=None):
    matches = []
    if bib:
        matches = [row for row in read(bib) if
                   normalise_doi(row['fields'].get('doi', '')) == normalise_doi(doi)]
        if not matches:
            raise ValueError('no matching DOI field in bibliography')
    result = lookup(doi)
    result['notices'] = list(notices(result['metadata']))
    if bib:
        result['review'] = [
            {'key': row['key'], 'hints': compare(row['fields'], result['metadata'])}
            for row in matches]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('doi')
    parser.add_argument('--bib', type=Path, help='compare matching local DOI fields')
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.doi, args.bib), indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f'Unverified: {exc}')
