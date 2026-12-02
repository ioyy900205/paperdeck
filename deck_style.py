#!/usr/bin/env python3
"""PaperDeck visual system: Research Notebook x Swiss Grid.

Reusable python-pptx primitives (text, rules, tags, tables, slide frame) on a
16:9 canvas with a warm-white background, near-black ink and one blue accent.
Layout code lives in deck_build.py; this module holds no paper content.
"""
from __future__ import annotations
import os, re
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn

INK='181818'; SECOND='565C65'; MUTED='767B81'; BLUE='2563EB'; WHITE='FAFAF8'; RULE='D7D9D9'; TINT='EAF1FE'; SOFT='F2F3F2'; AMBER='A65A25'; AMBER_BG='FCF0E7'
# PPTX font references use families that ship with macOS (Keynote) and render
# on Windows/Office. Linux LibreOffice renders them through the metric-compatible
# aliases in tools/fontconfig_mac_fonts.xml (PingFang SC→Noto Sans CJK SC, Arial→Liberation Sans).
FCN='PingFang SC'; FLAT='Arial'
W=13.333; H=7.5; ML=.68; MR=.68
COL=11.97
def rgb(v):return RGBColor.from_string(v)
def clean_effect(sh):
    # Native PowerPoint default p:style may carry a theme shadow even when none was requested.
    style=sh._element.find(qn('p:style'))
    if style is not None:sh._element.remove(style)
    return sh
def txt(sl,x,y,w,h,s,size=14,color=INK,bold=False,latin=False,align=None,
        spacing=1.16,margin=0,wrap=True):
    box=sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    f=box.text_frame
    f.clear();f.word_wrap=wrap
    f.margin_left=f.margin_right=Inches(margin)
    f.margin_top=f.margin_bottom=0
    f.vertical_anchor=MSO_ANCHOR.MIDDLE
    for j,line in enumerate(str(s).split('\n')):
        p=f.paragraphs[0] if j==0 else f.add_paragraph()
        p.text=line
        p.space_before=Pt(0);p.space_after=Pt(0)
        p.line_spacing=spacing
        if align is not None:p.alignment=align
        for run in p.runs:
            run.font.name=FLAT if latin else FCN
            set_east_asian(run)
            run.font.size=Pt(size);run.font.bold=bold
            run.font.color.rgb=rgb(color)
    return box
def set_east_asian(run,face=None):
    # Chinese glyphs use <a:ea>; without it Keynote/PowerPoint fall back to the
    # theme's 宋体 (missing on macOS).
    rpr=run._r.get_or_add_rPr()
    ea=rpr.find(qn('a:ea'))
    if ea is None:
        ea=rpr.makeelement(qn('a:ea'),{})
        latin=rpr.find(qn('a:latin'))
        if latin is not None:latin.addnext(ea)
        else:rpr.append(ea)
    ea.set('typeface',face or FCN)
    return run
def rect(sl,x,y,w,h,fill=None,line=None,width=.7,radius=False):
    a=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h))
    if fill is None:a.fill.background()
    else:a.fill.solid();a.fill.fore_color.rgb=rgb(fill)
    if line is None:a.line.fill.background()
    else:a.line.color.rgb=rgb(line);a.line.width=Pt(width)
    if radius:
        try:a.adjustments[0]=.08
        except:pass
    return clean_effect(a)
def rule(sl,x,y,w,c=RULE,width=.8):
    sh=sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x),Inches(y),Inches(x+w),Inches(y))
    sh.line.color.rgb=rgb(c);sh.line.width=Pt(width)
    clean_effect(sh)
def arrow(sl,x1,y1,x2,y2,c=SECOND,width=1.4):
    sh=sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1),Inches(y1),Inches(x2),Inches(y2))
    sh.line.color.rgb=rgb(c);sh.line.width=Pt(width)
    clean_effect(sh)
    # Put a small triangular arrowhead on end; keeps content editable.
    if abs(x2-x1)>=abs(y2-y1):
        tr=sl.shapes.add_shape(MSO_SHAPE.RIGHT_TRIANGLE,Inches(x2-.045 if x2>x1 else x2-.07),Inches(y2-.055),Inches(.105),Inches(.11))
        tr.rotation=0 if x2>x1 else 180
    else:
        tr=sl.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE,Inches(x2-.055),Inches(y2-.060),Inches(.11),Inches(.105))
        tr.rotation=180 if y2>y1 else 0
    tr.fill.solid();tr.fill.fore_color.rgb=rgb(c);tr.line.fill.background()
    clean_effect(tr)
def tag(sl,x,y,text,kind='neutral',w=None):
    pal={'neutral':(SECOND,SOFT),'blue':(BLUE,TINT),'warning':(AMBER,AMBER_BG)}
    col,bg=pal[kind];wid=w or min(2.3,.18+len(text)*.108)
    rect(sl,x,y,wid,.29,bg)
    txt(sl,x+.10,y+.01,wid-.16,.25,text,9.7,col,bold=True,spacing=1)
    return wid
def box_title(sl,x,y,lab,title,body,w=3.6,emphasize=False):
    tag(sl,x,y,lab,'blue' if emphasize else 'neutral')
    txt(sl,x,y+.43,w,.45,title,18 if emphasize else 17,INK,True)
    txt(sl,x,y+1.04,w,.68,body,12.8,SECOND,spacing=1.22)
def node(sl,x,y,w,h,label,sub='',strong=False,mini=False):
    rect(sl,x,y,w,h,TINT if strong else SOFT,BLUE if strong else RULE,.9 if strong else .55)
    if mini:
        txt(sl,x+.11,y+.035,w-.22,.27,label,11.7,INK,True,spacing=1)
        if sub:txt(sl,x+.11,y+.33,w-.22,h-.37,sub,9.9,SECOND,spacing=1)
    else:
        txt(sl,x+.13,y+.12,w-.26,.32,label,13.5,INK,True,spacing=1)
        if sub:txt(sl,x+.13,y+.46,w-.26,h-.54,sub,10.7,SECOND,spacing=1.1)
def table(sl,x,y,w,headers,rows,col_ratios,highlight_rows=(),tiny=False,emph_cols=(),right_align=None,header_h=.42,row_h=.44):
    assert abs(sum(col_ratios)-1)<.0001
    widths=[w*a for a in col_ratios]
    rect(sl,x,y,w,header_h,SOFT)
    offset=x
    for k,(v,cw) in enumerate(zip(headers,widths)):
        txt(sl,offset+.07,y+.05,cw-.14,header_h-.1,v,9.9 if tiny else 11,SECOND,True,align=PP_ALIGN.RIGHT if (k>0 if right_align is None else (right_align or [])[k:k+1]==[True]) else None)
        offset+=cw
    rule(sl,x,y+header_h,w,RULE,.9)
    for i,row in enumerate(rows):
        yy=y+header_h+i*row_h
        if i in highlight_rows:rect(sl,x,yy,w,row_h,TINT)
        if i%2==1 and i not in highlight_rows:rect(sl,x,yy,w,row_h,'F5F5F3')
        ofs=x
        for j,(v,cw) in enumerate(zip(row,widths)):
            strong=(i in highlight_rows and j in emph_cols)
            val_color=BLUE if strong else (INK if j==0 else SECOND)
            txt(sl,ofs+.07,yy+.035,cw-.14,row_h-.06,str(v),10.8 if tiny else 12.1,val_color,strong,latin=j>0,align=PP_ALIGN.RIGHT if j else None,spacing=1)
            ofs+=cw
        rule(sl,x,yy+row_h,w,RULE,.35)
    return y+header_h+len(rows)*row_h

def new_deck():
    # Exactly 16:9 (12192000 x 6858000 EMU); Inches(13.333) would give 12191695.
    p=Presentation();p.slide_width=Emu(12192000);p.slide_height=Emu(6858000)
    return p
KEYNOTE_FONT_MAP={'Noto Sans CJK SC':'PingFang SC','Liberation Sans':'Arial','Calibri':'Arial',
                  'Calibri Light':'Arial','DejaVu Sans':'Arial','Liberation Serif':'Times New Roman'}
def finalize_pptx(path):
    """Make a python-pptx deck open in Keynote with macOS fonts. Call after every save.

    python-pptx creates the notes master on demand but never lists it in
    <p:notesMasterIdLst>; PowerPoint tolerates that, Keynote rejects the file.
    The default template also declares type="screen4x3" and Calibri/宋体 theme fonts.
    """
    import zipfile,tempfile
    path=Path(path)
    with zipfile.ZipFile(path) as zin:
        names=zin.namelist();parts={n:zin.read(n) for n in names};infos={n:zin.getinfo(n) for n in names}
    rels=parts['ppt/_rels/presentation.xml.rels'].decode('utf-8')
    rid=None
    for rel in re.findall(r'<Relationship [^>]*/>',rels):
        if 'relationships/notesMaster"' in rel:rid=re.search(r'\bId="([^"]+)"',rel).group(1)
    pres=parts['ppt/presentation.xml'].decode('utf-8')
    if rid and '<p:notesMasterIdLst>' not in pres:
        pres=pres.replace('</p:sldMasterIdLst>','</p:sldMasterIdLst><p:notesMasterIdLst>'
                          f'<p:notesMasterId r:id="{rid}"/></p:notesMasterIdLst>',1)
    pres=re.sub(r'<p:sldSz cx="(\d+)" cy="(\d+)"[^/]*/>',r'<p:sldSz cx="\1" cy="\2"/>',pres)
    parts['ppt/presentation.xml']=pres.encode('utf-8')
    for n in names:
        if not (n.startswith('ppt/') and n.endswith('.xml')):continue
        s=parts[n].decode('utf-8');o=s
        for a,b in KEYNOTE_FONT_MAP.items():s=s.replace(f'typeface="{a}"',f'typeface="{b}"')
        if '<a:fontScheme' in s:
            s=re.sub(r'<a:ea typeface=""\s*/>','<a:ea typeface="PingFang SC"/>',s)
            s=s.replace('script="Hans" typeface="宋体"','script="Hans" typeface="PingFang SC"')
        if s!=o:parts[n]=s.encode('utf-8')
    slides=sum(1 for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml',n))
    notes=sum(1 for n in names if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml',n))
    if 'docProps/app.xml' in parts:
        app=parts['docProps/app.xml'].decode('utf-8')
        app=re.sub(r'<Slides>\d+</Slides>',f'<Slides>{slides}</Slides>',app)
        app=re.sub(r'<Notes>\d+</Notes>',f'<Notes>{notes}</Notes>',app)
        parts['docProps/app.xml']=app.replace('On-screen Show (4:3)','Widescreen').encode('utf-8')
    order=['[Content_Types].xml']+[n for n in names if n!='[Content_Types].xml']
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.'+path.stem+'-',suffix='.pptx');os.close(fd)
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zout:
        for n in order:
            zi=zipfile.ZipInfo(n,date_time=infos[n].date_time)
            zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o644<<16
            zout.writestr(zi,parts[n])
    os.chmod(tmp,0o644)  # mkstemp creates 0600; a deck is meant to be shared
    os.replace(tmp,path)
    return path
def base(p,meta,section,idx,title,subtitle='',source_page='',total=4):
    """One slide with the fixed two-line metadata header and source footer.

    meta keys: number, short_en, cite, title, authors; optional venue, doi.
    """
    sl=p.slides.add_slide(p.slide_layouts[6])
    rect(sl,0,0,W,H,WHITE)
    left=meta['number']+('  /  '+meta['venue'] if meta.get('venue') else '')
    txt(sl,ML,.14,4.1,.23,left,9.3,SECOND,True,latin=True,spacing=1)
    txt(sl,4.5,.14,4.35,.23,meta['short_en'],9.3,SECOND,latin=True,align=PP_ALIGN.CENTER,spacing=1)
    txt(sl,10.01,.14,2.6,.23,section.upper(),9.2,BLUE,True,latin=True,align=PP_ALIGN.RIGHT,spacing=1)
    doi=meta.get('doi')
    doi_url='https://doi.org/'+doi if doi else ''
    hdr=txt(sl,ML,.41,COL,.22,meta['authors']+('  ·  '+doi_url if doi_url else ''),8.9,SECOND,latin=True,spacing=1)
    # Hyperlink the text box action, not every glyph: keeps the muted typography.
    if doi_url:hdr.click_action.hyperlink.address=doi_url
    rule(sl,ML,.73,COL,RULE,.8)
    txt(sl,ML,.88,11.8,.60,title,25.5,INK,True,spacing=1.06)
    if idx==1:
        txt(sl,ML,1.46,COL,.44,meta['title'],11.25,SECOND,latin=True,spacing=1.05)
    elif subtitle:
        txt(sl,ML,1.48,COL,.35,subtitle,11.6,SECOND)
    rule(sl,ML,7.07,COL,RULE,.7)
    txt(sl,ML,7.17,6.2,.17,'SOURCE  ·  '+meta['cite']+'  ·  '+source_page,8.9,MUTED,latin=True)
    txt(sl,9.3,7.17,2.4,.17,meta['number'],8.9,MUTED,latin=True,align=PP_ALIGN.RIGHT)
    txt(sl,11.85,7.17,.8,.17,f'{idx:02d} / {total:02d}',8.9,SECOND,True,latin=True,align=PP_ALIGN.RIGHT)
    return sl
