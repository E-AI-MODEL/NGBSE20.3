"""Non-Git publisher capture identity; separate byte, observation and declared version.

A cryptographic digest identifies captured bytes, not a publisher revision.
Opaque validators are recorded but are never treated as cross-resource identity.
This module is deliberately not a replacement for the existing Git-pinned
targeted admission or a permission to collect a source.
"""
import hashlib, json, re
from datetime import datetime
from urllib.parse import urlsplit

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()

def identity(*, url, media, observed_utc, raw, publisher_version=None,
             etag=None, last_modified=None):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.fragment or u.query:
        raise ValueError('exact public HTTPS resource identifier required')
    d=datetime.fromisoformat(observed_utc.replace('Z','+00:00'))
    if d.utcoffset() is None or d.utcoffset().total_seconds()!=0:
        raise ValueError('UTC observation required')
    if not isinstance(raw,bytes) or not raw or not isinstance(media,str) or not re.fullmatch(r'[a-z0-9!#$&^_.+-]+/[a-z0-9!#$&^_.+-]+',media):
        raise ValueError('nonempty exact body and media type required')
    if publisher_version is not None and (not isinstance(publisher_version,dict) or not publisher_version or any(not isinstance(k,str) or not isinstance(v,str) or not k or not v for k,v in publisher_version.items())):
        raise ValueError('publisher-declared version fields required or explicit null')
    v={'schema':'publisher-capture-identity/1','url':url,'media_type':media,'observed_utc':observed_utc,'body_bytes':len(raw),'body_sha256':sha(raw),'publisher_version':publisher_version,'etag':etag,'last_modified':last_modified}
    return {**v,'capture_id':'capture:'+sha(canonical(v)),'content_id':'sha256:'+v['body_sha256']}

def verify(receipt, raw):
    expected=identity(url=receipt['url'],media=receipt['media_type'],observed_utc=receipt['observed_utc'],raw=raw,publisher_version=receipt['publisher_version'],etag=receipt['etag'],last_modified=receipt['last_modified'])
    if receipt!=expected:
        raise ValueError('capture receipt mismatch')
    return True
