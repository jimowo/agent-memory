from summary_v09 import read,grades,consensus,root
from collections import Counter
import json
a=read("votes.jsonl")
# Review decisions keyed to frozen v08 errors, zero-based. Every row assigned once.
tags={
'J':[2, 3, 4, 26, 37, 45, 46, 47, 48, 67, 70, 71, 76, 98, 101, 109, 132, 133, 148, 149, 155, 156, 157, 158, 161, 162, 170, 172, 187, 191, 192, 193, 194, 196, 202, 207, 214, 230, 235, 236, 242, 250, 251, 261, 262, 264, 316, 339, 340, 341, 373],
'F':[27, 34, 35, 79, 80, 113, 150, 153, 154, 177, 182, 197, 254, 255, 284, 298, 330, 331, 332, 344, 358, 365, 368],
'H':[11, 50, 51, 52, 188, 239],
'E':[6, 8, 14, 16, 21, 22, 29, 30, 31, 36, 39, 53, 58, 63, 65, 68, 69, 87, 90, 93, 97, 108, 134, 136, 144, 151, 159, 160, 173, 174, 175, 176, 183, 185, 186, 189, 198, 203, 204, 209, 210, 211, 212, 213, 220, 222, 223, 224, 226, 228, 229, 231, 234, 244, 247, 248, 249, 253, 263, 270, 271, 285, 286, 287, 288, 290, 299, 300, 301, 303, 305, 308, 318, 319, 321, 323, 328, 329, 333, 342, 346, 357, 360, 367, 369, 370, 375, 382],
'R':[9, 38, 41, 42, 43, 44, 59, 60, 61, 62, 64, 81, 88, 103, 106, 111, 112, 125, 126, 140, 142, 143, 145, 146, 147, 180, 190, 205, 206, 225, 232, 245, 246, 265, 266, 267, 326, 327, 337, 371, 376, 377, 378, 379],
'U':[0, 1, 20, 28, 49, 66, 75, 94, 96, 107, 123, 124, 127, 129, 130, 131, 135, 141, 163, 167, 199, 200, 201, 208, 216, 217, 218, 238, 241, 257, 289, 291, 292, 293, 294, 302, 304, 306, 310, 324, 325, 334, 335, 336, 349, 359, 362, 363, 364, 372, 380, 381],
'I':[5, 7, 10, 12, 13, 15, 17, 18, 19, 23, 24, 25, 32, 33, 40, 54, 55, 56, 57, 72, 73, 74, 77, 78, 82, 83, 84, 85, 86, 89, 91, 92, 95, 99, 100, 102, 104, 105, 110, 114, 115, 116, 117, 118, 119, 120, 121, 122, 128, 137, 138, 139, 152, 164, 165, 166, 168, 169, 171, 178, 179, 181, 184, 195, 215, 219, 221, 227, 233, 237, 240, 243, 252, 256, 258, 259, 260, 268, 269, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 295, 296, 297, 307, 309, 311, 312, 313, 314, 315, 317, 320, 322, 338, 343, 345, 347, 348, 350, 351, 352, 353, 354, 355, 356, 361, 366, 374, 383, 384],
}
from hashlib import sha256
assert sha256((root.parent/'v08/conditional/new_errors.jsonl').read_bytes()).hexdigest()=='742782624c30e91bb8c7ce5512ae2f41a73c3702afc11823d6ca2e70827836ef'
assert [x['record'] for x in a]==read('../v08/conditional/new_errors.jsonl')
assert sorted(n for group in tags.values() for n in group)==list(range(385))
names=dict(I="证据不足",H="模型幻觉",F="过滤误删",E="事件匹配错误",J="疑似裁判误判",R="阅读或推理错误",U="待定")
labels={n:k for k,v in tags.items() for n in v}
old,new=grades("old_check.json"),grades("new_check.json")
def table(title):
    lines=["# "+title,"","|类别|拒答转误答|正确转误答|合计|","|---|---:|---:|---:|"]
    for k in names:
        count=Counter(a[i]['record']['transition'] for i in tags[k])
        nums=[count["RW"],count["CW"],len(tags[k])]
        lines.append("|"+names[k]+"|"+"|".join(f"{v} ({v/n:.1%})" for v,n in zip(nums,[312,73,385]))+"|")
    return lines
out=table("v0.9 新增误答复核")
print("\n".join(out))
lines=["# 逐条归因","", "序号从 0 开始，按冻结明细顺序排列。RW 为拒答转误答，CW 为正确转误答。投票按 GLM、DeepSeek、Qwen 顺序。问号表示无效归因，未追加第三票的记录仅列两票。","","|序号|题号|检索|组|归因|原文 ID（实际可见）|归因票|问题|参考|旧答|新答|","|---|---|---|---|---|---|---|---|---|---|---|"]
for n,x in enumerate(a):
    j=x["record"];p=x["payload"]
    x["label"]=names[labels[n]]
    x["old_check"]=old.get((j["i"],j["baseline"]),[])
    x["new_check"]=new[j["i"],j["prediction"]]
    x["removed_gold"]=sorted(p["gold"].keys() & p["removed"].keys())
    if labels[n]=="F":assert p["removed"]
    fields=[n,j["i"],j["mode"],j["transition"],x["label"]," ".join(p["visible"]),"".join(v["label"] for v in x["votes"].values()),j["question"],j["reference"],j["baseline"],j["prediction"]]
    lines.append("|"+"|".join(str(s).replace("|","/").replace("\n"," ") for s in fields)+"|")
(root/"cases.md").write_text("\n".join(lines),encoding="utf8")
(root/"details.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in a),encoding="utf8")
(root/"counts.md").write_text("\n".join(out)+"\n",encoding="utf8")
for k,v in tags.items():
 print(k,len(set(a[i]['record']['i'] for i in v)),sum(bool(a[i]['removed_gold']) for i in v),sum(a[i]['record']['retried'] for i in v))
for i in [27,42,50,177,188,231,239,265,331,340,103,81,161,157,258,273,5,32,110,11]:
 j=a[i]['record'];print(i,j['i'],j['transition'],j['mode'])
