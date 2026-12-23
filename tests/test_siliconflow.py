import unittest
from unittest.mock import patch
import json
from memo_field import memo_siliconflow as sf


class Integration(unittest.TestCase):
    @patch("memo_field.memo_siliconflow.HTTPSConnection")
    def test_flow(self,http):
        c = sf.Client("dummy")
        response = http.return_value.getresponse.return_value
        response.status = 200
        def read():
            path,body = http.return_value.request.call_args.args[1:3]
            if path=="/v1/embeddings":
                return b'{"data":[{"embedding":[1,2]}]}'
            docs=json.loads(body)["documents"]
            return json.dumps({"results":[dict(index=i,relevance_score=int("vLLM" in d)) for i,d in enumerate(docs)]})
        response.read.side_effect=read
        with patch.object(sf.Path,"read_text",return_value="dummy"):
            self.assertTrue(sf.smoke(c))
        self.assertEqual(c.remaining,0)
        self.assertEqual(http.call_count,3)
        with self.assertRaises(ValueError):
            c.post("/v1/rerank",{})

    @patch("memo_field.memo_siliconflow.HTTPSConnection")
    def test_blocked(self,http):
        http.return_value.connect.side_effect=PermissionError()
        with patch.object(sf.Path,"read_text") as read:
            with self.assertRaises(PermissionError):
                sf.smoke(sf.Client("dummy"))
            read.assert_not_called()
