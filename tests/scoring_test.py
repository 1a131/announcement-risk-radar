import sys, pathlib, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from collect import score, classify
import json
RULES=json.loads((pathlib.Path(__file__).resolve().parents[1]/'data/rules.json').read_text(encoding='utf-8'))
LIT=next(c for c in RULES['categories'] if c['id']=='litigation')
FREEZE=next(c for c in RULES['categories'] if c['id']=='freeze')

class ScoringTest(unittest.TestCase):
    def test_amount_boundaries(self):
        for ratio,impact in [(4.99,0),(5,1),(19.99,1),(20,2)]:
            s=score('关于重大诉讼的公告',f'本次诉讼金额合计为1200万元，占公司最近一期经审计净资产的{ratio}%。',LIT)
            self.assertEqual(s['impact'],impact)
    def test_unknown_is_not_zero_risk(self):
        s=score('关于诉讼的公告','涉案金额1000万元，净利润下降25%。',LIT)
        self.assertIsNone(s['ratio']);self.assertEqual(s['value'],4)
    def test_rule_threshold_not_event_ratio(self):
        s=score('累计诉讼公告','累计诉讼金额为1000万元。根据规定，涉案金额占净资产10%以上时需披露。',LIT)
        self.assertIsNone(s['ratio'])
    def test_relief(self):
        self.assertEqual(score('关于银行账户全部解除冻结的公告','公司银行账户解除冻结。',FREEZE)['value'],1)
    def test_partial_new_or_proposed_relief(self):
        for title in ['关于部分账户解除冻结的公告','关于解除冻结及新增冻结的公告','关于解除冻结及轮候冻结的公告','关于拟解除冻结的公告']:
            self.assertEqual(score(title,'账户冻结事项。',FREEZE)['relief'],0,title)
    def test_category_highest_base(self):
        self.assertEqual(classify('关于诉讼及债务逾期的公告',RULES)['id'],'default')
    def test_release_pledge_is_not_release_freeze(self):
        self.assertEqual(score('关于股份解除质押及冻结的公告','股份发生冻结。',FREEZE)['relief'],0)
    def test_routine_bond_risk_excluded(self):
        self.assertIsNone(classify('关于可转换公司债券投资者适当性的风险提示性公告',RULES))

if __name__=='__main__':unittest.main()
