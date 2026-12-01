import tempfile
import unittest
from pathlib import Path
import pandas as pd
import config
from data_handler import validate, load_existing
from locker import make_lockers, draw
from excel_export import save_excel, save_csvs
from pdf_export import layout

class CoreTests(unittest.TestCase):
    def test_validate_and_duplicates(self):
        df = pd.DataFrame([{'id':'001', 'name':'가', 'phone':'010'}, {'id':'001', 'name':'나', 'phone':'010'}, {'id':'002', 'name':'', 'phone':'010'}])
        valid, issues = validate(df, {'학번':'id', '이름':'name', '전화번호':'phone'}, r'\d{3}')
        self.assertEqual(valid[0]['학번'], '001')
        self.assertEqual([x['구분'] for x in issues], ['중복', '오류'])

    def test_draw_and_roundtrip(self):
        lockers = make_lockers('AB', 10, 'A3')
        self.assertEqual(lockers[:4], ['A1', 'A2', 'A4', 'A5'])
        people = [{'학번':f'{i:03}', '이름':'학생', '전화번호':'010'} for i in range(25)]
        assigned, waiting, empty = draw(people, lockers)
        self.assertEqual((len(assigned), len(waiting), len(empty)), (19, 6, 0))
        self.assertEqual(len({x['사물함 번호'] for x in assigned}), 19)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'result.xlsx'
            save_excel(path, assigned, waiting, empty)
            save_csvs(d, assigned, waiting)
            self.assertEqual(load_existing(path), [{k:v for k,v in x.items() if k in ['사물함 번호','학번','이름']} for x in assigned])
            self.assertEqual(list(pd.read_excel(path, sheet_name='배정자').columns), ['이름', '학번', '사물함 번호'])
            self.assertEqual(list(pd.read_csv(Path(d) / '사물함 배정결과.csv').columns), ['이름', '학번', '사물함 번호'])
            self.assertTrue((Path(d) / '사물함 배정결과.csv').read_bytes().startswith(b'\xef\xbb\xbf'))

    def test_layout(self):
        self.assertEqual(layout(50, 30, 2, 2, 10)[-2:], (3, 8))
        self.assertEqual(layout(config.LABEL_WIDTH, config.LABEL_HEIGHT, config.LABEL_GAP_X, config.LABEL_GAP_Y, config.PAGE_MARGIN)[-2:], (2, 8))
        with self.assertRaises(ValueError): layout(500, 30, 0, 0, 10)

    def test_default_lockers_fill_in_order(self):
        lockers = make_lockers(config.ROWS, config.COLUMNS, start_column=config.START_COLUMN)
        self.assertEqual((len(lockers), lockers[0], lockers[-1]), (60, 'A3', 'E14'))
        people = [{'학번': str(i), '이름': '학생', '전화번호': '010'} for i in range(20)]
        assigned, waiting, empty = draw(people, lockers)
        self.assertEqual([x['사물함 번호'] for x in assigned], lockers[:20])
        self.assertEqual((len(waiting), len(empty)), (0, 40))

if __name__ == '__main__': unittest.main()
