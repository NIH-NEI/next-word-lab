#!/usr/bin/env python3
"""Exercise analysis with explicit synthetic data only; needs documented R packages.

python3 evaluation/tests/check_analysis.py
Writes a small aggregate test receipt to ignored reports/, never publishes data.
"""
from pathlib import Path
import csv,json,shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[2]
SCRIPT=ROOT/'evaluation/analysis/analyze_workshop_data.R'
FIXTURE=ROOT/'evaluation/example-data/synthetic-responses.tsv'


def main():
    r=shutil.which('Rscript')
    if not r:raise SystemExit('NOT RUN: install R and the documented packages.')
    checks=[]
    def run(source,output):return subprocess.run([r,str(SCRIPT),'--input',str(source),'--output',str(output)],capture_output=True,text=True)
    with tempfile.TemporaryDirectory(prefix='next-word-analysis-') as folder:
        p=Path(folder);out=p/'valid';result=run(FIXTURE,out)
        if result.returncode:raise RuntimeError(result.stdout+result.stderr)
        cohort=next(csv.DictReader((out/'cohort-summary.csv').open()))
        assert {k:int(v) for k,v in cohort.items()}==dict(before_records=8,after_records=6,complete_pairs=6,unmatched_before=2)
        items=list(csv.DictReader((out/'Table3_Item_Level_Transitions_matched.csv').open()))
        assert len(items)==9 and all('/6 ' in row['Pre_Correct'] and '/6 ' in row['Post_Correct'] for row in items)
        checks.append('Synthetic six-pair/two-unmatched fixture yields actual denominators, not hard-coded ten.')
        with FIXTURE.open(newline='') as f:
            reader=csv.DictReader(f,delimiter='\t');fields=reader.fieldnames;rows=list(reader)
        def write(name,records):
            path=p/name
            with path.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(records)
            return path
        result=run(write('duplicate.tsv',rows+[rows[0]]),p/'duplicate-out')
        assert result.returncode and 'Duplicate ID/stage' in result.stderr
        checks.append('Duplicate ID/stage records rejected before paired scoring.')
        bad=[dict(x) for x in rows];bad[0]['matched_pair']='FALSE'
        result=run(write('bad-pair.tsv',bad),p/'bad-pair-out')
        assert result.returncode and 'matched_pair disagrees' in result.stderr
        checks.append('Incorrect supplied pairing flag rejected.')
        zero=[dict(x) for x in rows[:4]]
        for row in zero:
            for col in fields:
                if col in [str(i) for i in range(1,10)]+['101','102','103','104']:row[col]='A'
        result=run(write('zero-difference.tsv',zero),p/'zero-out')
        assert result.returncode==0,result.stdout+result.stderr
        summaries=list(csv.DictReader((p/'zero-out/Table2_Primary_Statistical_Outcomes_matched.csv').open()))
        assert all(float(row['Mean_Delta'])==0 and row['Paired_t_p']=='NA' and row['Wilcoxon_p']=='NA' for row in summaries)
        checks.append('All-zero paired changes return zero differences and NA undefined p-values without crashing.')
    report={'status':'PASS','scope':'Synthetic analysis fixtures only; no workshop participant records or outcomes accessed.',
            'checks':checks,'synthetic_complete_pairs':6,'synthetic_unmatched_baselines':2,'participant_data_used':False}
    output=ROOT/'reports/evaluation-portability.json';output.parent.mkdir(exist_ok=True);output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
