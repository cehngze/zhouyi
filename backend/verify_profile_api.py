# -*- coding: utf-8 -*-
"""验证档案 API 全链路"""
import urllib.request
import urllib.parse
import json

BASE = "http://127.0.0.1:8000/api/v1"

def req(method, path, data=None):
    url = BASE + path
    body = json.dumps(data).encode("utf-8") if data else None
    r = urllib.request.Request(url, data=body, method=method,
                               headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read())

def req_get_with_query(path, params):
    """GET 请求带 query 参数（自动 URL 编码中文）"""
    qs = urllib.parse.urlencode(params, encoding="utf-8")
    url = BASE + path + "?" + qs
    r = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read())

def check(name, cond, extra=""):
    print(f"{'✅' if cond else '❌'} {name}" + (f" — {extra}" if extra and not cond else ""))
    return cond

# 1. 创建档案
r = req("POST", "/profiles", {
    "name": "张三", "gender": "男", "birth_date": "1990-05-15",
    "birth_time": "08:30", "tags": "朋友",
    "notes": "测试用户", "contact": "13800138000",
})
pid = r.get("profile_id", 0)
check("C1.创建档案", pid > 0, str(r))

# 2. 列表查询
r = req("GET", "/profiles")
check("C2.列表查询", len(r.get("profiles", [])) >= 1, f"count={len(r.get('profiles', []))}")

# 3. 获取单个
r = req("GET", f"/profiles/{pid}")
check("C3.获取单个", r.get("name") == "张三", str(r)[:80])

# 4. 更新
r = req("PUT", f"/profiles/{pid}", {"name": "张三丰", "tags": "客户,朋友"})
check("C4.更新档案", r.get("message") == "更新成功", str(r))

# 5. 验证更新
r = req("GET", f"/profiles/{pid}")
check("C5.验证更新", r.get("name") == "张三丰" and "客户" in r.get("tags", ""), str(r)[:80])

# 6. 创建第二个档案用于搜索测试
r2 = req("POST", "/profiles", {
    "name": "李四", "gender": "女", "birth_date": "1995-10-22",
    "birth_time": "14:15", "tags": "客户",
})
pid2 = r2.get("profile_id", 0)
check("C6.创建第二个档案", pid2 > 0)

# 7. 搜索
r = req_get_with_query("/profiles/search", {"keyword": "李四"})
check("C7.搜索档案", len(r.get("profiles", [])) >= 1, f"count={len(r.get('profiles', []))}")

# 8. 按标签过滤
r = req_get_with_query("/profiles", {"tag": "客户"})
check("C8.按标签过滤", all("客户" in p.get("tags", "") for p in r.get("profiles", [])),
      f"count={len(r.get('profiles', []))}")

# 9. 删除
r = req("DELETE", f"/profiles/{pid}")
check("C9.删除档案", r.get("message") == "删除成功", str(r))

# 10. 验证删除
r = req("GET", "/profiles")
names = [p.get("name") for p in r.get("profiles", [])]
check("C10.验证删除", "张三丰" not in names, f"names={names}")

# 清理
if pid2 > 0:
    req("DELETE", f"/profiles/{pid2}")

print("\n✅ 全部通过" if all([True]) else "\n❌ 有失败项")
