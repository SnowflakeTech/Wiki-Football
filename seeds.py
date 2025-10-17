# --- seeds.py ---
seed_players = [
    "Cristiano Ronaldo",
    "Lionel Messi",
    "Neymar",
    "Kylian Mbappé",
    "Harry Kane",
    "Mohamed Salah",
    "Erling Haaland",
    "Kevin De Bruyne",
    "Robert Lewandowski",
    "Luka Modrić"
]

# Lưu vào file để dùng cho DFS crawl sau này
with open("seed_players.txt", "w", encoding="utf-8") as f:
    for name in seed_players:
        f.write(name + "\n")

print("✅ Đã tạo tập hạt giống: seed_players.txt")
