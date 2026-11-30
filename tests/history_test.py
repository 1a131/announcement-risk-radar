import sys,pathlib,json,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from update import merge_history

class HistoryTest(unittest.TestCase):
    def setUp(self):self.data=json.loads((ROOT/'data/seed.json').read_text(encoding='utf-8'))
    def test_repeated_batch_keeps_history(self):
        merged=merge_history(self.data,self.data)
        self.assertEqual(len(merged['events']),len(self.data['events']))
        self.assertEqual(merged['meta']['windowStart'],'2026-11-01')
    def test_partial_query_is_not_success(self):
        self.data['meta']['queryComplete']=False
        with self.assertRaises(ValueError):merge_history(self.data,self.data)
    def test_failed_reparse_preserves_existing_score(self):
        batch=json.loads(json.dumps(self.data));e=next(e for e in batch['events'] if e.get('score'));ident=e['id'];e['score']=None
        merged=merge_history(self.data,batch)
        self.assertIsNotNone(next(e for e in merged['events'] if e['id']==ident)['score'])

if __name__=='__main__':unittest.main()
