"""Retrieve publication leads for one public arXiv ID. No automatic conversions."""
import argparse
import json
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from rules import ARXIV_ID


def lookup(identifier):
    if not re.fullmatch(ARXIV_ID, identifier, re.I):
        raise ValueError('expected a bare arXiv identifier, optionally versioned')
    url = 'https://export.arxiv.org/api/query?' + urlencode({'id_list': identifier})
    request = Request(url, headers={'User-Agent': 'AcademicReferenceVerifier/1.1 '
                       '(https://github.com/isYangDeng/academic-reference-verifier)'})
    with urlopen(request, timeout=20) as response:
        feed = ElementTree.fromstring(response.read(1_000_000))
    entries = feed.findall('{*}entry')
    if len(entries) != 1:
        raise ValueError('expected one record')
    entry = entries[0]

    def field(name):
        return ' '.join(entry.findtext('{*}' + name, '').split())

    actual = field('id').split('/abs/')[-1]
    suffix = '' if re.search(r'v\d+$', identifier, re.I) else r'(?:v\d+)?'
    if not re.fullmatch(re.escape(identifier) + suffix, actual, re.I):
        raise ValueError('arXiv returned another record or version')
    result = {name: field(name) for name in ('title', 'published', 'updated', 'journal_ref',
                                             'doi', 'comment')}
    result['authors'] = [name.text for name in entry.findall('{*}author/{*}name')]
    result['identifier'] = actual
    result['source'] = url
    if not result['title'] or not result['authors']:
        raise ValueError('incomplete response')
    if result['journal_ref'] or result['doi']:
        result['next'] = 'Confirm the candidate publication with its publisher.'
    else:
        result['next'] = 'Search official proceedings by title, authors and method.'
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('identifier')
    try:
        print(json.dumps(lookup(parser.parse_args().identifier), indent=2))
    except (OSError, ValueError, ElementTree.ParseError) as exc:
        sys.exit(f'Unverified: {exc}')
