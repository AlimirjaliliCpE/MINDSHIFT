import json
from pathlib import Path
from database import Base, engine, SessionLocal
import models

ROOT=Path(__file__).resolve().parent
ASSESSMENTS=[
 {'code':'MBTI_OEJTS','title':'پروفایل ترجیحات شخصیتی (بر پایه OEJTS)','test_type':'personality','version':'1.0-fa-work','description':'۳۲ جفت ترجیح دوقطبی با مقیاس ۱ تا ۵؛ ترجمه کاری فارسی و فاقد اعتبارسنجی مستقل.' ,'file':'mbti_oejts.json'},
 {'code':'EQ_SSEIT','title':'خودگزارش‌دهی هوش هیجانی (SSEIT)','test_type':'emotional','version':'1.0-fa-work','description':'۳۳ گویه خودگزارشی؛ ترجمه کاری فارسی و فاقد اعتبارسنجی مستقل. سه گویه معکوس: ۵، ۲۸ و ۳۳.','file':'eq_sseit.json'},
 {'code':'COGNITIVE_20','title':'تمرین توانایی‌های شناختی','test_type':'cognitive','version':'1.0','description':'۲۰ سؤال مستقل در چهار حوزه؛ نمره آن IQ استاندارد نیست.','file':'cognitive.json'}]

def migrate_sqlite():
    # Safe additive migration for existing SQLite databases. No rows/tables are dropped.
    from sqlalchemy import inspect, text
    insp=inspect(engine)
    with engine.begin() as conn:
        tables=set(insp.get_table_names())
        if 'assessments' in tables:
            cols={c['name'] for c in inspect(engine).get_columns('assessments')}
            for name,sql in [('code','VARCHAR(40)'),('version','VARCHAR(30)')]:
                if name not in cols: conn.execute(text(f'ALTER TABLE assessments ADD COLUMN {name} {sql}'))
        if 'questions' in tables:
            cols={c['name'] for c in inspect(engine).get_columns('questions')}
            for name,sql in [('question_key','VARCHAR(80)'),('image_url','VARCHAR(255)')]:
                if name not in cols: conn.execute(text(f'ALTER TABLE questions ADD COLUMN {name} {sql}'))
        if 'test_results' in tables:
            cols={c['name'] for c in inspect(engine).get_columns('test_results')}
            if 'result_data' not in cols: conn.execute(text('ALTER TABLE test_results ADD COLUMN result_data JSON'))

def seed_database():
    migrate_sqlite(); Base.metadata.create_all(bind=engine)
    db=SessionLocal()
    try:
        for spec in ASSESSMENTS:
            assessment=db.query(models.Assessment).filter(models.Assessment.code==spec['code']).first()
            if assessment is None:
                # Adopt an old demo assessment with matching test_type/title if possible.
                assessment=models.Assessment(code=spec['code'],title=spec['title'],test_type=spec['test_type'],description=spec['description'],version=spec['version'],is_active=True)
                db.add(assessment); db.flush()
            else:
                assessment.title=spec['title']; assessment.description=spec['description']; assessment.version=spec['version']; assessment.is_active=True
            bank=json.loads((ROOT/'data'/spec['file']).read_text(encoding='utf-8'))
            existing={q.question_key:q for q in db.query(models.Question).filter_by(assessment_id=assessment.id).all() if q.question_key}
            for item in bank:
                key=item['key']; q=existing.get(key)
                fields=dict(text=item['text'],dimension=item['dimension'],question_type=item['question_type'],options=item.get('options'),scoring_key=item.get('scoring_key'),min_score=item.get('min_score',1),max_score=item.get('max_score',5),reverse_scored=item.get('reverse_scored',False),position=item['position'],image_url=item.get('image_url'),is_required=True)
                if q is None:
                    q=models.Question(assessment_id=assessment.id,question_key=key,**fields); db.add(q)
                else:
                    for k,v in fields.items(): setattr(q,k,v)
        db.commit(); print('MINDSHIFT banks seeded successfully.')
    except Exception:
        db.rollback(); raise
    finally: db.close()
if __name__=='__main__': seed_database()
