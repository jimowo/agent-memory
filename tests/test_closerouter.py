import unittest,tempfile
from unittest.mock import patch
from memo_field import closerouter as cr
from memo_field import enrichment

class Routing(unittest.TestCase):
    def test_cache_and_offline(self):
        with tempfile.TemporaryDirectory() as d,patch("memo_field.closerouter.complete") as send:
            payload={"model":"example"}
            send.return_value={"choices":[{}]}
            with self.assertRaises(ValueError):
                cr.Chat(None,1,d).post(cr.PATH,payload)
            cr.Chat(cr.KEY,1,d).post(cr.PATH,payload)
            cr.Chat(None,1,d).post(cr.PATH,payload)
            send.assert_called_once_with(payload)
            with self.assertRaises(ValueError):
                cr.Chat(cr.KEY,1,d).post("/v1/rerank",payload)
    def test_split(self):
        with patch("memo_field.closerouter.complete") as chat,patch("memo_field.enrichment.HTTPConnection") as local:
            local.return_value.getresponse.return_value.status=200
            local.return_value.getresponse.return_value.read.return_value=b"{}"
            enrichment.post(cr.PATH,{},8000)
            for path in ("/v1/embeddings","/v1/rerank"):
                enrichment.post(path,{},8000)
            chat.assert_called_once_with({})
            self.assertEqual(local.call_count,2)
