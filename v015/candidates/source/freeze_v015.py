"""Freeze or verify the two v0.15 offline evaluation candidates. No model calls."""
import argparse
import hashlib
import json
import shutil
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'v015/candidates'
ARMS = ('BCD2','ABCD2')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def manifest(folder):
    return {f.relative_to(folder).as_posix():digest(f) for f in sorted(folder.rglob('*'))
            if f.is_file() and f != folder/'sha256.json'}

def dump(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def verify(folder):
    require(manifest(folder)==json.loads((folder/'sha256.json').read_bytes()),'Snapshot integrity failure')
    parent=ROOT/'v015/frozen'
    require(digest(parent/'sha256.json')==digest(folder/'source/v015/frozen/sha256.json'),'Parent manifest changed')
    for k,h in json.loads((parent/'sha256.json').read_bytes()).items():
        require(digest(parent/k)==h,k)
    for arm in ARMS:
        rows=[json.loads(s) for s in (folder/(arm+'.jsonl')).read_bytes().splitlines()]
        config=json.loads((folder/(arm+'.json')).read_bytes())
        require(len({(r['dataset'],r['id']) for r in rows})==len(rows)==700,arm)
        require(Counter(r['dataset'] for r in rows)=={'beam':200,'long':500},arm)
        require(config['variant']==arm,arm)
        for dataset,total in [('beam',114 if arm=='BCD2' else 113),('long',468)]:
            part=[r for r in rows if r['dataset']==dataset]
            require(sum(r['score'] for r in part)==total,arm)
            require(sum(1-r['score'] for r in part if r['negative'])==(11 if dataset=='beam' else 1),arm)
        print(arm,'700 verified')
    print('SHA256',digest(folder/'sha256.json'))

def freeze():
    if DEST.exists():
        verify(DEST)
        return
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        folder=Path(tmp)/'snapshot'
        for m in ('v015/ablation/manifest.json','v015/manifest.json'):
            src=ROOT/m
            files=json.loads(src.read_bytes())
            files[m]=digest(src)
            for k,h in files.items():
                original=(ROOT/k).resolve()
                require(original.is_relative_to(ROOT) and original.suffix in {'.py','.json','.jsonl','.md'},k)
                require(digest(original)==h,k)
                target=folder/'source'/k
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(original,target)
        shutil.copyfile(Path(__file__),folder/'source/freeze_v015.py')
        data=folder/'source/v015/ablation'
        coverage={r['id']:r for r in map(json.loads,(data/'coverage.jsonl').read_bytes().splitlines())}
        for arm in ARMS:
            dump(folder/(arm+'.json'),dict(variant=arm,version='v0.15',status='frozen research candidate',
                 base='v0.14 liteFTP',active_scan=arm.startswith('A'),protected_lane=18,
                 reader='C',attribute_check='D2',entrypoint='predict_v015.answer',
                 qa='cannbot-qwen3.8-flash',judge='deepseek-v4-flash',
                 parent_manifest='v015/frozen/sha256.json'))
            with (folder/(arm+'.jsonl')).open('w',encoding='utf8') as f:
                for r in map(json.loads,(data/'paired.jsonl').read_bytes().splitlines()):
                    row={k:r[k] for k in ('dataset','id','category','negative','question','target')}
                    row.update(answer=r['answers'][arm],score=r['correct'][arm])
                    if r['dataset']=='beam' and r['category']=='event_ordering':
                        row['coverage']=coverage[r['id']]['variants'][arm]
                    print(json.dumps(row,ensure_ascii=False),file=f)
        dump(folder/'sha256.json',manifest(folder))
        verify(folder)
        folder.rename(DEST)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    if parser.parse_args().verify:verify(DEST)
    else:freeze()
