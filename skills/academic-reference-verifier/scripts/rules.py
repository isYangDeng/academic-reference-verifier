"""Conservative local review hints. None of these rules authorises an edit."""

from collections import Counter
from datetime import date
import re
from urllib.parse import unquote, urlsplit


def normalise_doi(value):
    return unquote(re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "",
                          value.strip(), flags=re.I)).lower()


def outside_braces(text):
    """Mask protected text, preserving offsets for BibTeX name boundaries."""
    depth = 0
    result = []
    for char in text:
        if char == '{':
            depth += 1
        result.append('~' if depth else char)
        if char == '}':
            depth -= 1
    return ''.join(result)


def split_names(value):
    start = 0
    for match in re.finditer(r'(?<!\S)and(?!\S)', outside_braces(value), re.I):
        yield value[start:match.start()].strip()
        start = match.end()
    if value:
        yield value[start:].strip()


def author_hints(value):
    plain = outside_braces(value)
    if re.search(r'\bet\s+al\b|\band\s+others\s*$', plain, re.I):
        yield 'AUTH.TRUNCATED verify full author list before style truncation'
    if ';' in plain or re.search(r'(^\s*and\b|\band\s+and\b|\band\s*$)', plain, re.I):
        yield 'AUTH.SEPARATOR check BibTeX name separators'
    names = list(split_names(value))
    signatures = [re.sub(r'[\W_]', '', n.casefold()) for n in names]
    if any(name and count > 1 for name, count in Counter(signatures).items()):
        yield 'AUTH.DUPLICATE check repeated author and omissions'
    for name in names:
        if name.startswith('{') and name.endswith('}'):
            continue
        if re.search(r'\b(?:Labs?|Laborator(?:y|ies)|Research Group|Foundation|Consortium|'
                     r'Corporation|University|Institute|Inc\.?|Ltd\.?|Organisation|'
                     r'Organization|Collaboration|Committee|Team|Association|Society|'
                     r'Council|Agency|Project|Centre|Center|OpenAI|Google|Microsoft)\b', name):
            yield 'AUTH.GROUP check corporate author braces'
            break
    if any(n.count(',') > 2 for n in names):
        yield 'AUTH.COMMAS check missing and separators or suffixes'


def title_hints(title):
    visible = outside_braces(title)
    # Case conversion is style-dependent. Leave maths and commands to the backend.
    visible = re.sub(r'\$[^$]*\$|\\[a-zA-Z]+', ' ', visible)
    tokens = re.findall(r'(?<![\w])[\w]+(?:[-.][\w]+)*(?:\+{1,2})?', visible)
    protect = []
    for token in tokens:
        if (re.search(r'[a-z0-9][A-Z]|[A-Z]{2}|[A-Z]\+', token)
                and token not in protect):
            protect.append(token)
    if protect:
        yield 'CASE.TERM check protection of ' + ', '.join(protect)
    for part in re.findall(r'\{([^{}]+)\}', title):
        words = part.split()
        if len(words) >= 5 and sum(w[0].isupper() for w in words) >= 3:
            yield 'CASE.BLOCK check excessive title or subtitle protection'
            break


def page_hints(pages):
    if re.search(r'[-–—]\s*$|^\s*[-–—]|---', pages):
        yield 'PAGE.TRUNCATED check incomplete page range'
    elif re.fullmatch(r'(?:[A-Za-z]+-?)?\d+\s*[-–—]\s*(?:[A-Za-z]+-?)?\d+', pages):
        yield 'PAGE.DASH check page range'
    elif re.fullmatch(r'[IVXLCDM]+-\d+', pages):
        yield 'PAGE.SINGLE verify whether the prefixed page needs an end page'
    match = re.fullmatch(r'([A-Za-z]+-?)?(\d+)\s*(?:--|[-–—])\s*([A-Za-z]+-?)?(\d+)', pages)
    if match:
        a, first, b, last = match.groups()
        if a == b and len(first) <= len(last) and int(first) > int(last):
            yield 'PAGE.ORDER descending page range'


ARXIV_ID = r'(?:\d{4}\.\d{4,5}|[a-z][a-z0-9.-]*/\d{7})(?:v[1-9]\d*)?'
ARXIV = re.compile(r'(?:arxiv(?:\s+preprint)?\s*[:.]\s*|arxiv\.org/(?:abs|pdf)/)('
                   + ARXIV_ID + r')(?![\w])', re.I)


def arxiv_ids(fields):
    ids = []
    for field in ('journal', 'journaltitle', 'note', 'url', 'doi', 'howpublished', 'eprint'):
        ids.extend(ARXIV.findall(fields.get(field, '')))
    eprint = fields.get('eprint', '')
    source = fields.get('archiveprefix', fields.get('eprinttype', '')).lower()
    if source in ('', 'arxiv') and re.fullmatch(ARXIV_ID, eprint, re.I):
        ids.append(eprint)
    return sorted(set(item.lower() for item in ids))


def identifier_hints(f, ids):
    url = f.get('url', '')
    if url:
        try:
            parsed = urlsplit(url)
            if parsed.scheme in ('http', 'https') and (not parsed.hostname or re.search(r'\s', url)):
                yield 'URL.SYNTAX check URL'
            if parsed.hostname in ('doi.org', 'dx.doi.org') and f.get('doi'):
                if normalise_doi(f['doi']) != normalise_doi(url.split('?', 1)[0].split('#', 1)[0]):
                    yield 'DOI.CONFLICT different DOI in URL'
        except ValueError:
            yield 'URL.SYNTAX check URL'
    if re.match(r'^(?:www\.|https?:[^/]|https?:/[^/])', url, re.I):
        yield 'URL.SCHEME check URL scheme'
    if re.search(r'^10\.\d+/https?://|doi\.org/(?:doi:|https?://)', f.get('doi', ''), re.I):
        yield 'DOI.PREFIX check repeated DOI prefix'
    if len(ids) > 1:
        yield 'PREPRINT.CONFLICT inconsistent arXiv identifiers or versions'
    if (f.get('archiveprefix') or f.get('eprinttype') or '').lower() == 'arxiv':
        if not re.fullmatch(ARXIV_ID, f.get('eprint', ''), re.I):
            yield 'PREPRINT.ID check arXiv eprint field'
    if ids and re.search(r'\b(accepted|presented|workshop|to appear|in press)\b',
                         ' '.join(f.get(key, '') for key in ('note', 'journal', 'howpublished')), re.I):
        yield 'PREPRINT.STATUS check the proceedings before changing publication status'
    if ids and f.get('doi') and not normalise_doi(f['doi']).startswith('10.48550/arxiv.'):
        yield 'PREPRINT.VERSION verify DOI and linked preprint describe the same work'


def date_hints(f):
    year = f.get('year', '')
    if year and not re.fullmatch(r'\d{4}[a-z]?', year):
        yield 'DATE.YEAR verify year or publication status'
    if year and re.match(r'^\d{4}', f.get('date', '')) and year[:4] != f['date'][:4]:
        yield 'DATE.CONFLICT compare year, online date and issue date'
    for key in ('date', 'urldate'):
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', f.get(key, '')):
            try:
                date.fromisoformat(f[key])
            except ValueError:
                yield 'DATE.INVALID check calendar date in ' + key


def venue_hints(f):
    venue = ' '.join(f.get(k, '') for k in
                     ('journal', 'journaltitle', 'booktitle', 'series', 'publisher',
                      'organization')).replace('{', '').replace('}', '')
    for token in re.findall(r'\b(?:pmlr|neurips|icml|aaai|cvpr|iccv|iclr)\b', venue, re.I):
        expected = 'NeurIPS' if token.lower() == 'neurips' else token.upper()
        if token != expected:
            yield 'VENUE.CASE check spelling of ' + expected
    pmlr = re.search(r'\bPMLR\b|Proceedings of Machine Learning Research', venue, re.I)
    if re.search(r'\bCEUR\b', venue, re.I) and not f.get('volume'):
        yield 'VENUE.SERIES check workshop series volume'
    if re.search(r'\bICML\b|International Conference on Machine Learning', venue, re.I):
        if not pmlr and not f.get('volume'):
            yield 'VENUE.ICML verify whether this edition belongs to a proceedings series'
    if pmlr and not f.get('volume'):
        yield 'VENUE.VOLUME check PMLR proceedings volume'
    if not any(f.get(k) for k in ('pages', 'eid', 'articleno', 'article-number', 'paper')):
        if pmlr or re.search(r'\b(?:AAAI|NeurIPS|CVPR|ICCV|ICML)\b|International Conference on Machine Learning|Advances in Neural '
                             r'Information Processing Systems', venue, re.I):
            yield 'VENUE.PAGES look for official pages or an article number'
        if re.search(r'\bCEUR\b', venue, re.I):
            yield 'VENUE.PAPER check workshop, series volume and paper identifier'
    if re.search(r'\b(?:LREC|ELRA)\b|Language Resources and Evaluation Conference', venue, re.I):
        if not (f.get('publisher') and (f.get('address') or f.get('location'))):
            yield 'VENUE.PLACE check publisher and conference location if required'


def completeness(kind, f, ids):
    if f.get('crossref') or f.get('xref') or f.get('xdata'):
        return
    dated = f.get('date') or f.get('year')
    if kind in ('article', 'inproceedings', 'conference', 'incollection', 'book', 'inbook',
                'techreport', 'report', 'thesis', 'phdthesis', 'mastersthesis'):
        if not (f.get('author') or (kind in ('book', 'inbook') and f.get('editor'))):
            yield 'FIELD.CREATOR check author or editor'
        if not dated:
            yield 'FIELD.DATE check publication year'
    if kind == 'article' and not (f.get('journal') or f.get('journaltitle') or ids):
        yield 'FIELD.JOURNAL check publication venue'
    if kind in ('inproceedings', 'conference', 'incollection') and not f.get('booktitle'):
        yield 'FIELD.BOOKTITLE check containing volume or event'
    if kind in ('book', 'inbook', 'incollection') and not f.get('publisher'):
        yield 'FIELD.PUBLISHER check book publisher'
    if kind in ('thesis', 'phdthesis', 'mastersthesis', 'techreport', 'report'):
        if not (f.get('institution') or f.get('school')):
            yield 'FIELD.INSTITUTION check institution'
    if kind in ('inbook', 'incollection') and not (
            f.get('pages') or f.get('chapter') or f.get('eid')):
        yield 'FIELD.CHAPTER verify chapter number or page range'
    if kind in ('online', 'www', 'electronic', 'misc', 'software', 'dataset'):
        if kind in ('online', 'www', 'electronic') and not (f.get('url') or f.get('doi')):
            yield 'URL.MISSING check resource locator'
        is_web = f.get('url') and not re.match(r'https?://(?:dx\.)?doi\.org/', f['url'], re.I)
        if kind != 'misc' or is_web or 'http' in f.get('howpublished', ''):
            note = f.get('note', '') + f.get('howpublished', '')
            if not (dated or f.get('urldate') or re.search(r'(?:access|retriev).{0,32}\d{4}', note, re.I)):
                yield 'DATE.WEB verify publication year or actual access date'
        if kind in ('software', 'dataset') or re.search(r'(?:github|gitlab)\.com/', f.get('url', '')):
            if not f.get('version') and not re.search(r'/releases/tag/|/commit/', f.get('url', '')):
                yield 'RESOURCE.VERSION check credited creator, release date and version'


def review(row):
    all_fields = row['fields']
    f = {k: v for k, v in all_fields.items() if k not in row['unresolved']}
    ids = arxiv_ids(f)
    row['arxiv_ids'] = ids
    if row['type'] in ('xdata', 'set'):
        return
    yield from author_hints(f.get('author', ''))
    if f.get('editor'):
        for hint in author_hints(f['editor']):
            yield hint + ' (editor)'
    if re.search(r'\b(retracted|withdrawn|erratum|corrigendum|expression of concern|retraction)\b',
                 ' '.join(f.get(k, '') for k in ('title', 'note', 'pubstate')), re.I):
        yield 'NOTICE.STATUS check the publisher notice and affected version'
    if f.get('journal') and f.get('booktitle') and row['type'] in ('article', 'inproceedings'):
        yield 'FIELD.MIXED verify conference and journal metadata belong to one edition'
    if row['type'] in ('misc', 'unpublished') and f.get('booktitle'):
        yield 'FIELD.TYPE check chapter or proceedings type'
    if row['type'] in ('inbook', 'incollection') and not f.get('editor') and not f.get('crossref'):
        yield 'FIELD.EDITOR check whether the volume is edited'
    for key in ('title', 'subtitle'):
        yield from title_hints(f.get(key, ''))
    yield from page_hints(f.get('pages', ''))
    yield from identifier_hints(f, ids)
    yield from date_hints(f)
    yield from venue_hints(f)
    yield from completeness(row['type'], all_fields, ids)
    for key in ('title', 'journal', 'booktitle', 'publisher'):
        if re.search(r'(?<!\\)[&%#_]', re.sub(r'\$[^$]*\$', '', f.get(key, ''))):
            yield 'TEX.SPECIAL check TeX special characters in ' + key


def venue_variants(rows):
    """Identify mixed short/full forms only within a known venue family."""
    forms = {}
    for row in rows:
        f = row['fields']
        for key in ('booktitle', 'journal', 'journaltitle'):
            if key in row['unresolved']:
                continue
            value = re.sub(r'[{}\s]+', ' ', f.get(key, '')).strip().lower()
            for short, long in [('neurips', 'advances in neural information processing systems'),
                                ('icml', 'international conference on machine learning'),
                                ('iccv', 'international conference on computer vision'),
                                ('cvpr', 'conference on computer vision and pattern recognition')]:
                if long in value:
                    style = 'full'
                elif re.fullmatch(short + r'(?: \d{4})?', value):
                    style = 'short'
                else:
                    continue
                if short in forms and forms[short] != style:
                    row['alerts'].append('VENUE.STYLE compare short and full venue names for ' + short)
                forms.setdefault(short, style)
