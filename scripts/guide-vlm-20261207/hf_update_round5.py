# -*- coding: utf-8 -*-
# HF 数据集更新：加 52 张候选图 + IMAGE-CREDITS.md + HF 版 README.md
import os, re, sys
from huggingface_hub import HfApi, CommitOperationAdd

D = r"D:\ai share\repo\amd-modelscope-lab\outputs\guide-vlm-20261207"
RID = "cpufreestyle1213123/blind-guide-vlm-eval"
tok = os.environ.get("HF_TOKEN")
if not tok: print("no HF_TOKEN"); sys.exit(2)
api = HfApi(token=tok)

# HF 版 README：小写 license + pretty_name
md = open(os.path.join(D, "README.md"), encoding="utf-8").read()
hf_md = md.replace("license: CC-BY-4.0", "license: cc-by-4.0")
if "pretty_name:" not in hf_md:
    hf_md = hf_md.replace("---\nlicense: cc-by-4.0", "---\npretty_name: Blind-Guide VLM Eval (Round 5)\nlicense: cc-by-4.0")
hf_readme = os.path.join(D, "_hf_README.md")
open(hf_readme, "w", encoding="utf-8").write(hf_md)

# 52 张 jpg
import json
ids = [x["id"] for x in json.load(open(os.path.join(D,"candidates.json"),encoding="utf-8"))]
missing = [i for i in ids if not os.path.exists(os.path.join(D,i+".jpg"))]
if missing: print("缺图:", missing[:5], "...共", len(missing)); sys.exit(3)

ops = []
for i in ids:
    p = os.path.join(D, i+".jpg")
    ops.append(CommitOperationAdd(path_in_repo=i+".jpg", path_or_fileobj=p))
ops.append(CommitOperationAdd(path_in_repo="IMAGE-CREDITS.md", path_or_fileobj=os.path.join(D,"IMAGE-CREDITS.md")))
ops.append(CommitOperationAdd(path_in_repo="README.md", path_or_fileobj=hf_readme))

r = api.create_commit(repo_id=RID, repo_type="dataset", operations=ops,
                      commit_message="Add 52 Wikimedia eval images (64 total) + full IMAGE-CREDITS + round-5 README (HF)")
print("commit:", r.commit_url if hasattr(r,'commit_url') else r.oid)
files = api.list_repo_files(RID, repo_type="dataset")
print("HF 现文件数:", len(files), "  jpg数:", sum(1 for f in files if f.endswith('.jpg')))
# 清理临时 README
try: os.remove(hf_readme)
except: pass
