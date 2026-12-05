# -*- coding: utf-8 -*-
"""Kiem thu tai (load test) don gian: gia lap 10, 25, 50 nguoi dung DONG THOI, moi nguoi lap lai 5 lan
"tai de 12 cau (GET /api/questions?examCode=...) roi nop bai (POST /api/exam/submit)". Do thoi gian p50, p95, p99,
ty le loi va so yeu cau moi giay. Chay khi back-end cong 8000 dang chay: python tests/kiemthu_tai.py
Luu y: chay tren mot may (may chu, CSDL va cong cu do cung mot may) nen chi danh gia muc chiu tai trong moi
truong thu nghiem cuc bo, khong thay the kiem thu tai tren may chu that."""
import concurrent.futures as cf, json, statistics, sys, time, urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf8")
B = "http://127.0.0.1:8000/api"
LAP = 5


def call(m, path, body=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(B + path, data=None if body is None else json.dumps(body).encode(), headers=h, method=m)
    a = time.perf_counter()
    try:
        with urllib.request.urlopen(r, timeout=30) as x: x.read(); ok = x.status < 400
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        ok = False
    return ok, (time.perf_counter() - a) * 1000


adm = json.loads(urllib.request.urlopen(urllib.request.Request(B + "/auth/login", data=json.dumps({"Username": "admin", "Password": "Admin@123"}).encode(),
                                                                headers={"Content-Type": "application/json"}, method="POST")).read())["AccessToken"]
with urllib.request.urlopen(urllib.request.Request(B + "/questions", headers={"Authorization": "Bearer " + adm})) as x:
    de = [q for q in json.loads(x.read()) if q["ExamCode"] == "SINH10-GK1-MD01"]
BAI = {"answers": [{"questionId": q["Id"], "selectedAnswer": q["CorrectAnswer"]} for q in de], "examCode": "SINH10-GK1-MD01"}


def mot_nguoi(_):
    kq = []
    for _ in range(LAP):
        kq.append(("GET /questions",) + call("GET", "/questions?examCode=SINH10-GK1-MD01"))  # nhu trang lam bai
        kq.append(("POST /exam/submit",) + call("POST", "/exam/submit", BAI, adm))
    return kq


def pct(xs, p): return round(sorted(xs)[max(0, int(len(xs) * p / 100) - 1)], 1)


print(f"Kiem thu tai: moi nguoi dung lap {LAP} lan (tai de + nop bai 12 cau), cac nguoi dung chay dong thoi.\n")
print(f"{'Dong thoi':>9}  {'API':18}{'So yc':>6}{'Loi':>5}{'TB ms':>8}{'p50':>7}{'p95':>7}{'p99':>7}{'Max':>8}{'yc/giay':>9}")
tong_loi = 0
for n in (10, 25, 50):
    t0 = time.perf_counter()
    with cf.ThreadPoolExecutor(n) as ex:
        rows = [r for kq in ex.map(mot_nguoi, range(n)) for r in kq]
    giay = time.perf_counter() - t0
    for api in ("GET /questions", "POST /exam/submit"):
        xs = [ms for a, ok, ms in rows if a == api]
        loi = sum(1 for a, ok, ms in rows if a == api and not ok); tong_loi += loi
        print(f"{n:>9}  {api:18}{len(xs):>6}{loi:>5}{statistics.mean(xs):>8.1f}{pct(xs, 50):>7}{pct(xs, 95):>7}{pct(xs, 99):>7}{max(xs):>8.1f}{len(xs) / giay:>9.1f}")
print(f"\nTONG HOP: {tong_loi} yeu cau loi tren tong so {sum(2 * LAP * n for n in (10, 25, 50))} yeu cau")

# ---------------------------------------------------------------- kich ban 2: luot thi that, ghi CSDL dong thoi
# Kich ban 1 nop bai khong kem ma luot nen khong ghi CSDL. Kich ban 2: moi nguoi mot tai khoan rieng, mo luot thi
# (POST /exam/start, khoa UPDLOCK/HOLDLOCK) roi nop bai kem ma luot (ghi ExamResults, ExamResultAnswers, ExamSessions)
# cung luc. Tai khoan va ket qua tam (kt_tai_*) duoc xoa o cuoi.
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pyodbc
from chung import CS

N2, LAP2, TAG = 25, 3, str(int(time.time()))[-6:]
MAU = f"kt_tai_{TAG}_%"


def tra(m, path, body=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(B + path, data=None if body is None else json.dumps(body).encode(), headers=h, method=m)
    a = time.perf_counter()
    try:
        with urllib.request.urlopen(r, timeout=30) as x: d = json.loads(x.read() or b"null"); ok = x.status < 400
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError):
        d, ok = None, False
    return ok, (time.perf_counter() - a) * 1000, d


def thi_that(tok):
    kq = []
    for _ in range(LAP2):
        ok, ms, s = tra("POST", "/exam/start", {"ExamCode": "SINH10-GK1-MD01"}, tok)
        kq.append(("POST /exam/start", ok, ms))
        ok, ms, r = tra("POST", "/exam/submit", dict(BAI, sessionId=(s or {}).get("SessionId")), tok)
        kq.append(("POST /exam/submit", ok and bool((r or {}).get("Saved")), ms))
    return kq


try:
    toks = []
    for i in range(N2):
        u = f"kt_tai_{TAG}_{i}"
        tra("POST", "/auth/register", {"Username": u, "Password": "KtTai@" + TAG, "FullName": "Kiem thu tai"})
        toks.append(tra("POST", "/auth/login", {"Username": u, "Password": "KtTai@" + TAG})[2]["AccessToken"])
    print(f"\nKich ban 2: {N2} tai khoan rieng dong thoi, moi nguoi {LAP2} luot thi that (mo luot roi nop bai co luu).")
    print(f"{'Dong thoi':>9}  {'API':18}{'So yc':>6}{'Loi':>5}{'TB ms':>8}{'p50':>7}{'p95':>7}{'p99':>7}{'Max':>8}{'yc/giay':>9}")
    t0 = time.perf_counter()
    with cf.ThreadPoolExecutor(N2) as ex:
        rows = [r for kq in ex.map(thi_that, toks) for r in kq]
    giay = time.perf_counter() - t0
    loi2 = 0
    for api in ("POST /exam/start", "POST /exam/submit"):
        xs = [ms for a, ok, ms in rows if a == api]
        loi = sum(1 for a, ok, ms in rows if a == api and not ok); loi2 += loi
        print(f"{N2:>9}  {api:18}{len(xs):>6}{loi:>5}{statistics.mean(xs):>8.1f}{pct(xs, 50):>7}{pct(xs, 95):>7}{pct(xs, 99):>7}{max(xs):>8.1f}{len(xs) / giay:>9.1f}")
    cn = pyodbc.connect(CS, autocommit=True)
    luu = cn.execute("SELECT COUNT(*) FROM ExamResults r JOIN Users u ON u.Id = r.UserId WHERE u.Username LIKE ?", MAU).fetchone()[0]
    print(f"TONG HOP KICH BAN 2: {loi2} yeu cau loi tren {len(rows)} yeu cau; CSDL luu {luu}/{N2 * LAP2} ket qua")
finally:
    cn = pyodbc.connect(CS, autocommit=True)
    u = "(SELECT Id FROM Users WHERE Username LIKE ?)"
    cn.execute(f"DELETE FROM ExamSessions WHERE UserId IN {u}", MAU)
    cn.execute(f"DELETE FROM ExamResultAnswers WHERE ResultId IN (SELECT Id FROM ExamResults WHERE UserId IN {u})", MAU)
    cn.execute(f"DELETE FROM ExamResults WHERE UserId IN {u}", MAU)
    cn.execute("DELETE FROM Users WHERE Username LIKE ?", MAU)
