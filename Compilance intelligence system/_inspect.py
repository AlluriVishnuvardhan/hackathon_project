import json

with open("rbi_final.json", encoding="utf-8-sig") as f:
    data = json.load(f)

print(f"Source: {data['source']}")
print(f"Total: {data['total_extracted']}\n")
for i, c in enumerate(data["circulars"], 1):
    print(f"[{i}] TITLE : {c['title']}")
    print(f"    PDF   : {c['pdf_link']}")
    print(f"    URL   : {c['detail_url']}")
    print()
