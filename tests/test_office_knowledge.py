import io
import unittest
import zipfile
from server.knowledge import extract

class OfficeTests(unittest.TestCase):
    def archive(self, xml):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("word/document.xml",xml)
        return b.getvalue()
    def test_docx(self):
        self.assertEqual(extract(self.archive("<document><t>Bonjour</t></document>"),".docx"),"Bonjour")
    def test_xml_declaration(self):
        with self.assertRaises(ValueError):
            extract(self.archive('<!DOCTYPE doc><doc/>'),".docx")
