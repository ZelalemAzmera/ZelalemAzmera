#!/usr/bin/env python3
"""Auto-detect languages, frameworks, databases, DevOps, tools, featured projects,
and self-hosted GitHub metrics SVG from ZelalemAzmera's repositories."""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
README_PATH = ROOT / "README.md"
CONFIG_PATH = ROOT / "stack-config.json"
METRICS_SVG_PATH = ROOT / "assets" / "metrics-card.svg"
SKYLINE_SVG_PATH = ROOT / "assets" / "contribution-skyline.svg"

STACK_START = "<!-- TECH-STACK:START -->"
STACK_END = "<!-- TECH-STACK:END -->"
PROJECTS_START = "<!-- PROJECTS:START -->"
PROJECTS_END = "<!-- PROJECTS:END -->"

CATEGORIES = [
    "Programming Languages",
    "Frontend",
    "Backend",
    "Database",
    "DevOps & Cloud",
    "Tools",
]

# Catalog: key -> (display_name, category, light_icon_url, optional_dark_icon_url)
CATALOG: dict[str, tuple[str, str, str, str | None]] = {
    # ── Programming Languages ────────────────────────────────────────────────
    "TypeScript": ("TypeScript", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/typescript/typescript-original.svg", None),
    "JavaScript": ("JavaScript", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/javascript/javascript-original.svg", None),
    "Python": ("Python", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/python/python-original.svg", None),
    "Rust": ("Rust", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/rust/rust-original.svg", "https://cdn.simpleicons.org/rust/ffffff"),
    "Go": ("Go", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/go/go-original.svg", None),
    "Java": ("Java", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/java/java-original.svg", None),
    "C++": ("C++", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/cplusplus/cplusplus-original.svg", None),
    "C": ("C", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/c/c-original.svg", None),
    "C#": ("C#", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/csharp/csharp-original.svg", None),
    "PHP": ("PHP", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/php/php-original.svg", None),
    "Ruby": ("Ruby", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/ruby/ruby-original.svg", None),
    "Swift": ("Swift", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/swift/swift-original.svg", None),
    "Kotlin": ("Kotlin", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/kotlin/kotlin-original.svg", None),
    "Dart": ("Dart", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/dart/dart-original.svg", None),
    "Shell": ("Bash", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/bash/bash-original.svg", "https://cdn.simpleicons.org/gnubash/ffffff"),
    "Solidity": ("Solidity", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/solidity/solidity-original.svg", None),

    # ── Frontend ─────────────────────────────────────────────────────────────
    "React": ("React", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/react/react-original.svg", None),
    "Next.js": ("Next.js", "Frontend", "https://cdn.worldvectorlogo.com/logos/nextjs-2.svg", "https://cdn.simpleicons.org/nextdotjs/ffffff"),
    "Vue.js": ("Vue.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/vuejs/vuejs-original.svg", None),
    "Svelte": ("Svelte", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/svelte/svelte-original.svg", None),
    "Angular": ("Angular", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/angularjs/angularjs-original.svg", None),
    "Astro": ("Astro", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/astro/astro-original.svg", None),
    "HTML": ("HTML5", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/html5/html5-original.svg", None),
    "CSS": ("CSS3", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/css3/css3-original.svg", None),
    "Tailwind CSS": ("Tailwind CSS", "Frontend", "https://www.vectorlogo.zone/logos/tailwindcss/tailwindcss-icon.svg", None),
    "Bootstrap": ("Bootstrap", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/bootstrap/bootstrap-plain.svg", None),
    "Framer Motion": ("Framer Motion", "Frontend", "https://cdn.worldvectorlogo.com/logos/framer-motion.svg", None),
    "Three.js": ("Three.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/threejs/threejs-original.svg", "https://cdn.simpleicons.org/threedotjs/ffffff"),
    "D3.js": ("D3.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/d3js/d3js-original.svg", None),
    "Chart.js": ("Chart.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/chartjs/chartjs-original.svg", None),
    "Flutter": ("Flutter", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/flutter/flutter-original.svg", None),

    # ── Backend ──────────────────────────────────────────────────────────────
    "Node.js": ("Node.js", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/nodejs/nodejs-original.svg", None),
    "Express.js": ("Express.js", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/express/express-original.svg", "https://cdn.simpleicons.org/express/ffffff"),
    "FastAPI": ("FastAPI", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/fastapi/fastapi-original.svg", None),
    "Django": ("Django", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/django/django-plain.svg", None),
    "Flask": ("Flask", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/flask/flask-original.svg", "https://cdn.simpleicons.org/flask/ffffff"),
    "NestJS": ("NestJS", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/nestjs/nestjs-original.svg", None),
    "GraphQL": ("GraphQL", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/graphql/graphql-plain.svg", None),
    "Solana": ("Solana", "Backend", "https://cdn.simpleicons.org/solana/9945FF", None),
    "Spring": ("Spring", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/spring/spring-original.svg", None),
    "Laravel": ("Laravel", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/laravel/laravel-original.svg", None),

    # ── Database ─────────────────────────────────────────────────────────────
    "PostgreSQL": ("PostgreSQL", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/postgresql/postgresql-original.svg", None),
    "MySQL": ("MySQL", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/mysql/mysql-original.svg", None),
    "MongoDB": ("MongoDB", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/mongodb/mongodb-original.svg", None),
    "Redis": ("Redis", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/redis/redis-original.svg", None),
    "SQLite": ("SQLite", "Database", "https://www.vectorlogo.zone/logos/sqlite/sqlite-icon.svg", None),
    "Supabase": ("Supabase", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/supabase/supabase-original.svg", None),
    "Firebase": ("Firebase", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/firebase/firebase-original.svg", None),
    "Prisma": ("Prisma", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/prisma/prisma-original.svg", "https://cdn.simpleicons.org/prisma/ffffff"),

    # ── DevOps & Cloud ───────────────────────────────────────────────────────
    "Docker": ("Docker", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/docker/docker-original.svg", None),
    "Nginx": ("Nginx", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/nginx/nginx-original.svg", None),
    "Vercel": ("Vercel", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/vercel/vercel-original.svg", "https://cdn.simpleicons.org/vercel/ffffff"),
    "GitHub Actions": ("GitHub Actions", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/githubactions/githubactions-original.svg", "https://cdn.simpleicons.org/githubactions/2088FF"),
    "Kubernetes": ("Kubernetes", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/kubernetes/kubernetes-icon.svg", None),
    "AWS": ("AWS", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/amazon_aws/amazon_aws-icon.svg", None),
    "Google Cloud": ("Google Cloud", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/google_cloud/google_cloud-icon.svg", None),
    "Azure": ("Azure", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/microsoft_azure/microsoft_azure-icon.svg", None),
    "Terraform": ("Terraform", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/terraform/terraform-original.svg", None),
    "Netlify": ("Netlify", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/netlify/netlify-original.svg", None),

    # ── Tools ────────────────────────────────────────────────────────────────
    "Git": ("Git", "Tools", "https://www.vectorlogo.zone/logos/git-scm/git-scm-icon.svg", None),
    "Vite": ("Vite", "Tools", "https://www.vectorlogo.zone/logos/vitejsdev/vitejsdev-icon.svg", None),
    "Playwright": ("Playwright", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/playwright/playwright-original.svg", None),
    "Vitest": ("Vitest", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/vitest/vitest-original.svg", None),
    "Jest": ("Jest", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/jest/jest-plain.svg", None),
    "ESLint": ("ESLint", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/eslint/eslint-original.svg", None),
    "pnpm": ("pnpm", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/pnpm/pnpm-original.svg", None),
    "Swagger": ("Swagger", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/swagger/swagger-original.svg", None),
    "Webpack": ("Webpack", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/webpack/webpack-original.svg", None),
    "Pytest": ("Pytest", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/pytest/pytest-original.svg", None),
    "Figma": ("Figma", "Tools", "https://www.vectorlogo.zone/logos/figma/figma-icon.svg", None),
    "VS Code": ("VS Code", "Tools", "https://www.vectorlogo.zone/logos/visualstudio_code/visualstudio_code-icon.svg", None),
    "Postman": ("Postman", "Tools", "https://www.vectorlogo.zone/logos/getpostman/getpostman-icon.svg", None),
}

LANGUAGE_ALIASES: dict[str, str] = {
    "HTML": "HTML",
    "CSS": "CSS",
    "SCSS": "CSS",
    "PLpgSQL": "PostgreSQL",
    "SQL": "PostgreSQL",
    "Dockerfile": "Docker",
    "Jupyter Notebook": "Python",
}

LANGUAGE_COLORS: dict[str, str] = {
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Python": "#3572A5",
    "CSS": "#563d7c",
    "HTML": "#e34c26",
    "Rust": "#dea584",
    "Shell": "#89e051",
    "PLpgSQL": "#336791",
    "Dockerfile": "#384d54",
}

FRONTEND_LANGUAGES = {"HTML", "CSS", "SCSS", "Sass", "Less", "Vue", "Svelte", "Astro", "QML"}
DATABASE_LANGUAGES = {"SQL", "PLpgSQL", "TSQL", "PLSQL", "Cypher", "Prisma"}
DEVOPS_LANGUAGES = {"Dockerfile", "HCL", "Nix", "Bicep", "Makefile"}

NPM_PACKAGES: dict[str, list[str]] = {
    "react": ["React"],
    "react-dom": ["React"],
    "next": ["Next.js"],
    "vue": ["Vue.js"],
    "nuxt": ["Vue.js"],
    "svelte": ["Svelte"],
    "@sveltejs/kit": ["Svelte"],
    "@angular/core": ["Angular"],
    "astro": ["Astro"],
    "tailwindcss": ["Tailwind CSS"],
    "@tailwindcss/postcss": ["Tailwind CSS"],
    "bootstrap": ["Bootstrap"],
    "framer-motion": ["Framer Motion"],
    "motion": ["Framer Motion"],
    "three": ["Three.js"],
    "d3": ["D3.js"],
    "chart.js": ["Chart.js"],
    "express": ["Express.js", "Node.js"],
    "@nestjs/core": ["NestJS", "Node.js"],
    "graphql": ["GraphQL"],
    "@solana/web3.js": ["Solana"],
    "@coral-xyz/anchor": ["Solana"],
    "prisma": ["Prisma"],
    "@prisma/client": ["Prisma"],
    "@supabase/supabase-js": ["Supabase"],
    "firebase": ["Firebase"],
    "firebase-admin": ["Firebase"],
    "@upstash/redis": ["Redis"],
    "redis": ["Redis"],
    "ioredis": ["Redis"],
    "pg": ["PostgreSQL"],
    "postgres": ["PostgreSQL"],
    "@neondatabase/serverless": ["PostgreSQL"],
    "mongoose": ["MongoDB"],
    "mongodb": ["MongoDB"],
    "mysql2": ["MySQL"],
    "sqlite3": ["SQLite"],
    "better-sqlite3": ["SQLite"],
    "vite": ["Vite"],
    "vitest": ["Vitest"],
    "@playwright/test": ["Playwright"],
    "playwright": ["Playwright"],
    "jest": ["Jest"],
    "eslint": ["ESLint"],
    "webpack": ["Webpack"],
    "swagger-ui-express": ["Swagger"],
}

PY_PACKAGES: dict[str, list[str]] = {
    "fastapi": ["FastAPI"],
    "django": ["Django"],
    "flask": ["Flask"],
    "supabase": ["Supabase"],
    "redis": ["Redis"],
    "aiosqlite": ["SQLite"],
    "psycopg": ["PostgreSQL"],
    "psycopg2": ["PostgreSQL"],
    "asyncpg": ["PostgreSQL"],
    "pymongo": ["MongoDB"],
    "pytest": ["Pytest"],
    "pytest-asyncio": ["Pytest"],
}


def github_get(url: str, token: str | None) -> Any:
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "ZelalemAzmera-Readme-AutoStack/2.0")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def url_ok(url: str) -> bool:
    req = urllib.request.Request(url, method="HEAD")
    req.add_header("User-Agent", "ZelalemAzmera-Readme-AutoStack/2.0")
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            return 200 <= resp.status < 400
    except Exception:
        return False


def resolve_unknown_language(lang: str) -> tuple[str, str, str, str | None]:
    if lang in FRONTEND_LANGUAGES:
        category = "Frontend"
    elif lang in DATABASE_LANGUAGES:
        category = "Database"
    elif lang in DEVOPS_LANGUAGES:
        category = "DevOps & Cloud"
    else:
        category = "Programming Languages"

    slug = re.sub(r"[^a-z0-9]", "", lang.lower())
    candidates = [
        f"https://raw.githubusercontent.com/devicons/devicon/master/icons/{slug}/{slug}-original.svg",
        f"https://raw.githubusercontent.com/devicons/devicon/master/icons/{slug}/{slug}-plain.svg",
        f"https://cdn.simpleicons.org/{urllib.parse.quote(slug)}",
    ]
    for candidate in candidates:
        if url_ok(candidate):
            return (lang, category, candidate, None)

    label = urllib.parse.quote(lang)
    fallback = f"https://img.shields.io/badge/{label}-111827?style=for-the-badge"
    return (lang, category, fallback, None)


def fetch_repos(username: str, token: str | None, include_forks: bool, ignore_repos: set[str]) -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    if token:
        try:
            page = 1
            while True:
                batch = github_get(
                    f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}",
                    token,
                )
                if not batch:
                    break
                repos.extend(batch)
                if len(batch) < 100:
                    break
                page += 1
        except urllib.error.HTTPError:
            repos = []

    if not repos:
        page = 1
        while True:
            batch = github_get(
                f"https://api.github.com/users/{username}/repos?per_page=100&page={page}",
                token,
            )
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1

    filtered = []
    for r in repos:
        if r.get("name") in ignore_repos:
            continue
        if not include_forks and r.get("fork"):
            continue
        if r.get("size", 0) == 0:
            continue
        filtered.append(r)
    return filtered


def fetch_file_text(owner: str, repo: str, path: str, token: str | None) -> str:
    encoded_path = "/".join(urllib.parse.quote(part) for part in path.split("/"))
    data = github_get(f"https://api.github.com/repos/{owner}/{repo}/contents/{encoded_path}", token)
    if isinstance(data, dict) and data.get("content"):
        return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
    return ""


def parse_requirements_names(text: str) -> set[str]:
    names: set[str] = set()
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        pkg = re.split(r"[<>=!~;\[\s]", line, maxsplit=1)[0].strip().lower()
        if pkg:
            names.add(pkg)
    return names


def extract_readme_summary(readme_text: str) -> str:
    """Extract a clean one-line project summary from a repository README.md."""
    h1_subtitle = ""
    candidates: list[str] = []
    for raw in readme_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# ") and not h1_subtitle:
            heading = line.lstrip("# ").strip()
            for sep in (" — ", " - "):
                if sep in heading:
                    h1_subtitle = heading.split(sep, 1)[1].strip()
                    break
            continue
        if line.startswith(("#", "[!", "<", "```", "---", "===", "|")):
            continue
        cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        cleaned = re.sub(r"\*(.+?)\*", r"\1", cleaned)
        cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
        cleaned = cleaned.lstrip("> -•").strip()
        if len(cleaned) < 20:
            continue
        if cleaned.lower().startswith((
            "this is a [next.js]",
            "this is a next.js",
            "this template provides",
            "first, run",
            "module:",
            "team:",
            "team members:",
            "co-designer",
            "co-designers:",
            "track:",
            "starter baseline:",
        )):
            continue
        candidates.append(cleaned)
        if len(candidates) >= 3:
            break
    summary = candidates[0] if candidates else h1_subtitle
    if not summary:
        return ""
    if len(summary) > 110:
        summary = summary[:107].rstrip(" ,.;:") + "..."
    return summary


def scan_repositories(
    username: str,
    token: str | None,
    config: dict[str, Any],
) -> tuple[dict[str, dict[str, int]], dict[str, tuple[str, str, str, str | None]], list[dict[str, Any]], dict[str, int]]:
    include_forks = bool(config.get("include_forks", False))
    ignore_repos = set(config.get("ignore_repos", []))
    ignore_items = set(config.get("ignore_items", []))

    repos = fetch_repos(username, token, include_forks, ignore_repos)
    detected: dict[str, dict[str, int]] = {c: {} for c in CATEGORIES}
    dynamic_catalog: dict[str, tuple[str, str, str, str | None]] = {}
    repo_records: list[dict[str, Any]] = []
    total_lang_bytes: dict[str, int] = {}

    def record_tech(repo_techs: set[str], key: str, weight: int = 1) -> None:
        if key in ignore_items:
            return
        if key in CATALOG:
            _, cat, _, _ = CATALOG[key]
        else:
            if key not in dynamic_catalog:
                dynamic_catalog[key] = resolve_unknown_language(key)
            _, cat, _, _ = dynamic_catalog[key]
        detected[cat][key] = detected[cat].get(key, 0) + weight
        repo_techs.add(key)

    if repos:
        detected["Tools"]["Git"] = len(repos)

    for repo in repos:
        name = repo["name"]
        owner = repo["owner"]["login"]
        repo_techs: set[str] = set()

        try:
            langs = github_get(f"https://api.github.com/repos/{owner}/{name}/languages", token)
            for lang_name, byte_count in langs.items():
                total_lang_bytes[lang_name] = total_lang_bytes.get(lang_name, 0) + int(byte_count)
                mapped = LANGUAGE_ALIASES.get(lang_name, lang_name)
                record_tech(repo_techs, mapped, max(1, int(byte_count // 1000) + 10))
        except Exception:
            pass

        try:
            tree_resp = github_get(
                f"https://api.github.com/repos/{owner}/{name}/git/trees/HEAD?recursive=1",
                token,
            )
            paths = [
                item["path"]
                for item in tree_resp.get("tree", [])
                if item.get("type") == "blob" and "node_modules/" not in item["path"]
            ]
        except Exception:
            paths = []

        if paths:
            if any(re.search(r"(^|/)(Dockerfile.*|docker-compose.*\.ya?ml)$", p) for p in paths):
                record_tech(repo_techs, "Docker", 20)
            if any(p.endswith("nginx.conf") for p in paths):
                record_tech(repo_techs, "Nginx", 15)
            if any(p.endswith("vercel.json") for p in paths):
                record_tech(repo_techs, "Vercel", 15)
            if any(p.startswith(".github/workflows/") for p in paths):
                record_tech(repo_techs, "GitHub Actions", 15)
            if any(p.endswith("pnpm-lock.yaml") or p.endswith("pnpm-workspace.yaml") for p in paths):
                record_tech(repo_techs, "pnpm", 15)
            if any(p.endswith("schema.prisma") for p in paths):
                record_tech(repo_techs, "Prisma", 15)
            if any(re.search(r"playwright\.config\.", p) for p in paths):
                record_tech(repo_techs, "Playwright", 15)
            if any(re.search(r"vitest\.config\.", p) for p in paths):
                record_tech(repo_techs, "Vitest", 15)
            if any(re.search(r"vite\.config\.", p) for p in paths):
                record_tech(repo_techs, "Vite", 15)
            if any(re.search(r"tailwind\.config\.", p) for p in paths):
                record_tech(repo_techs, "Tailwind CSS", 15)
            if any(re.search(r"next\.config\.", p) for p in paths):
                record_tech(repo_techs, "Next.js", 15)
            if any(re.search(r"(^|/)openapi\.ya?ml$", p) for p in paths):
                record_tech(repo_techs, "Swagger", 12)

            for pkg_path in [p for p in paths if p == "package.json" or p.endswith("/package.json")][:8]:
                if "/.agents/" in pkg_path:
                    continue
                try:
                    raw = fetch_file_text(owner, name, pkg_path, token)
                    pkg_json = json.loads(raw)
                    record_tech(repo_techs, "Node.js", 10)
                    all_deps = {}
                    all_deps.update(pkg_json.get("dependencies", {}) or {})
                    all_deps.update(pkg_json.get("devDependencies", {}) or {})
                    for dep in all_deps:
                        for key in NPM_PACKAGES.get(dep, []):
                            record_tech(repo_techs, key, 15)
                except Exception:
                    pass

            for req_path in [p for p in paths if p == "requirements.txt" or p.endswith("/requirements.txt")][:5]:
                try:
                    raw = fetch_file_text(owner, name, req_path, token)
                    for pkg in parse_requirements_names(raw):
                        for key in PY_PACKAGES.get(pkg, []):
                            record_tech(repo_techs, key, 15)
                except Exception:
                    pass

            for pp_path in [p for p in paths if p == "pyproject.toml" or p.endswith("/pyproject.toml")][:3]:
                try:
                    raw = fetch_file_text(owner, name, pp_path, token).lower()
                    for pkg, keys in PY_PACKAGES.items():
                        if re.search(rf'["\']{re.escape(pkg)}(?:\[|[<>=!~"\'])', raw):
                            for key in keys:
                                record_tech(repo_techs, key, 15)
                except Exception:
                    pass

            for dc_path in [p for p in paths if re.search(r"(^|/)docker-compose.*\.ya?ml$", p)][:3]:
                try:
                    raw = fetch_file_text(owner, name, dc_path, token).lower()
                    if "postgres" in raw:
                        record_tech(repo_techs, "PostgreSQL", 15)
                    if "redis" in raw:
                        record_tech(repo_techs, "Redis", 15)
                    if "mongo" in raw:
                        record_tech(repo_techs, "MongoDB", 15)
                    if "mysql" in raw:
                        record_tech(repo_techs, "MySQL", 15)
                    if "nginx" in raw:
                        record_tech(repo_techs, "Nginx", 15)
                except Exception:
                    pass

            for pr_path in [p for p in paths if p.endswith("schema.prisma")][:2]:
                try:
                    raw = fetch_file_text(owner, name, pr_path, token).lower()
                    if 'provider = "postgresql"' in raw:
                        record_tech(repo_techs, "PostgreSQL", 15)
                    elif 'provider = "mysql"' in raw:
                        record_tech(repo_techs, "MySQL", 15)
                    elif 'provider = "sqlite"' in raw:
                        record_tech(repo_techs, "SQLite", 15)
                    elif 'provider = "mongodb"' in raw:
                        record_tech(repo_techs, "MongoDB", 15)
                except Exception:
                    pass

            for cg_path in [p for p in paths if p == "Cargo.toml" or p.endswith("/Cargo.toml")][:3]:
                try:
                    raw = fetch_file_text(owner, name, cg_path, token).lower()
                    if "anchor-lang" in raw or "solana" in raw:
                        record_tech(repo_techs, "Solana", 15)
                except Exception:
                    pass

        summary = (repo.get("description") or "").strip()
        if not summary and not repo.get("private") and "README.md" in paths:
            try:
                summary = extract_readme_summary(fetch_file_text(owner, name, "README.md", token))
            except Exception:
                summary = ""

        repo_records.append(
            {
                "name": name,
                "url": repo.get("html_url", f"https://github.com/{owner}/{name}"),
                "homepage": (repo.get("homepage") or "").strip(),
                "private": bool(repo.get("private")),
                "stars": int(repo.get("stargazers_count", 0)),
                "pushed_at": repo.get("pushed_at", ""),
                "language": repo.get("language") or "",
                "summary": summary,
                "techs": sorted(repo_techs),
            }
        )

    pinned = config.get("pinned", {})
    for cat, items in pinned.items():
        if cat in detected and isinstance(items, list):
            for key in items:
                if key in CATALOG and key not in ignore_items:
                    detected[cat][key] = detected[cat].get(key, 0) + 1

    return detected, dynamic_catalog, repo_records, total_lang_bytes


def render_icon_html(display: str, light_url: str, dark_url: str | None) -> str:
    if "img.shields.io" in light_url:
        return f'<img src="{light_url}" alt="{display}" height="32" style="margin: 4px;" />'
    if dark_url:
        return (
            f'<picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="{dark_url}" />'
            f'<img src="{light_url}" alt="{display}" width="48" height="48" style="margin: 4px;" />'
            f'</picture>'
        )
    return f'<img src="{light_url}" alt="{display}" width="48" height="48" style="margin: 4px;" />'


def render_stack_section(
    detected: dict[str, dict[str, int]],
    dynamic_catalog: dict[str, tuple[str, str, str, str | None]],
) -> str:
    lines: list[str] = [STACK_START, "## 🛠️ Languages & Tools", ""]
    for cat in CATEGORIES:
        items = detected.get(cat, {})
        if not items:
            continue
        ordered = sorted(items.items(), key=lambda kv: (-kv[1], kv[0].lower()))
        imgs = []
        for key, _ in ordered:
            display, _, light_url, dark_url = CATALOG.get(key) or dynamic_catalog[key]
            imgs.append(render_icon_html(display, light_url, dark_url))
        lines.append(f"> ## {cat}")
        lines.append(f'<p align="center">{" ".join(imgs)}</p>')
        lines.append("")

    lines.append(STACK_END)
    return "\n".join(lines)


def render_projects_section(repo_records: list[dict[str, Any]], config: dict[str, Any]) -> str:
    public_repos = [r for r in repo_records if not r["private"]]
    by_name = {r["name"]: r for r in public_repos}
    featured_order: list[str] = config.get("featured_repos", [])
    max_items = int(config.get("max_featured_repos", 6))

    chosen: list[dict[str, Any]] = []
    seen: set[str] = set()
    for name in featured_order:
        if name in by_name and name not in seen:
            chosen.append(by_name[name])
            seen.add(name)

    remaining = sorted(
        [r for r in public_repos if r["name"] not in seen],
        key=lambda r: (r["stars"], len(r["techs"]), r["pushed_at"]),
        reverse=True,
    )
    for r in remaining:
        if len(chosen) >= max_items:
            break
        chosen.append(r)

    priority_tags = [
        "Next.js", "React", "FastAPI", "Solana", "Three.js", "Express.js",
        "TypeScript", "Python", "Rust", "Docker", "PostgreSQL", "Supabase", "Prisma", "Redis",
    ]

    lines = [
        PROJECTS_START,
        "## 🚀 Featured Projects",
        "",
        "| Project | Description | Detected Stack | Links |",
        "| :--- | :--- | :--- | :---: |",
    ]
    for r in chosen[:max_items]:
        title = f"[**{r['name']}**]({r['url']})"
        if r["stars"] > 0:
            title += f" `★ {r['stars']}`"
        desc = r["summary"] or f"{r['language'] or 'Software'} project on GitHub."
        desc = desc.replace("|", "\\|")
        tags = [t for t in priority_tags if t in r["techs"]][:4]
        if not tags and r["techs"]:
            tags = r["techs"][:4]
        tag_str = " · ".join(f"`{t}`" for t in tags) if tags else "—"
        links = [f"[Repo]({r['url']})"]
        if r["homepage"]:
            links.append(f"[Live]({r['homepage']})")
        lines.append(f"| {title} | {desc} | {tag_str} | {' · '.join(links)} |")

    lines.append("")
    lines.append(PROJECTS_END)
    return "\n".join(lines)


def render_metrics_svg(
    detected: dict[str, dict[str, int]],
    repo_records: list[dict[str, Any]],
    total_lang_bytes: dict[str, int],
) -> str:
    """Generate a self-hosted dark-theme metrics SVG card from real GitHub data."""
    total_repos = len(repo_records)
    total_stars = sum(r["stars"] for r in repo_records)
    total_tech = sum(len(v) for v in detected.values())
    total_bytes = sum(total_lang_bytes.values()) or 1

    sorted_langs = sorted(total_lang_bytes.items(), key=lambda kv: -kv[1])[:6]
    bar_width = 736
    bar_x = 32
    bar_y = 114

    bar_segments: list[str] = []
    legend_items: list[str] = []
    cur_x = float(bar_x)

    for idx, (lang, bcount) in enumerate(sorted_langs):
        pct = (bcount / total_bytes) * 100.0
        seg_w = max(4.0, (bcount / total_bytes) * bar_width)
        color = LANGUAGE_COLORS.get(lang, "#8b949e")
        bar_segments.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="10" fill="{color}" />'
        )
        cur_x += seg_w

        col = idx % 3
        row = idx // 3
        lx = 32 + col * 250
        ly = 152 + row * 24
        safe_lang = html.escape(lang)
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}" />'
            f'<text x="{lx + 16}" y="{ly}" fill="#e6edf3" font-size="12" font-family="Segoe UI, Ubuntu, sans-serif">'
            f'{safe_lang} <tspan fill="#8b949e">{pct:.1f}%</tspan></text>'
        )

    updated_date = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d UTC")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="205" viewBox="0 0 800 205" fill="none">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="800" y2="205" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0b1120" />
      <stop offset="50%" stop-color="#0d1526" />
      <stop offset="100%" stop-color="#0b192c" />
    </linearGradient>
    <linearGradient id="accentGrad" x1="0" y1="0" x2="800" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8" />
      <stop offset="50%" stop-color="#818cf8" />
      <stop offset="100%" stop-color="#34d399" />
    </linearGradient>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="10" rx="5" />
    </clipPath>
  </defs>

  <rect x="1" y="1" width="798" height="203" rx="14" fill="url(#bgGrad)" stroke="#1e293b" stroke-width="1.5" />
  <rect x="1" y="1" width="798" height="3" rx="1.5" fill="url(#accentGrad)" />

  <text x="32" y="34" fill="#f8fafc" font-size="16" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">
    Auto-Detected Repository &amp; Stack Pulse
  </text>
  <text x="768" y="34" text-anchor="end" fill="#64748b" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">
    Synced {updated_date}
  </text>

  <rect x="32" y="48" width="232" height="50" rx="10" fill="#0f172a" stroke="#1e293b" />
  <text x="48" y="68" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">REPOSITORIES SCANNED</text>
  <text x="48" y="89" fill="#38bdf8" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{total_repos}</text>

  <rect x="284" y="48" width="232" height="50" rx="10" fill="#0f172a" stroke="#1e293b" />
  <text x="300" y="68" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">TECHNOLOGIES DETECTED</text>
  <text x="300" y="89" fill="#34d399" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{total_tech}</text>

  <rect x="536" y="48" width="232" height="50" rx="10" fill="#0f172a" stroke="#1e293b" />
  <text x="552" y="68" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">REPOSITORY STARS</text>
  <text x="552" y="89" fill="#a78bfa" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{total_stars}</text>

  <rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="10" rx="5" fill="#1e293b" />
  <g clip-path="url(#barClip)">
    {''.join(bar_segments)}
  </g>

  {''.join(legend_items)}
</svg>
"""
    return svg


def fetch_contribution_calendar(username: str, token: str | None) -> list[dict[str, Any]]:
    """Fetch 1-year daily contribution counts from GitHub GraphQL API."""
    if not token:
        return []
    query = (
        "query($login: String!) { "
        "user(login: $login) { "
        "contributionsCollection { "
        "contributionCalendar { "
        "weeks { contributionDays { date contributionCount } } "
        "} } } }"
    )
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "ZelalemAzmera-Readme-AutoStack/2.0")
    req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        weeks = (
            data.get("data", {})
            .get("user", {})
            .get("contributionsCollection", {})
            .get("contributionCalendar", {})
            .get("weeks", [])
        )
        days: list[dict[str, Any]] = []
        for w in weeks:
            for d in w.get("contributionDays", []):
                days.append({"date": d["date"], "count": int(d["contributionCount"])})
        return days
    except Exception:
        return []


def render_skyline_svg(days_input: list[dict[str, Any]]) -> str:
    """Port of contribution-skyline.tsx 3D isometric renderer as a self-hosted SVG."""
    if not days_input:
        return ""

    # Build week x day grid matching contribution-skyline.tsx
    cells: list[dict[str, Any]] = []
    for i, d in enumerate(days_input):
        cells.append({
            "date": d["date"],
            "count": int(d["count"]),
            "level": 0,
            "week": i // 7,
            "day": i % 7,
        })
    weeks = (cells[-1]["week"] + 1) if cells else 0
    nz = sorted(c["count"] for c in cells if c["count"] > 0)
    max_count = nz[-1] if nz else 0
    busy = nz[int(0.95 * (len(nz) - 1))] if nz else 0
    for c in cells:
        cnt = c["count"]
        if cnt <= 0:
            c["level"] = 0
        elif busy <= 0:
            c["level"] = 4
        else:
            c["level"] = 1 + min(3, int((cnt / busy) * 4))

    # Stats matching computeStats()
    total = sum(c["count"] for c in cells)
    best_count = 0
    best_date: str | None = None
    run = 0
    run_start: str | None = None
    longest_days = 0
    longest_start: str | None = None
    longest_end: str | None = None
    for c in cells:
        if c["count"] > best_count:
            best_count = c["count"]
            best_date = c["date"]
        if c["count"] > 0:
            if run == 0:
                run_start = c["date"]
            run += 1
            if run > longest_days:
                longest_days = run
                longest_start = run_start
                longest_end = c["date"]
        else:
            run = 0

    j = len(cells) - 1
    if j >= 0 and cells[j]["count"] == 0:
        j -= 1
    end_at = j
    while j >= 0 and cells[j]["count"] > 0:
        j -= 1
    curr_days = end_at - j
    curr_start = cells[j + 1]["date"] if curr_days > 0 else None
    curr_end = cells[end_at]["date"] if curr_days > 0 else None

    def fmt_short(dstr: str | None) -> str:
        if not dstr:
            return "—"
        return dt.date.fromisoformat(dstr).strftime("%b %d").replace(" 0", " ")

    def fmt_year(dstr: str | None) -> str:
        if not dstr:
            return "—"
        return dt.date.fromisoformat(dstr).strftime("%b %d, %Y").replace(" 0", " ")

    def fmt_range(a: str | None, b: str | None, with_year: bool = False) -> str:
        if not a or not b:
            return "—"
        fn = fmt_year if with_year else fmt_short
        return f"{fn(a)} — {fn(b)}"

    # Month labels matching monthLabels()
    months: list[tuple[int, str]] = []
    prev_m = -1
    for w in range(weeks):
        idx = w * 7
        if idx >= len(cells):
            break
        d_obj = dt.date.fromisoformat(cells[idx]["date"])
        if d_obj.month != prev_m:
            months.append((w, d_obj.strftime("%b")))
        prev_m = d_obj.month
    if len(months) > 1 and months[1][0] - months[0][0] < 3:
        months.pop(0)

    # 3D Isometric projection matching camera(1) from contribution-skyline.tsx
    yaw = math.pi / 4.0
    elev = (34.0 * math.pi) / 180.0
    cs, sn = math.cos(yaw), math.sin(yaw)
    se, ce = math.sin(elev), math.cos(elev)

    def project(x: float, y: float, z: float) -> tuple[float, float]:
        return (x * cs - y * sn, (x * sn + y * cs) * se - z * ce)

    def bar_height(count: int) -> float:
        if count > 0 and max_count > 0:
            return 0.4 + ((count / max_count) ** 0.85) * 7.2
        return 0.2

    w_box = 0.9
    off = (1.0 - w_box) / 2.0

    minx, maxx = float("inf"), float("-inf")
    miny, maxy = float("inf"), float("-inf")

    def add_pt(x: float, y: float, z: float) -> None:
        nonlocal minx, maxx, miny, maxy
        px_v, py_v = project(x, y, z)
        minx = min(minx, px_v)
        maxx = max(maxx, px_v)
        miny = min(miny, py_v)
        maxy = max(maxy, py_v)

    for c in cells:
        x0 = c["week"] + off
        y0 = c["day"] + off
        z = bar_height(c["count"])
        c["h"] = z
        add_pt(x0, y0, z)
        add_pt(x0 + w_box, y0, z)
        add_pt(x0, y0 + w_box, z)
        add_pt(x0 + w_box, y0 + w_box, 0.0)
        add_pt(x0, y0 + w_box, 0.0)
        add_pt(x0 + w_box, y0, 0.0)
    add_pt(0.0, 8.5, 0.0)
    add_pt(float(weeks), 8.5, 0.0)

    W, H = 800.0, 390.0
    left, top, right, bottom = 28.0, 56.0, 28.0, 42.0
    aw = W - left - right
    ah = H - top - bottom
    bw = max(1e-6, maxx - minx)
    bh = max(1e-6, maxy - miny)
    s = min(aw / bw, ah / bh)
    ox = left + (aw - bw * s) / 2.0 - minx * s
    oy = top + (ah - bh * s) / 2.0 - miny * s

    def sx(x: float, y: float) -> float:
        return ox + (x * cs - y * sn) * s

    def sy(x: float, y: float, z: float) -> float:
        return oy + ((x * sn + y * cs) * se - z * ce) * s

    # GitHub Dark palette from PALETTES.github.dark
    palette_rgb = [
        (25, 36, 56),     # empty cell
        (14, 68, 41),     # level 1
        (0, 109, 50),     # level 2
        (38, 166, 65),    # level 3
        (57, 211, 83),    # level 4
    ]

    def rgb_hex(r: float, g: float, b: float) -> str:
        return f"#{int(round(r)):02x}{int(round(g)):02x}{int(round(b)):02x}"

    # Painter's sort back -> front
    ordered = sorted(cells, key=lambda c: (c["week"] + 0.5) * sn + (c["day"] + 0.5) * cs)

    def make_bar_faces(x0: float, y0: float, x1: float, y1: float, z: float) -> tuple[str, str, str]:
        p00z = (sx(x0, y0), sy(x0, y0, z))
        p10z = (sx(x1, y0), sy(x1, y0, z))
        p11z = (sx(x1, y1), sy(x1, y1, z))
        p01z = (sx(x0, y1), sy(x0, y1, z))

        p010 = (sx(x0, y1), sy(x0, y1, 0.0))
        p110 = (sx(x1, y1), sy(x1, y1, 0.0))
        p100 = (sx(x1, y0), sy(x1, y0, 0.0))

        pts_y = f"{p010[0]:.1f},{p010[1]:.1f} {p110[0]:.1f},{p110[1]:.1f} {p11z[0]:.1f},{p11z[1]:.1f} {p01z[0]:.1f},{p01z[1]:.1f}"
        pts_x = f"{p100[0]:.1f},{p100[1]:.1f} {p110[0]:.1f},{p110[1]:.1f} {p11z[0]:.1f},{p11z[1]:.1f} {p10z[0]:.1f},{p10z[1]:.1f}"
        pts_top = f"{p00z[0]:.1f},{p00z[1]:.1f} {p10z[0]:.1f},{p10z[1]:.1f} {p11z[0]:.1f},{p11z[1]:.1f} {p01z[0]:.1f},{p01z[1]:.1f}"
        return pts_y, pts_x, pts_top

    def anim_poly(pts_flat: str, pts_full: str, pts_peak: str, fill_hex: str, delay: float) -> str:
        rise_begin = f"{delay:.2f}s"
        wave_begin = f"{1.9 + delay * 1.5:.2f}s"
        return (
            f'<polygon points="{pts_full}" fill="{fill_hex}">'
            f'<animate attributeName="points" begin="{rise_begin}" dur="0.75s" '
            f'values="{pts_flat};{pts_full}" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" fill="freeze" />'
            f'<animate attributeName="points" begin="{wave_begin}" dur="4.5s" '
            f'values="{pts_full};{pts_peak};{pts_full}" keyTimes="0;0.3;1" calcMode="spline" '
            f'keySplines="0.45 0 0.55 1;0.45 0 0.55 1" repeatCount="indefinite" />'
            f'</polygon>'
        )

    polys_svg: list[str] = []
    busiest_beacon_pt: tuple[float, float] | None = None

    for c in ordered:
        x0 = c["week"] + off
        y0 = c["day"] + off
        x1 = x0 + w_box
        y1 = y0 + w_box
        z = c["h"]

        r, g, b = palette_rgb[c["level"]]
        tall = z * ce * s
        show_y = tall > 0.35 and w_box * cs * s > 0.35
        show_x = tall > 0.35 and w_box * sn * s > 0.35

        pts_y, pts_x, pts_top = make_bar_faces(x0, y0, x1, y1, z)
        if c["count"] > 0:
            z_peak = z * 1.22
            pts_y_flat, pts_x_flat, pts_top_flat = make_bar_faces(x0, y0, x1, y1, 0.05)
            pts_y_peak, pts_x_peak, pts_top_peak = make_bar_faces(x0, y0, x1, y1, z_peak)
            delay = (c["week"] / max(1, weeks - 1)) * 1.15 + (c["day"] / 6.0) * 0.12

            if show_y:
                polys_svg.append(anim_poly(pts_y_flat, pts_y, pts_y_peak, rgb_hex(r * 0.84, g * 0.84, b * 0.84), delay))
            if show_x:
                polys_svg.append(anim_poly(pts_x_flat, pts_x, pts_x_peak, rgb_hex(r * 0.68, g * 0.68, b * 0.68), delay))
            polys_svg.append(anim_poly(pts_top_flat, pts_top, pts_top_peak, rgb_hex(r, g, b), delay))

            if best_date and c["date"] == best_date:
                busiest_beacon_pt = (sx(x0 + w_box * 0.5, y0 + w_box * 0.5), sy(x0 + w_box * 0.5, y0 + w_box * 0.5, z))
        else:
            if show_y:
                polys_svg.append(f'<polygon points="{pts_y}" fill="{rgb_hex(r * 0.84, g * 0.84, b * 0.84)}" />')
            if show_x:
                polys_svg.append(f'<polygon points="{pts_x}" fill="{rgb_hex(r * 0.68, g * 0.68, b * 0.68)}" />')
            polys_svg.append(f'<polygon points="{pts_top}" fill="{rgb_hex(r, g, b)}" />')

    beacon_svg = ""
    if busiest_beacon_pt:
        bx, by = busiest_beacon_pt
        beacon_svg = (
            f'<g>'
            f'<circle cx="{bx:.1f}" cy="{by - 16:.1f}" r="4" stroke="#38bdf8" stroke-width="1.3" fill="none">'
            f'<animate attributeName="r" values="3;16" dur="2.2s" repeatCount="indefinite" />'
            f'<animate attributeName="opacity" values="0.9;0" dur="2.2s" repeatCount="indefinite" />'
            f'</circle>'
            f'<g>'
            f'<animateTransform attributeName="transform" type="translate" values="0,0;0,-5;0,0" dur="2.2s" repeatCount="indefinite" />'
            f'<polygon points="{bx:.1f},{by - 22:.1f} {bx + 5:.1f},{by - 16.5:.1f} {bx:.1f},{by - 11:.1f} {bx - 5:.1f},{by - 16.5:.1f}" fill="#38bdf8" stroke="#f8fafc" stroke-width="0.9" />'
            f'</g>'
            f'</g>'
        )

    # Front-edge month labels
    labels_svg: list[str] = []
    edge = float("-inf")
    for w, label in months:
        lx = sx(w + 0.5, 7.3)
        est_w = len(label) * 6.0
        if lx < edge or lx + est_w > W - 16:
            continue
        ly = sy(w + 0.5, 7.3, 0.0) + 12.0
        labels_svg.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" fill="#8b949e" font-size="10" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(label)}</text>'
        )
        edge = lx + est_w + 10.0

    # Legend swatches bottom-right
    legend_svg: list[str] = ['<text x="646" y="368" fill="#8b949e" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Less</text>']
    for idx, (r, g, b) in enumerate(palette_rgb):
        legend_svg.append(
            f'<rect x="{674 + idx * 14}" y="359" width="10" height="10" rx="2" fill="{rgb_hex(r, g, b)}" stroke="#334155" stroke-width="0.6" />'
        )
    legend_svg.append('<text x="748" y="368" fill="#8b949e" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">More</text>')

    first_date = cells[0]["date"] if cells else None
    last_date = cells[-1]["date"] if cells else None
    total_range = html.escape(fmt_range(first_date, last_date, True))
    best_sub = html.escape(fmt_short(best_date))
    longest_sub = html.escape(fmt_range(longest_start, longest_end))
    curr_sub = html.escape(fmt_range(curr_start, curr_end))
    longest_unit = "day" if longest_days == 1 else "days"
    curr_unit = "day" if curr_days == 1 else "days"
    best_unit = "contribution" if best_count == 1 else "contributions"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="390" viewBox="0 0 800 390" fill="none">
  <defs>
    <linearGradient id="skyBg" x1="0" y1="0" x2="800" y2="390" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0b1120" />
      <stop offset="55%" stop-color="#0d1526" />
      <stop offset="100%" stop-color="#0a1628" />
    </linearGradient>
    <linearGradient id="skyAccent" x1="0" y1="0" x2="800" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#26a641" />
      <stop offset="50%" stop-color="#39d353" />
      <stop offset="100%" stop-color="#38bdf8" />
    </linearGradient>
    <linearGradient id="scanSweep" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#39d353" stop-opacity="0" />
      <stop offset="50%" stop-color="#39d353" stop-opacity="0.09" />
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0" />
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="798" height="388" rx="14" />
    </clipPath>
  </defs>

  <rect x="1" y="1" width="798" height="388" rx="14" fill="url(#skyBg)" stroke="#1e293b" stroke-width="1.5" />
  <g clip-path="url(#cardClip)">
    <rect x="-240" y="0" width="240" height="390" fill="url(#scanSweep)">
      <animate attributeName="x" values="-240;820" dur="7s" repeatCount="indefinite" />
    </rect>
  </g>
  <rect x="1" y="1" width="798" height="3" rx="1.5" fill="url(#skyAccent)" />

  <!-- Live pulse indicator -->
  <circle cx="33" cy="27" r="3.5" fill="#39d353" />
  <circle cx="33" cy="27" r="3.5" stroke="#39d353" stroke-width="1.2" fill="none">
    <animate attributeName="r" values="3.5;10" dur="2.2s" repeatCount="indefinite" />
    <animate attributeName="opacity" values="0.85;0" dur="2.2s" repeatCount="indefinite" />
  </circle>

  <text x="46" y="32" fill="#f8fafc" font-size="15" font-family="Segoe UI, Ubuntu, sans-serif">
    <tspan font-weight="700">{total:,}</tspan><tspan fill="#cbd5e1"> contributions in the last year · 3D Skyline</tspan>
  </text>

  <!-- Corner Stats: Top-Right (1 year total + Busiest day) -->
  <text x="772" y="54" text-anchor="end" fill="#8b949e" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">1 year total</text>
  <text x="772" y="84" text-anchor="end" fill="#39d353" font-size="28" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{total:,}</text>
  <text x="772" y="100" text-anchor="end" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">{total_range}</text>

  <text x="772" y="128" text-anchor="end" fill="#8b949e" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Busiest day</text>
  <text x="772" y="158" text-anchor="end" fill="#39d353" font-size="28" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{best_count}</text>
  <text x="772" y="174" text-anchor="end" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">{best_unit} · {best_sub}</text>

  <!-- 3D Isometric Skyline -->
  <g>
    {''.join(polys_svg)}
    {beacon_svg}
    {''.join(labels_svg)}
  </g>

  <!-- Corner Stats: Bottom-Left (Longest streak + Current streak) -->
  <text x="28" y="242" fill="#8b949e" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Longest streak</text>
  <text x="28" y="272" fill="#39d353" font-size="28" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{longest_days} <tspan fill="#e2e8f0" font-size="13" font-weight="400">{longest_unit}</tspan></text>
  <text x="28" y="288" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">{longest_sub}</text>

  <text x="28" y="316" fill="#8b949e" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Current streak</text>
  <text x="28" y="346" fill="#39d353" font-size="28" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{curr_days} <tspan fill="#e2e8f0" font-size="13" font-weight="400">{curr_unit}</tspan></text>
  <text x="28" y="362" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">{curr_sub}</text>

  <!-- Bottom-right legend -->
  {''.join(legend_svg)}
</svg>
"""
    return svg


def replace_block(text: str, start_marker: str, end_marker: str, replacement: str) -> str:
    pattern = re.compile(re.escape(start_marker) + r".*?" + re.escape(end_marker), flags=re.DOTALL)
    if not pattern.search(text):
        raise RuntimeError(f"Could not find {start_marker} ... {end_marker} in README.md")
    return pattern.sub(replacement, text, count=1)


def main() -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    username = config.get("username", "ZelalemAzmera")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or None

    detected, dynamic_catalog, repo_records, total_lang_bytes = scan_repositories(username, token, config)
    stack_md = render_stack_section(detected, dynamic_catalog)
    projects_md = render_projects_section(repo_records, config)
    metrics_svg = render_metrics_svg(detected, repo_records, total_lang_bytes)

    METRICS_SVG_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_SVG_PATH.write_text(metrics_svg, encoding="utf-8")

    cal_days = fetch_contribution_calendar(username, token)
    skyline_svg = render_skyline_svg(cal_days)
    if skyline_svg:
        SKYLINE_SVG_PATH.parent.mkdir(parents=True, exist_ok=True)
        SKYLINE_SVG_PATH.write_text(skyline_svg, encoding="utf-8")
        print(f"Skyline SVG updated ({sum(d['count'] for d in cal_days)} contributions across {len(cal_days)} days)")
    else:
        print("Skyline SVG skipped (no GraphQL calendar data)")

    original = README_PATH.read_text(encoding="utf-8")
    updated = replace_block(original, STACK_START, STACK_END, stack_md)
    updated = replace_block(updated, PROJECTS_START, PROJECTS_END, projects_md)

    changed = updated != original
    if changed:
        README_PATH.write_text(updated, encoding="utf-8")

    print("Detected stack summary:")
    for cat in CATEGORIES:
        keys = [k for k, _ in sorted(detected[cat].items(), key=lambda kv: (-kv[1], kv[0].lower()))]
        print(f"  {cat}: {', '.join(keys) if keys else '(none)'}")
    print(f"Projects rendered: {min(len([r for r in repo_records if not r['private']]), int(config.get('max_featured_repos', 6)))}")
    print(f"README updated: {changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
