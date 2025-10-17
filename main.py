#!/usr/bin/env python
# coding: utf-8

# In[25]:


import requests
import csv
import time
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt


# In[6]:


API = "https://vi.wikipedia.org/w/api.php"
HEADERS = {
    "User-Agent": "WikiDFS/1.0 (academic use; contact: your_email@example.com)"
}


# In[7]:


def fetch_links(title: str, max_links=None):
    """
    Lấy các liên kết nội bộ (namespace 0) từ một bài viết Wikipedia.
    """
    links = []
    cont = {}
    while True:
        params = {
            "action": "query",
            "format": "json",
            "prop": "links",
            "titles": title,
            "plnamespace": 0,
            "pllimit": "max",
        }
        params.update(cont)

        r = requests.get(API, params=params, headers=HEADERS, timeout=30)
        r.raise_for_status()
        data = r.json()

        pages = data.get("query", {}).get("pages", {})
        for _, page in pages.items():
            pls = page.get("links", [])
            for l in pls:
                t = l.get("title")
                if t:
                    links.append(t)

        if max_links and len(links) >= max_links:
            links = links[:max_links]
            break

        if "continue" in data:
            cont = data["continue"]
            time.sleep(0.1)
        else:
            break
    return links


# In[8]:


# 🔍 Truy cập node Cristiano Ronaldo và lấy danh sách liên kết
title = "Cristiano Ronaldo"

print(f"Đang lấy liên kết từ trang: {title}")
links = fetch_links(title)

print(f"Tổng số liên kết nội bộ tìm thấy: {len(links)}\n")
for i, link in enumerate(links[:20], 1):
    print(f"{i:>3}. {link}")


# In[9]:


# 💾 Lưu danh sách liên kết ra CSV
csv_path = "ronaldo_links.csv"
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["src_title", "dst_title"])
    for link in links:
        writer.writerow([title, link])

print(f"✅ Đã lưu file: {csv_path}")


# In[10]:


def get_page_info(title):
    params = {
        "action": "query",
        "format": "json",
        "titles": title,
        "prop": "info",
        "inprop": "url|displaytitle"
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=20)
    data = r.json().get("query", {}).get("pages", {})
    for _, page in data.items():
        return {
            "title": page.get("title"),
            "pageid": page.get("pageid"),
            "fullurl": page.get("fullurl"),
        }
    return None


# In[11]:


with open("seed_players.txt", encoding="utf-8") as f:
    seed_titles = [line.strip() for line in f if line.strip()]

infos = []
for title in seed_titles:
    info = get_page_info(title)
    if info:
        infos.append(info)

df = pd.DataFrame(infos)
df.to_csv("seed_nodes_info.csv", index=False, encoding="utf-8")
print("✅ Đã lưu danh sách ban đầu: seed_nodes_info.csv")
df


# In[14]:


def fetch_links(title):
    params = {
        "action": "query",
        "format": "json",
        "prop": "links",
        "titles": title,
        "plnamespace": 0,
        "pllimit": "max",
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=30)
    data = r.json().get("query", {}).get("pages", {})
    for _, page in data.items():
        return [l["title"] for l in page.get("links", []) if "title" in l]
    return []

# Ví dụ: lấy liên kết của Cristiano Ronaldo
ronaldo_links = fetch_links("Cristiano Ronaldo")
print(f"Số liên kết từ Ronaldo: {len(ronaldo_links)}")
print("10 liên kết đầu tiên:", ronaldo_links[:10])


# In[15]:


PREMIER_RULES = [
    "Premier League",
    "Ngoại hạng Anh",
    "Manchester",
    "Liverpool",
    "Arsenal",
    "Chelsea",
    "Tottenham",
    "Newcastle",
    "Aston Villa",
    "West Ham",
    "Brighton",
    "Crystal Palace",
    "Nottingham Forest",
    "Fulham",
    "Wolverhampton",
    "Everton",
    "Brentford",
    "Bournemouth",
    "Luton Town",
    "Burnley",
    "Sheffield United",
]


# In[16]:


def fetch_links(title):
    """Lấy danh sách liên kết nội bộ từ 1 bài."""
    links, cont = [], {}
    while True:
        params = {
            "action": "query",
            "format": "json",
            "prop": "links",
            "titles": title,
            "plnamespace": 0,
            "pllimit": "max",
        }
        params.update(cont)
        r = requests.get(API, params=params, headers=HEADERS, timeout=30)
        r.raise_for_status()
        data = r.json()
        pages = data.get("query", {}).get("pages", {})
        for _, page in pages.items():
            for l in page.get("links", []):
                t = l.get("title")
                if t:
                    links.append(t)
        if "continue" in data:
            cont = data["continue"]
            time.sleep(0.1)
        else:
            break
    return links


# In[17]:


def is_premier_related(title: str) -> bool:
    """Giữ lại các trang có tiêu đề chứa từ khóa Premier League / CLB / cầu thủ Anh."""
    lower = title.lower()
    for kw in PREMIER_RULES:
        if kw.lower() in lower:
            return True
    return False


# In[19]:


def expand_premier_league(seed_titles, max_new=100):
    """Mở rộng seed trong phạm vi Premier League."""
    new_nodes = set()
    for seed in seed_titles:
        try:
            links = fetch_links(seed)
        except Exception as e:
            print(f"[WARN] Lỗi khi lấy liên kết {seed}: {e}")
            continue

        related = [l for l in links if is_premier_related(l)]
        new_nodes.update(related)
        print(f"✅ {seed}: thêm {len(related)} node, tổng tích lũy {len(new_nodes)}")

        if len(new_nodes) >= max_new:
            break
    return list(new_nodes)[:max_new]


# In[20]:


seed_titles = [
"Premier League",
"Manchester United F.C.",
"Manchester City F.C.",
"Liverpool F.C.",
"Arsenal F.C.",
"Chelsea F.C.",
"Tottenham Hotspur F.C."
]


# In[21]:


expanded = expand_premier_league(seed_titles, max_new=150)
print(f"\nTổng số node mở rộng: {len(expanded)}")


# In[28]:


print("\n=== 🔍 Danh sách mở rộng Premier League (20 đầu tiên) ===")
for i, t in enumerate(expanded[:20], 1):
    print(f"{i:>3}. {t}")

pd.DataFrame({"expanded_title": expanded}).to_csv(
    "expanded_premier_league.csv", index=False, encoding="utf-8"
)
print("\n📁 Đã lưu expanded_premier_league.csv với tổng:", len(expanded))


# In[ ]:




