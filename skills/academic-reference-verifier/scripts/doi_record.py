"""Retrieve one public Crossref record for comparison. No files are written."""

import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

from check_bib import normalise_doi, read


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
              'page', 'article-number', 'update-to', 'relation', 'URL')
    return {'source': url, 'metadata': {k: record[k] for k in fields if k in record}}


def normal(text):
    return re.sub(r'[\W_]', '', text.casefold())


def compare(fields, metadata):
    """Flag literal differences for human review. Never infer a match."""
    hints = []
    titles = metadata.get('title') or []
    if not titles or not fields.get('title'):
        hints.append('title unavailable')
    elif normal(fields['title']) != normal(titles[0]):
        hints.append('check title and work identity')
    names = metadata.get('author') or []
    local = re.split(r'\s+and\s+', fields.get('author', ''), flags=re.I)
    if not names or not fields.get('author') or not all(n.get('family') for n in names):
        hints.append('author comparison unavailable')
    elif len(local) != len(names):
        hints.append('check author count')
    else:
        for entry, person in zip(local, names):
            # A hint only. Compound names, accents and TeX can differ.
            surname = normal(person['family'])
            if ',' in entry:
                matches = normal(entry.split(',', 1)[0]) == surname
            else:
                matches = normal(entry).endswith(surname)
            if not matches:
                hints.append('check surnames and author order')
                break
    return hints


def report(doi, bib=None):
    matches = []
    if bib:
        matches = [row for row in read(bib) if
                   normalise_doi(row['fields'].get('doi', '')) == normalise_doi(doi)]
        if not matches:
            raise ValueError('no matching DOI field in bibliography')
    result = lookup(doi)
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
