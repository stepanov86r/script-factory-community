import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from factory.runner import execute

class RussianCsvTests(unittest.TestCase):
    def test_cp1251_conversion_preserves_source_and_cyrillic(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'input.csv';before='имя;сумма\nАнна;1,25\nИван;2,50\n'.encode('cp1251');src.write_bytes(before)
            r=execute('BZ01',{'path':str(src),'encoding':'cp1251','delimiter':';'},record=False)
            self.assertTrue(r['ok'],r);self.assertEqual(r['data']['columns'],['имя','сумма'])
            out=p/'out.json';r=execute('BZ06',{'path':str(src),'encoding':'cp1251','delimiter':';','output':str(out),'apply':True},record=False)
            self.assertTrue(r['ok'],r);self.assertEqual(json.loads(out.read_text('utf8'))[0]['имя'],'Анна')
            self.assertEqual(src.read_bytes(),before)
    def test_decimal_comma_is_explicit_and_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input.csv';p.write_bytes('сумма\n1,25\n2,50\n'.encode('cp1251'))
            r=execute('BZ05',{'path':str(p),'encoding':'cp1251','delimiter':';','column':'сумма','decimal_separator':','},record=False)
            self.assertTrue(r['ok'],r);self.assertEqual(r['data']['sum'],'3.75');self.assertTrue(r['data']['complete'])
    def test_repeated_merge_inputs_rejected_before_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'a.csv';b=p/'b.csv';out=p/'out.csv'
            a.write_text('name\na\n');b.write_text('name\nb\n')
            r=execute('BZ02',{'path':str(a),'inputs':[str(b),str(b)],'output':str(out),'apply':True},record=False)
            self.assertFalse(r['ok']);self.assertFalse(out.exists())
    def test_wide_header_report_is_bounded(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'wide.csv';p.write_text(','.join('column'+str(i) for i in range(50))+'\n')
            r=execute('BZ01',{'path':str(p)},record=False)
            self.assertTrue(r['ok'],r);self.assertEqual(r['data']['column_count'],50)
            self.assertLessEqual(len(r['data']['columns']),20);self.assertTrue(r['data']['columns_truncated'])
    def test_malformed_quotes_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.csv';p.write_text('name,value\n"unclosed,value\n')
            self.assertFalse(execute('BZ01',{'path':str(p)},record=False)['ok'])
    def test_formula_warning_includes_merged_rows(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'a.csv';b=p/'b.csv'
            a.write_text('name\nsafe\n');b.write_text('name\n=1+1\n')
            r=execute('BZ02',{'path':str(a),'inputs':[str(b)],'output':str(p/'out.csv')},record=False)
            self.assertTrue(r['ok'],r);self.assertEqual(r['data']['formula_like_cells'],1)
    def test_unsupported_encoding_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.csv';p.write_text('x\n1\n')
            self.assertFalse(execute('BZ01',{'path':str(p),'encoding':'utf-7'},record=False)['ok'])

    def test_cli_accepts_explicit_locale_parameters(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input.csv';p.write_bytes('сумма\n1,25\n2,50\n'.encode('cp1251'))
            r=subprocess.run([sys.executable,str(ROOT/'sf.py'),'run','BZ05','--path',str(p),'--encoding','cp1251','--delimiter',';','--column','сумма','--decimal-separator',','],capture_output=True,encoding='utf8')
            self.assertEqual(r.returncode,0,r.stdout)
            self.assertEqual(json.loads(r.stdout)['data']['sum'],'3.75')

    def test_wide_export_keeps_all_columns(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'wide.csv';out=p/'wide.json'
            headers=['c'+str(i) for i in range(50)]
            src.write_text(','.join(headers)+'\n'+','.join(str(i) for i in range(50))+'\n')
            r=execute('BZ06',{'path':str(src),'output':str(out),'apply':True},record=False)
            self.assertTrue(r['ok'],r);self.assertEqual(len(r['data']['columns']),20)
            self.assertEqual(list(json.loads(out.read_text('utf8'))[0]),headers)
    def test_cp1251_quoted_delimiter_and_newline_are_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'quoted.csv';out=p/'quoted.json'
            before='имя;заметка\n"Анна;Иван";"строка1\nстрока2"\n'.encode('cp1251');src.write_bytes(before)
            r=execute('BZ06',{'path':str(src),'encoding':'cp1251','delimiter':';','output':str(out),'apply':True},record=False)
            self.assertTrue(r['ok'],r)
            rows=json.loads(out.read_text('utf8'));self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['имя'],'Анна;Иван');self.assertEqual(rows[0]['заметка'],'строка1\nстрока2')
            self.assertEqual(src.read_bytes(),before)

if __name__=='__main__':unittest.main()
