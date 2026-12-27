#!/usr/bin/env python3
"""Render the profile's most-starred public repositories in both color schemes.

    python .github/scripts/gen_projects.py                      # daily workflow
    python .github/scripts/gen_projects.py --out assets         # local preview
    python .github/scripts/gen_projects.py --data repos.json    # offline preview

Uses only the Python standard library.
"""

import argparse
import json
import os
import unicodedata
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USER = "KurohaneKaoruko"
LIMIT = 6
EXCLUDE = set()  # optional repository names to omit
PIN = []         # optional repository names to list first, in order

# Repository IDs survive renames. Always display the name returned by GitHub.
BLURBS = {
    1333278181: "为长篇小说写作设计的智能体预设",
    1161116775: "集中查看 Screeps 的游戏数据",
    1153495189: "在本地编写小说与剧本",
    1130407364: "Screeps 的网页工具箱",
    1123698855: "用 Rust 写的命令行工具集",
    1413819359: "在本地模拟运行 Screeps 代码",
    958734434: "小游戏、算法和可视化实验",
    1168335883: "经营一家女仆咖啡厅的单机游戏",
    1410682040: "可复用的小说写作技能集",
    1427966136: "本地图片管理与无限画布",
}

# Background, primary text, secondary text, divider, accent.
THEMES = {
    "dark": ("#17191d", "#f6f5f1", "#b5b7bd", "#33363b", "#ff635e"),
    "light": ("#f6f6f4", "#18191b", "#50535b", "#dededc", "#ce3538"),
}


def clip(value, units):
    """Fit one line, counting full-width letters and CJK characters twice."""
    text = " ".join((value or "").split()) or "—"
    size = 0
    for i, char in enumerate(text):
        size += 2 if unicodedata.east_asian_width(char) in "WF" else 1
        if size > units:
            return text[:i].rstrip(" ，、,。") + "…"
    return text


def pick(repos):
    candidates = [
        r
        for r in repos
        if r["name"] != USER
        and r["name"] not in EXCLUDE
        and not any(r.get(key) for key in ("fork", "archived", "private"))
    ]
    candidates.sort(key=lambda r: (r["stargazers_count"], r["pushed_at"]), reverse=True)
    if PIN:
        by_name = {repo["name"]: repo for repo in candidates}
        pinned = [by_name[name] for name in PIN if name in by_name]
        candidates = pinned + [repo for repo in candidates if repo["name"] not in PIN]
    return candidates[:LIMIT]


def render(repos, palette):
    bg, ink, muted, line, red = palette
    height = 98 + 69 * len(repos)
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="{height}" viewBox="0 0 1040 {height}" role="img" aria-labelledby="title">
  <title id="title">{USER} · 公开仓库星标排行</title>
  <style>
    text {{ font-family: 'Segoe UI','PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif; fill: {muted}; font-size: 19px }}
    .heading {{ fill: {ink}; font-weight: 700; font-size: 27px }}
    .rank,.name,.count,.language,.summary {{ font-family: 'SFMono-Regular',Consolas,'Liberation Mono','PingFang SC','Microsoft YaHei','Noto Sans CJK SC',monospace }}
    .name {{ font-size: 22px; font-weight: 600; fill: {ink} }}
    .count {{ font-size: 23px; fill: {ink} }}
    .language {{ font-size: 18px }}
    @media (max-width: 610px) {{
      .summary {{ display: none }}
      .heading {{ font-size: 37px }}
      .name {{ font-size: 38px }}
      .rank,.language,.more {{ font-size: 31px }}
      .language {{ transform: translateX(-165px) }}
      .count {{ font-size: 36px }}
      .star {{ transform: translateX(-36px) }}
    }}
  </style>
  <defs>
    <path id="star" d="M0-12 3.8-4 12-3 6 3 7.4 11 0 7-7.4 11-6 3-12-3-3.8-4Z" fill="{red}"/>
  </defs>
  <rect width="1040" height="{height}" rx="16" fill="{bg}"/>
  <text x="36" y="53" class="heading">星标排行</text>
  <text x="970" y="52" text-anchor="end" class="more">全部仓库</text>
  <path d="M983 50l16-16m-15 0h15v15" fill="none" stroke="{red}" stroke-width="2.6"/>"""]
    for i, repo in enumerate(repos):
        name = escape(clip(repo["name"], 20))
        summary = escape(clip(BLURBS.get(repo.get("id")) or repo.get("description"), 30))
        language = escape(clip(repo.get("language"), 11))
        count = repo["stargazers_count"]
        star_x = 974 - 14 * len(str(count))
        svg.append(f"""  <g transform="translate(0 {82 + 69 * i})">
    <path d="M36 0H1004" stroke="{line}"/>
    <text x="36" y="42" class="rank">{i + 1:02}</text>
    <text x="92" y="42" class="name">{name}</text>
    <text x="390" y="42" class="summary">{summary}</text>
    <text x="773" y="42" class="language">{language}</text>
    <use href="#star" x="{star_x}" y="34" class="star"/>
    <text x="1004" y="42" text-anchor="end" class="count">{count}</text>
  </g>""")
    return "\n".join(svg) + "\n</svg>\n"


def fetch():
    url = f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed"
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USER}-readme-bot",
    })
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("dist/assets/projects"))
    parser.add_argument("--data", type=Path, help="saved GitHub repository list")
    args = parser.parse_args()
    repos = json.loads(args.data.read_text(encoding="utf-8")) if args.data else fetch()
    picked = pick(repos)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, palette in THEMES.items():
        path = args.out / f"projects-{name}.svg"
        path.write_text(render(picked, palette), encoding="utf-8", newline="\n")
        print(f"{path}  ({len(picked)} repos)")


if __name__ == "__main__":
    main()
