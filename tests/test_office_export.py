import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import office
from openpyxl import load_workbook

class OfficeTests(unittest.TestCase):
    def test_formats(self):
        with tempfile.TemporaryDirectory() as d, patch.object(office,"ROOT",Path(d)):
            for fmt in office.FORMATS:
                result=office.export(fmt,"Rapport",[{"heading":"Section","body":"=1+1"}])
                p=office.locate(result["id"])
                self.assertGreater(p.stat().st_size,0)
                if fmt=="xlsx":
                    w=load_workbook(p)
                    try: self.assertEqual(w.active["B3"].data_type,"s")
                    finally: w.close()
    def test_traversal(self):
        with self.assertRaises(ValueError): office.locate("../test.pdf")
