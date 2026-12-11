"""TD3 Pair B — offline replay. Run: python td3/scripts/decision_b.py
E and A are hypothetical USD business costs, not observed losses.
"""
import csv
import importlib.util
import sys
from pathlib import Path
from collections import defaultdict
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[2]
TD3 = ROOT / 'td3'
E, A = 50, 5
M120, M20, Q, C, D, L = ('openai/gpt-oss-120b','openai/gpt-oss-20b','qwen/qwen3.8-27b','cohere/north-mini-code:free','dots-studio/dots-3-note-preview:free','inclusionai/ling-3.0-flash-sante:free')
def read(p):
    with p.open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
rows = read(ROOT/'td1/data/traces/traces-td1.csv') + read(TD3/'data/traces-day-model.csv')
refs = {r['case_id']:int(r['revenue_cents']) for r in read(ROOT/'td1/data/references/reference-td1.csv')}
cases = sorted(refs)
assert len(cases)==20
prices = {r['model_id']:r for r in read(TD3/'data/day-prices.csv')}
by = defaultdict(list)
for r in rows: by[r['case_id'],r['model_requested']].append(r)
for rs in by.values(): rs.sort(key=lambda r:int(r['attempts'] or 1))
p = ROOT/'td2/A/scripts/skeleton-multi-llm-en.py'
spec = importlib.util.spec_from_file_location('td2_vote',p)
mod = importlib.util.module_from_spec(spec); sys.modules[spec.name]=mod; spec.loader.exec_module(mod)
vote = mod.Orchestrateur([],None,'',{},None).vote_k_sur_n
# Family-specific panels, from td2/C/scripts/atelier-routage-td2.py, RULE.
F1=['C01','C04','C05','C06','C07','C20']; F2=['C02','C08','C09','C11']; F3=['C03','C12','C13','C14']
P3=[M120,C,Q]; P5=[M120,M20,C,Q,D]; PD=[M120,M20,L]
def routing(c):
    if c=='C10': return [M20],1,True      # F2b: first call gpt-oss-20b, then the reference check (td2/C/outputs/routing/rule-table.md)
    if c in F1+F2: return [M120,Q,D],2
    if c in F3: return [M120,C,D],2
    return P5,3
def routing_payout(c):
    # payout use of the TD 2 rule: one first call per family, then the reference check on every answer
    return ([M120] if c in F2 else [M20]),1,True
configs=[('20B',lambda c:([M20],1)),('120B',lambda c:([M120],1)),('Ling',lambda c:([L],1)),('TD2 quorum',lambda c:(P3,2)),('Day quorum',lambda c:(PD,2)),('Customer routing',routing),('Payout routing',routing_payout)]
def attempts(c,m,withdraw=False):
    if withdraw and m==M120: return [dict(model_requested=m,case_id=c,http_status='404',tokens_prompt='',tokens_completion='',value='',verdict='not_executed',provider='groq')]
    return by[c,m]
def value(r): return int(r['value']) if r['verdict'] in ('correct','incorrect') and r['value']!='' else None
def compute(rule,withdraw=False):
    decisions={}; calls=[]
    for c in cases:
        panel,k,*chk=rule(c)
        ref_check=bool(chk and chk[0])     # `reference` check of the TD 2 rule: local SQL execution, no model call
        if not panel: decisions[c]=refs[c]; continue # benchmark reference, not a production SQL execution
        proposals=[]
        for m in panel:
            rs=attempts(c,m,withdraw); calls.extend(rs); r=rs[-1]; v=value(r)
            proposals.append(SimpleNamespace(provider=r['provider'],model_requested=m,value=v,verdict='executed' if v is not None else 'error'))
        decisions[c]=proposals[0].value if len(panel)==1 else vote(proposals,k)['value']
        # a check detects, it does not answer: a value that differs from the recomputed reference is not shown
        if ref_check and decisions[c]!=refs[c]: decisions[c]=None
    wrong=[c for c,v in decisions.items() if v is not None and v!=refs[c]]; none=[c for c,v in decisions.items() if v is None]
    known=costed=fail=0; subtotal=0.; unknown=False
    for r in calls:
        if r['tokens_prompt']=='' or r['tokens_completion']=='':
            if r['http_status'] in ('401','403','404','429'): fail+=1
            else: unknown=True
            continue
        known+=1; pr=prices[r['model_requested']]
        if pr['input_usd_per_million']=='N/A' or pr['output_usd_per_million']=='N/A': unknown=True; continue
        costed+=1; subtotal+=(int(r['tokens_prompt'])*float(pr['input_usd_per_million'])+int(r['tokens_completion'])*float(pr['output_usd_per_million']))/1e6
    business=(len(wrong)*E+len(none)*A)/20
    return dict(correct=20-len(wrong)-len(none),wrong=len(wrong),abstentions=len(none),attempts=len(calls),failures=fail,known=known,costed=costed,subtotal=subtotal,api=None if unknown else subtotal/20,business=business,total=None if unknown else business+subtotal/20,wrong_cases=wrong,none_cases=none,decisions=decisions)
def fmt(v): return 'N/A' if v is None else f'{v:.9f}'
def main():
    lines=['Use case: customer-facing revenue figure used for refund/payout; E=50 USD, A=5 USD.','Offline replay; routing: C10 = first call gpt-oss-20b then the reference check (as in pair A table); payout routing = one call per family then the reference check on every answer.','Coverage = priced attempts / attempts with token counters.','Configuration | correct/wrong/none | attempts/failures | coverage | known subtotal USD (20q) | API USD/q | business USD/q | total USD/q | wrong cases / abstentions']
    for name,rule in configs:
        s=compute(rule); lines.append(f"{name} | {s['correct']}/{s['wrong']}/{s['abstentions']} | {s['attempts']}/{s['failures']} | {s['costed']}/{s['known']} | {fmt(s['subtotal'] if s['costed'] else None)} | {fmt(s['api'])} | {fmt(s['business'])} | {fmt(s['total'])} | {','.join(s['wrong_cases']) or '-'} / {','.join(s['none_cases']) or '-'}")
    text='\n'.join(lines)+'\n'; print(text,end=''); (TD3/'outputs').mkdir(exist_ok=True); (TD3/'outputs/decision_b.txt').write_text(text,encoding='utf-8')
if __name__=='__main__': main()
