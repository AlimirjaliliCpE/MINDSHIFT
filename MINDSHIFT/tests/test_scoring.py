import json
from pathlib import Path
from analysis.scoring import score_mbti, score_eq, score_cognitive
ROOT=Path(__file__).resolve().parents[1]
def bank(name): return json.loads((ROOT/'data'/name).read_text(encoding='utf-8'))
def test_question_bank_sizes():
    assert len(bank('mbti_oejts.json'))==32
    assert len(bank('eq_sseit.json'))==33
    assert len(bank('cognitive.json'))==20
def test_mbti_midpoint_tie_and_tf_direction():
    qs=[dict(id=i,dimension=d) for i,d in enumerate(['JP','TF','EI','SN']*8,1)]
    # Use exact eight-per-dimension and midpoint answers.
    qs=[]; n=0
    for d in ['EI','SN','TF','JP']:
        for _ in range(8): n+=1; qs.append({'id':n,'dimension':d})
    res=score_mbti(qs,{str(q['id']):3 for q in qs})
    assert res['type']=='ESFJ'
    assert res['dimensions']['TF']['selected_letter']=='F'
def test_eq_reverse_items():
    qs=[{'id':i,'position':i,'reverse_scored':i in (5,28,33)} for i in range(1,34)]
    res=score_eq(qs,{str(i):1 for i in range(1,34)})
    assert res['raw_score']==45
    assert res['reverse_scored_items']==[5,28,33]
def test_cognitive_score():
    qs=[{'id':1,'dimension':'verbal','scoring_key':{'correct_answer':'A'}}]
    assert score_cognitive(qs,{'1':'A'})['raw_score']==1
