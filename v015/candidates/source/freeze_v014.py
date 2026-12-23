from lock_v013 import lock,sha,Path,json,shutil,read
out=Path("v015")
frozen=out/"frozen"
def freeze():
    lock()
    manifest=Path("v014/manifest.json")
    files=json.loads(manifest.read_bytes())
    files[str(manifest)]=sha(manifest)
    for k,v in files.items():assert sha(k)==v,k
    if not frozen.exists():
        for k in files:
            t=frozen/"source"/k
            t.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(k,t)
        for a in ("liteFTP","liteFP"):
            with (frozen/(a+".jsonl")).open("w",encoding="utf8") as f:
                rows=read(Path("v014/paired.jsonl"))
                assert len(set((x["dataset"],x["id"]) for x in rows))==700
                for x in rows:
                    print(json.dumps(dict(dataset=x["dataset"],id=x["id"],answer=x["answers"][a],score=x["correct"][a])),file=f)
        (frozen/"sha256.json").write_text(json.dumps({p.relative_to(frozen).as_posix():sha(p) for p in frozen.rglob("*") if p.is_file()},indent=2))
    for k,v in files.items():assert sha(frozen/"source"/k)==v,k
    for k,v in json.loads((frozen/"sha256.json").read_bytes()).items():assert sha(frozen/k)==v,k
if __name__=="__main__":freeze()
