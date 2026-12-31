"""Research-only isolated identity prototype for ONE previously selected public article.
No network, no source admission, no change to the original query-free identity.
"""
from publisher_capture_identity import identity, canonical, sha

DOCUMENTED_SOURCE = 'https://github.com/github/docs/blob/4810584fb4e8cbac9a162cda0bdcad0b35de0dea/content/get-started/using-github-docs/github-docs-api.md'
ARTICLE_PATH = '/en/get-started/start-your-journey/what-is-github'
BODY_ENDPOINT = 'https://docs.github.com/api/article/body'
SELECTED_URL = BODY_ENDPOINT + '?pathname=' + ARTICLE_PATH

def query_identity(*, url, media, observed_utc, raw, publisher_version=None, etag=None, last_modified=None):
    if url != SELECTED_URL or media not in ('text/plain', 'text/markdown') or any(x is not None for x in (publisher_version, etag, last_modified)):
        raise ValueError('only the exact preregistered article-body representation is permitted')
    # Reuse the strict body/time/media/declared-version validator, but do not use its query-free capture ID.
    checked = identity(url=BODY_ENDPOINT,media=media,observed_utc=observed_utc,raw=raw,publisher_version=publisher_version,etag=etag,last_modified=last_modified)
    checked.pop('capture_id');checked.pop('content_id');checked['schema']='publisher-fixed-query-capture/1';checked['url']=url;checked['article_path']=ARTICLE_PATH;checked['representation']='documented_article_body_markdown';checked['contract_source']=DOCUMENTED_SOURCE
    return {**checked,'capture_id':'capture:'+sha(canonical(checked)),'content_id':'sha256:'+checked['body_sha256']}

def verify_query(receipt, raw):
    expected=query_identity(url=receipt['url'],media=receipt['media_type'],observed_utc=receipt['observed_utc'],raw=raw,publisher_version=receipt['publisher_version'],etag=receipt['etag'],last_modified=receipt['last_modified'])
    if receipt!=expected:raise ValueError('fixed query receipt mismatch')
    return True
