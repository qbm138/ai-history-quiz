# -*- coding: utf-8 -*-
"""Validate the pasted PAT; try a few obvious character fixes if it contains a non-base62 char."""
import json, urllib.request, urllib.error

RAW = "ghp_hQCEVBjfIIKbRt\u03b8lQdB2pOUtB4bgeweYLv16"

def check(tok):
    req = urllib.request.Request("https://api.github.com/user", headers={
        "Authorization": "Bearer " + tok,
        "Accept": "application/vnd.github+json",
        "User-Agent": "pat-check",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception as e:
        return 0, {"err": str(e)}

cands = [("as-is", RAW)]
for ch in "htl0bn8o":
    cands.append(("theta->" + ch, RAW.replace("\u03b8", ch, 1)))

print("len", len(RAW))
for label, tok in cands:
    st, info = check(tok)
    print(label, "->", st, info.get("login", ""))
    if st == 200:
        open(r"C:\Users\qiu\Downloads\新建文件夹\deploy\.token.txt", "w", encoding="utf-8").write(tok)
        print("SAVED variant:", label)
        break
