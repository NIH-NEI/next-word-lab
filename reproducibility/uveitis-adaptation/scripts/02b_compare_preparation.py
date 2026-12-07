"""Compare a newly prepared local corpus with hash-only historical metadata.

No article text is emitted. The output distinguishes exact source reproduction
from a different extraction; matching chunk counts alone is insufficient.
"""
from pathlib import Path
import json,hashlib
from portable_paths import arguments
a=arguments(__doc__);root=Path(__file__).resolve().parents[1]
ledger=json.loads((a.work_dir/'data/paragraph_ledger.json').read_text())
actual=[{k:r[k] for k in ['id','paper','page','words','group','split','also_at'] if k in r}|{'text_sha256':hashlib.sha256(r['text'].encode()).hexdigest()} for r in ledger]
expected=json.loads((root/'historical/split-assignments.json').read_text())
prep=json.loads((a.work_dir/'reports/preparation.json').read_text());historical=json.loads((root/'historical/preparation.json').read_text())
checks={'preparation_counts_match':prep==historical,'all_chunk_hashes_and_group_split_assignments_match':actual==expected}
report={'status':'PASS' if all(checks.values()) else 'DIFFERENT_EXTRACTION','checks':checks,'scope':'No training or participant evaluation; compares local prepared input to historical hash-only records.'}
(a.work_dir/'reports/preparation-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if report['status']!='PASS':raise SystemExit(1)
