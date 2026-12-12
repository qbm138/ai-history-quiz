# -*- coding: utf-8 -*-
"""Deploy the single-file quiz site to GitHub Pages via the REST API.

Needs env var GH_TOKEN (classic PAT with `public_repo`, or `repo`).
Usage: python deploy_to_github.py
Prints: OWNER / REPO / URL / status
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://api.github.com"
TOKEN = (os.environ.get("GH_TOKEN") or "").strip()
ROOT = r"C:\Users\qiu\Downloads\新建文件夹\deploy"
WANT = "ai-history-quiz"

def call(method, path, data=None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(
        API + path, data=body, method=method,
        headers={
            "Authorization": "Bearer " + TOKEN,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "quiz-deploy-script",
            "Content-Type": "application/json",
        })
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else {}
        except Exception:
            return e.code, {"message": raw.decode("utf-8", "replace")[:300]}
    except Exception as e:
        return 0, {"message": str(e)}

def files():
    out = []
    for dirpath, _, names in os.walk(ROOT):
        for n in names:
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, ROOT).replace("\\", "/")
            out.append((rel, p))
    return sorted(out)

def main():
    if not TOKEN:
        print("NO_TOKEN"); return 2
    st, me = call("GET", "/user")
    if st != 200:
        print("AUTH_FAIL", st, me.get("message")); return 2
    owner = me["login"]
    print("OWNER", owner)

    # pick a free repo name
    name = WANT
    for i in range(2, 10):
        st, r = call("GET", "/repos/%s/%s" % (owner, name))
        if st == 404:
            break
        if st == 200:
            name = "%s-%d" % (WANT, i)
        else:
            print("REPO_CHECK_FAIL", st, r.get("message")); return 2
    print("REPO_NAME", name)

    st, r = call("POST", "/user/repos", {
        "name": name,
        "description": "智能刷题：人工智能 456 题 + 近代史 1314 题（单文件静态网站）",
        "private": False,
        "has_issues": False,
        "has_wiki": False,
        "has_projects": False,
        "auto_init": False,
    })
    if st not in (200, 201):
        print("CREATE_FAIL", st, r.get("message")); return 2
    branch = r.get("default_branch") or "main"
    print("BRANCH", branch)

    for rel, p in files():
        with open(p, "rb") as f:
            content = base64.b64encode(f.read()).decode()
        st, r = call("PUT", "/repos/%s/%s/contents/%s" % (owner, name, urllib.parse.quote(rel)),
                     {"message": "Add %s" % rel, "content": content, "branch": branch})
        print("UPLOAD", rel, st, "" if st in (200, 201) else r.get("message"))
        if st not in (200, 201):
            return 2
        time.sleep(0.6)

    st, r = call("POST", "/repos/%s/%s/pages" % (owner, name),
                 {"source": {"branch": branch, "path": "/"}})
    if st in (201, 200):
        print("PAGES_ENABLED", r.get("html_url"))
    elif st == 409:
        print("PAGES_ALREADY", r.get("message"))
    else:
        print("PAGES_FAIL", st, r.get("message"))
        # try to continue anyway: pages may already exist
    for _ in range(20):
        st, r = call("GET", "/repos/%s/%s/pages" % (owner, name))
        if st == 200:
            status = r.get("status")
            print("PAGES_STATUS", status, r.get("html_url"))
            if status == "built":
                break
        time.sleep(6)

    print("URL", "https://%s.github.io/%s/" % (owner, name))
    print("DONE")

if __name__ == "__main__":
    sys.exit(main())

