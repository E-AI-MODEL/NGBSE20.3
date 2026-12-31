import unittest
from qualified_docs_query_identity import query_identity, verify_query, SELECTED_URL, BODY_ENDPOINT
from publisher_capture_identity import identity

class FixedQueryTest(unittest.TestCase):
    def test_selected(self):
        x=query_identity(url=SELECTED_URL,media='text/markdown',observed_utc='2026-01-01T00:00:00+00:00',raw=b'inert fixture');self.assertTrue(verify_query(x,b'inert fixture'));self.assertEqual(x['url'],SELECTED_URL);self.assertNotEqual(x['capture_id'],identity(url=BODY_ENDPOINT,media='text/markdown',observed_utc='2026-01-01T00:00:00+00:00',raw=b'inert fixture')['capture_id'])
        with self.assertRaises(ValueError):verify_query(x,b'changed fixture')
    def test_deny_other_queries(self):
        for url in (BODY_ENDPOINT,SELECTED_URL+'&apiVersion=2022-11-28',SELECTED_URL+'&pathname=/en/other',SELECTED_URL+'#fragment',SELECTED_URL.replace('https://','http://'),SELECTED_URL.replace('docs.github.com','docs.github.com.example.invalid'),SELECTED_URL.replace('docs.github.com','docs.github.com:443'),SELECTED_URL.replace('pathname=/','pathname=%2F'),SELECTED_URL.replace('what-is-github','other'),SELECTED_URL+'&token=fixture-only'):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):query_identity(url=url,media='text/markdown',observed_utc='2026-01-01T00:00:00+00:00',raw=b'inert fixture')
    def test_existing_guard_and_media(self):
        with self.assertRaises(ValueError):identity(url=SELECTED_URL,media='text/markdown',observed_utc='2026-01-01T00:00:00+00:00',raw=b'inert fixture')
        with self.assertRaises(ValueError):query_identity(url=SELECTED_URL,media='text/markdown',observed_utc='2026-01-01T00:00:00+00:00',raw=b'inert fixture',publisher_version={'version':'unverified'})
        for media in ('text/html','application/json'):
            with self.assertRaises(ValueError):query_identity(url=SELECTED_URL,media=media,observed_utc='2026-01-01T00:00:00+00:00',raw=b'inert fixture')
if __name__=='__main__':unittest.main()
