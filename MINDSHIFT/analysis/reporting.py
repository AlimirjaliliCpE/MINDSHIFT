from datetime import datetime

def build_report(employee, assessment, result):
    return {'title':'گزارش ارزیابی MINDSHIFT','employee':{'name':employee.full_name,'personnel_code':employee.personnel_code,'department':employee.department},'assessment':{'title':assessment.title,'code':assessment.code,'version':assessment.version},'completed_at':datetime.utcnow().isoformat(timespec='seconds')+'Z','result':result,'disclaimer':'این گزارش ابزار تشخیصی، استخدامی یا پزشکی نیست. نسخه فارسی ابزارها به‌صورت مستقل اعتبارسنجی نشده است. نتایج صرفاً برای خودشناسی و تمرین آموزشی هستند.'}
