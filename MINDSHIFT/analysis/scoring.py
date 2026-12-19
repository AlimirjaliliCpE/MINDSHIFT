from typing import Any

class ScoringError(ValueError):
    pass

def score_mbti(questions, answers):
    if len(answers) != len(questions):
        raise ScoringError('برای محاسبه MBTI باید به همه سؤال‌ها پاسخ داده شود.')
    poles={'EI':('E','I'),'SN':('S','N'),'TF':('F','T'),'JP':('J','P')}
    groups={k:[] for k in poles}
    for q in questions:
        key=str(q['id'])
        val=answers.get(key)
        if isinstance(val,bool) or not isinstance(val,int) or val not in range(1,6):
            raise ScoringError(f'پاسخ سؤال {key} باید عددی بین ۱ تا ۵ باشد.')
        groups[q['dimension']].append(val)
    result_type=''; details={}; flags=[]
    for dim,(left,right) in poles.items():
        vals=groups[dim]
        if len(vals)!=8: raise ScoringError(f'تعداد سؤال‌های بُعد {dim} باید ۸ باشد.')
        raw=sum(vals); right_pct=round((raw-8)/32*100,1); left_pct=round(100-right_pct,1)
        letter=left if raw<=24 else right
        diff=abs(raw-24)
        confidence='balanced' if diff==0 else ('slight' if diff<=2 else ('moderate' if diff<=6 else 'strong'))
        if diff<=2: flags.append(dim)
        result_type+=letter
        details[dim]={'raw_score':raw,'range':[8,40],'left_letter':left,'right_letter':right,'left_percentage':left_pct,'right_percentage':right_pct,'selected_letter':letter,'confidence':confidence}
    # Simple response-pattern warning; not a validity scale.
    all_values=[answers[str(q['id'])] for q in questions]
    straight_line=len(set(all_values))==1
    return {'type':result_type,'dimensions':details,'balanced_dimensions':flags,'response_consistency':{'straight_line_pattern':straight_line,'warning':'پاسخ یکسان به همه سؤال‌ها ممکن است نشان‌دهنده پاسخ‌دهی یکنواخت باشد؛ این شاخص تشخیص قطعی بی‌اعتباری نیست.' if straight_line else None}}

def score_eq(questions, answers):
    if len(answers)!=33: raise ScoringError('برای محاسبه EQ باید به هر ۳۳ سؤال پاسخ دهید.')
    total=0; reverse=[]
    for q in questions:
        key=str(q['id']); v=answers.get(key)
        if isinstance(v,bool) or not isinstance(v,int) or v not in range(1,6): raise ScoringError(f'پاسخ سؤال {key} باید بین ۱ تا ۵ باشد.')
        if q.get('reverse_scored'): v=6-v; reverse.append(int(q['position']))
        total+=v
    # Published cut bands reported in the cited sample are descriptive, not universal norms.
    band='پایین‌تر از بازه مرجع مقاله' if total<111 else ('بالاتر از بازه مرجع مقاله' if total>137 else 'در بازه میانی گزارش‌شده در مقاله')
    return {'raw_score':total,'minimum':33,'maximum':165,'mean_item_score':round(total/33,2),'reported_reference_band':band,'reverse_scored_items':reverse,'note':'این نسخه فارسی ترجمه کاری است و اعتبارسنجی مستقل نشده؛ بازه‌های ۱۱۱ و ۱۳۷ صرفاً از یک مقاله نمونه نقل شده‌اند و هنجار عمومی محسوب نمی‌شوند.'}

def score_cognitive(questions, answers):
    if len(answers)!=len(questions): raise ScoringError('برای محاسبه توانایی شناختی باید به همه سؤال‌ها پاسخ دهید.')
    dimensions={}; correct=0
    for q in questions:
        key=str(q['id']); value=answers.get(key)
        if value is None: raise ScoringError(f'پاسخ سؤال {key} ثبت نشده است.')
        expected=str((q.get('scoring_key') or {}).get('correct_answer','')).strip().casefold()
        ok=str(value).strip().casefold()==expected
        d=q['dimension']; dimensions.setdefault(d,{'correct':0,'total':0})
        dimensions[d]['total']+=1
        if ok: dimensions[d]['correct']+=1; correct+=1
    for d,v in dimensions.items(): v['percentage']=round(v['correct']/v['total']*100,1)
    return {'raw_score':correct,'total':len(questions),'percentage':round(correct/len(questions)*100,1),'dimensions':dimensions,'note':'این مجموعه تمرین مستقل شناختی است و نمره آن IQ، نمره استاندارد یا رتبه درصدی نیست.'}

def score_assessment(assessment, questions, answers):
    if assessment.code=='MBTI_OEJTS': return score_mbti(questions,answers)
    if assessment.code=='EQ_SSEIT': return score_eq(questions,answers)
    if assessment.code=='COGNITIVE_20': return score_cognitive(questions,answers)
    raise ScoringError('نوع ارزیابی پشتیبانی نمی‌شود.')
