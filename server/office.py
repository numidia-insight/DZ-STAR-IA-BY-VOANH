"""Generate local files from structured data, never execute model-generated code."""
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

ROOT=Path.home()/"STARTRECK"/"exports"
FORMATS={"docx","xlsx","pptx","pdf"}

def clean(value,limit=4000):
    if not isinstance(value,str) or len(value)>limit:
        raise ValueError("Invalid text")
    return "".join(c for c in value if c in "\n\t" or ord(c)>=32 and not 0xD800<=ord(c)<=0xDFFF)

def export(fmt,title,sections):
    if fmt not in FORMATS: raise ValueError("Invalid format")
    title=clean(title,200)
    if not isinstance(sections,list) or not 1<=len(sections)<=50: raise ValueError("Invalid sections")
    data=[(clean(s["heading"],200),clean(s["body"])) for s in sections]
    ROOT.mkdir(parents=True,exist_ok=True)
    path=ROOT/(uuid.uuid4().hex+"."+fmt)
    try:
        if fmt=="docx":
            from docx import Document
            d=Document()
            d.add_heading(title,0)
            for h,b in data:
                d.add_heading(h,1)
                d.add_paragraph(b)
            d.save(path)
        elif fmt=="xlsx":
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment
            w=Workbook()
            s=w.active
            s.title="Synthese"
            for row in [(title,""),("Section","Contenu"),*data]:
                s.append(row)
                for cell in s[s.max_row]:
                    cell.data_type="s"
                    cell.alignment=Alignment(wrap_text=True,vertical="top")
            s["A1"].font=Font(bold=True,size=16)
            s.column_dimensions["A"].width=32
            s.column_dimensions["B"].width=100
            s.freeze_panes="A3"
            w.save(path)
        elif fmt=="pptx":
            from pptx import Presentation
            from pptx.util import Pt
            p=Presentation()
            slide=p.slides.add_slide(p.slide_layouts[0])
            slide.shapes.title.text=title
            for h,b in data:
                for i in range(0,max(1,len(b)),600):
                    slide=p.slides.add_slide(p.slide_layouts[1])
                    slide.shapes.title.text=h
                    tf=slide.placeholders[1].text_frame
                    tf.word_wrap=True
                    tf.text=b[i:i+600]
                    for para in tf.paragraphs: para.font.size=Pt(18)
            p.save(path)
        else:
            from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            styles=getSampleStyleSheet()
            story=[Paragraph(escape(title),styles["Title"])]
            for h,b in data:
                story.extend([Paragraph(escape(h),styles["Heading2"]),Paragraph(escape(b).replace("\n","<br/>"),styles["BodyText"]),Spacer(1,12)])
            SimpleDocTemplate(str(path)).build(story)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"id":path.name,"format":fmt,"bytes":path.stat().st_size}

def locate(name):
    import re
    if not re.fullmatch(r"[a-f0-9]{32}\.(docx|xlsx|pptx|pdf)",name): raise ValueError("Invalid export ID")
    p=ROOT/name
    if not p.is_file() or p.is_symlink(): raise FileNotFoundError(name)
    return p
