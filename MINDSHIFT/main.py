from pathlib import Path
from datetime import datetime
import json, io
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text
import models, schemas
from database import Base, engine, get_db
from seed import migrate_sqlite, seed_database
from analysis.scoring import score_assessment, ScoringError
from analysis.reporting import build_report

ROOT=Path(__file__).resolve().parent
app=FastAPI(title='MINDSHIFT',version='2.0.0',description='سامانه آفلاین ارزیابی و خودشناسی')
app.mount('/static',StaticFiles(directory=str(ROOT/'static')),name='static')
templates=Jinja2Templates(directory=str(ROOT/'templates'))

@app.on_event('startup')
def startup():
    migrate_sqlite(); Base.metadata.create_all(bind=engine); seed_database()

@app.get('/',response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request, name='index.html', context={'request': request})

@app.get('/health')
def health(): return {'status':'healthy','database':'connected','offline':True,'version':app.version}

@app.post('/api/employees')
def create_employee(payload:schemas.EmployeeCreate,db:Session=Depends(get_db)):
    if db.query(models.Employee).filter_by(personnel_code=payload.personnel_code).first(): raise HTTPException(409,'کد پرسنلی تکراری است.')
    employee=models.Employee(**payload.model_dump()); db.add(employee); db.commit(); db.refresh(employee); return {'id':employee.id,'full_name':employee.full_name,'personnel_code':employee.personnel_code}

@app.get('/api/employees')
def list_employees(db:Session=Depends(get_db)):
    return [{'id':e.id,'full_name':e.full_name,'personnel_code':e.personnel_code,'department':e.department} for e in db.query(models.Employee).filter_by(is_active=True).order_by(models.Employee.full_name).all()]

@app.get('/api/assessments')
def list_assessments(db:Session=Depends(get_db)):
    rows=db.query(models.Assessment).filter(models.Assessment.is_active==True,models.Assessment.code.in_(['MBTI_OEJTS','EQ_SSEIT','COGNITIVE_20'])).all()
    seen=set(); result=[]
    for a in rows:
        if a.id in seen: continue
        seen.add(a.id); result.append({'id':a.id,'code':a.code,'title':a.title,'description':a.description,'question_count':len(a.questions),'test_type':a.test_type})
    return result

@app.post('/api/sessions')
def start_session(payload:schemas.SessionStart,db:Session=Depends(get_db)):
    emp=db.get(models.Employee,payload.employee_id); ass=db.get(models.Assessment,payload.assessment_id)
    if not emp or not emp.is_active: raise HTTPException(404,'کاربر فعال پیدا نشد.')
    if not ass or not ass.is_active: raise HTTPException(404,'آزمون پیدا نشد.')
    if not ass.questions: raise HTTPException(400,'این آزمون سؤال ندارد.')
    s=models.AssessmentSession(employee_id=emp.id,assessment_id=ass.id,status='started'); db.add(s); db.commit(); db.refresh(s)
    return {'session_id':s.id,'assessment':ass.title,'question_count':len(ass.questions)}

@app.get('/api/sessions/{session_id}/questions')
def session_questions(session_id:int,db:Session=Depends(get_db)):
    s=db.get(models.AssessmentSession,session_id)
    if not s: raise HTTPException(404,'جلسه پیدا نشد.')
    if s.status!='started': raise HTTPException(409,'این جلسه قبلاً نهایی شده است.')
    output=[]
    for q in s.assessment.questions:
        output.append({'id':q.id,'position':q.position,'key':q.question_key,'text':q.text,'dimension':q.dimension,'type':q.question_type,'options':q.options,'min_score':q.min_score,'max_score':q.max_score,'image_url':q.image_url,'left_trait':(q.scoring_key or {}).get('left_trait'),'right_trait':(q.scoring_key or {}).get('right_trait')})
    return {'session_id':s.id,'assessment':{'id':s.assessment.id,'code':s.assessment.code,'title':s.assessment.title,'description':s.assessment.description},'questions':output}

@app.post('/api/sessions/{session_id}/submit')
def submit_session(session_id:int,payload:schemas.SubmitAnswers,db:Session=Depends(get_db)):
    s=db.get(models.AssessmentSession,session_id)
    if not s: raise HTTPException(404,'جلسه پیدا نشد.')
    if s.status!='started': raise HTTPException(409,'این جلسه قبلاً ارسال شده است.')
    qs=s.assessment.questions
    try: result=score_assessment(s.assessment,[{'id':q.id,'position':q.position,'dimension':q.dimension,'question_type':q.question_type,'min_score':q.min_score,'max_score':q.max_score,'reverse_scored':q.reverse_scored,'scoring_key':q.scoring_key} for q in qs],payload.answers)
    except ScoringError as e: raise HTTPException(422,str(e))
    for q in qs:
        v=payload.answers[str(q.id)]
        a=db.query(models.Answer).filter_by(session_id=s.id,question_id=q.id).first()
        if a: a.value=v
        else: db.add(models.Answer(session_id=s.id,question_id=q.id,value=v))
    if s.assessment.code=='MBTI_OEJTS': raw=None; norm=None; interpretation=f"ترجیح‌های ثبت‌شده: {result['type']}"
    elif s.assessment.code=='EQ_SSEIT': raw=result['raw_score']; norm=round(result['raw_score']/165*100,2); interpretation=result['note']
    else: raw=result['raw_score']; norm=result['percentage']; interpretation=result['note']
    tr=models.TestResult(employee_id=s.employee_id,assessment_id=s.assessment_id,raw_score=raw,normalized_score=norm,interpretation=interpretation,result_data=result)
    db.add(tr); db.flush(); s.result_id=tr.id; s.status='completed'; s.completed_at=datetime.utcnow(); db.commit()
    return {'result_id':tr.id,'result':result,'disclaimer':'نتایج تشخیصی یا استاندارد نیستند؛ نسخه فارسی نیازمند اعتبارسنجی مستقل است.'}

@app.get('/api/results/{result_id}')
def get_result(result_id:int,db:Session=Depends(get_db)):
    r=db.get(models.TestResult,result_id)
    if not r: raise HTTPException(404,'نتیجه پیدا نشد.')
    report=build_report(r.employee,r.assessment,r.result_data or {})
    report['result_id']=r.id
    return report

@app.get('/api/results/{result_id}/pdf')
def result_pdf(result_id:int,db:Session=Depends(get_db)):
    r=db.get(models.TestResult,result_id)
    if not r: raise HTTPException(404,'نتیجه پیدا نشد.')
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT,TA_CENTER
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    # DejaVu is bundled with most Linux distributions; fallback keeps PDF generation portable.
    font_candidates=['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',r'C:\Windows\Fonts\arial.ttf',r'C:\Windows\Fonts\tahoma.ttf']
    font_path=next((p for p in font_candidates if Path(p).exists()),None)
    if font_path:
        pdfmetrics.registerFont(TTFont('DejaVu',font_path)); font='DejaVu'
    else: font='Helvetica'
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        def rtl(value): return get_display(arabic_reshaper.reshape(str(value)))
    except Exception:
        def rtl(value): return str(value)
    buf=io.BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=42)
    styles=getSampleStyleSheet(); title=ParagraphStyle('TitleFa',parent=styles['Title'],fontName=font,alignment=TA_CENTER,fontSize=18); body=ParagraphStyle('BodyFa',parent=styles['BodyText'],fontName=font,alignment=TA_RIGHT,leading=18)
    story=[Paragraph(rtl('MINDSHIFT | گزارش ارزیابی'),title),Spacer(1,18),Paragraph(rtl(f'نام: {r.employee.full_name} | کد پرسنلی: {r.employee.personnel_code}'),body),Paragraph(rtl(f'آزمون: {r.assessment.title}'),body),Spacer(1,12)]
    data=r.result_data or {}
    for k,v in data.items():
        if isinstance(v,dict):
            story.append(Paragraph(rtl(f'{k}'),body))
            for kk,vv in v.items(): story.append(Paragraph(rtl(f'{kk}: {vv}'),body))
        else: story.append(Paragraph(rtl(f'{k}: {v}'),body))
    story += [Spacer(1,18),Paragraph(rtl('تذکر: این گزارش تشخیصی، استخدامی یا پزشکی نیست. ترجمه فارسی ابزارها اعتبارسنجی مستقل نشده و نمره شناختی، IQ استاندارد محسوب نمی‌شود.'),body)]
    doc.build(story); buf.seek(0)
    return StreamingResponse(buf,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename=mindshift_result_{r.id}.pdf'})

@app.get('/api/history/{employee_id}')
def history(employee_id:int,db:Session=Depends(get_db)):
    rows=db.query(models.TestResult).filter_by(employee_id=employee_id).order_by(models.TestResult.completed_at.desc()).all()
    return [{'id':r.id,'assessment':r.assessment.title,'completed_at':r.completed_at.isoformat() if r.completed_at else None,'raw_score':r.raw_score,'normalized_score':r.normalized_score} for r in rows]
