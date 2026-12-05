# -*- coding: utf-8 -*-
"""Phần dùng chung của các bộ kiểm thử: địa chỉ API, chuỗi kết nối CSDL và hàm gọi API."""
import json
import os
import urllib.error
import urllib.request

B = "http://127.0.0.1:8000/api"
# May khac ten SQL Server hoac dung ODBC Driver 18: dat bien moi truong DB_CONNECTION_STRING (cung chuoi trong .env).
CS = os.getenv("DB_CONNECTION_STRING") or r"DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=OnThiDGNL_DB;Trusted_Connection=yes;TrustServerCertificate=yes;"


def call(m, path, body=None, tok=None, raw=None, ctype="application/json"):
    """Gọi một API, trả (mã trạng thái, nội dung). raw: gửi nguyên dữ liệu byte thay cho body JSON."""
    h = {"Content-Type": ctype}
    if tok:
        h["Authorization"] = "Bearer " + tok
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
    r = urllib.request.Request(B + path, data=data, headers=h, method=m)
    try:
        with urllib.request.urlopen(r) as x:
            return x.status, x.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
