#!/usr/bin/env python3
"""Auto-detect languages, frameworks, databases, DevOps, and tools from GitHub repos
and update the TECH-STACK section of README.md."""

from __future__ import annotations

import base64
import json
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

START_MARKER = "<!-- TECH-STACK:START -->"
END_MARKER = "<!-- TECH-STACK:END -->"

CATEGORIES = [
    "Programming Languages",
    "Frontend",
    "Backend",
    "Database",
    "DevOps & Cloud",
    "Tools",
]

# Catalog of known technologies: key -> (display_name, category, icon_url)
CATALOG: dict[str, tuple[str, str, str]] = {
    # ── Programming Languages ────────────────────────────────────────────────
    "TypeScript": ("TypeScript", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/typescript/typescript-original.svg"),
    "JavaScript": ("JavaScript", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/javascript/javascript-original.svg"),
    "Python": ("Python", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/python/python-original.svg"),
    "Rust": ("Rust", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/rust/rust-original.svg"),
    "Go": ("Go", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/go/go-original.svg"),
    "Java": ("Java", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/java/java-original.svg"),
    "C++": ("C++", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/cplusplus/cplusplus-original.svg"),
    "C": ("C", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/c/c-original.svg"),
    "C#": ("C#", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/csharp/csharp-original.svg"),
    "PHP": ("PHP", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/php/php-original.svg"),
    "Ruby": ("Ruby", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/ruby/ruby-original.svg"),
    "Swift": ("Swift", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/swift/swift-original.svg"),
    "Kotlin": ("Kotlin", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/kotlin/kotlin-original.svg"),
    "Dart": ("Dart", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/dart/dart-original.svg"),
    "Shell": ("Bash", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/bash/bash-original.svg"),
    "Solidity": ("Solidity", "Programming Languages", "https://raw.githubusercontent.com/devicons/devicon/master/icons/solidity/solidity-original.svg"),

    # ── Frontend ─────────────────────────────────────────────────────────────
    "React": ("React", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/react/react-original.svg"),
    "Next.js": ("Next.js", "Frontend", "https://cdn.worldvectorlogo.com/logos/nextjs-2.svg"),
    "Vue.js": ("Vue.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/vuejs/vuejs-original.svg"),
    "Svelte": ("Svelte", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/svelte/svelte-original.svg"),
    "Angular": ("Angular", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/angularjs/angularjs-original.svg"),
    "Astro": ("Astro", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/astro/astro-original.svg"),
    "HTML": ("HTML5", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/html5/html5-original.svg"),
    "CSS": ("CSS3", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/css3/css3-original.svg"),
    "Tailwind CSS": ("Tailwind CSS", "Frontend", "https://www.vectorlogo.zone/logos/tailwindcss/tailwindcss-icon.svg"),
    "Bootstrap": ("Bootstrap", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/bootstrap/bootstrap-plain.svg"),
    "Framer Motion": ("Framer Motion", "Frontend", "https://cdn.worldvectorlogo.com/logos/framer-motion.svg"),
    "Three.js": ("Three.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/threejs/threejs-original.svg"),
    "D3.js": ("D3.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/d3js/d3js-original.svg"),
    "Chart.js": ("Chart.js", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/chartjs/chartjs-original.svg"),
    "Flutter": ("Flutter", "Frontend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/flutter/flutter-original.svg"),

    # ── Backend ──────────────────────────────────────────────────────────────
    "Node.js": ("Node.js", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/nodejs/nodejs-original.svg"),
    "Express.js": ("Express.js", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/express/express-original.svg"),
    "FastAPI": ("FastAPI", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/fastapi/fastapi-original.svg"),
    "Django": ("Django", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/django/django-plain.svg"),
    "Flask": ("Flask", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/flask/flask-original.svg"),
    "NestJS": ("NestJS", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/nestjs/nestjs-original.svg"),
    "GraphQL": ("GraphQL", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/graphql/graphql-plain.svg"),
    "Solana": ("Solana", "Backend", "https://cdn.simpleicons.org/solana/9945FF"),
    "Spring": ("Spring", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/spring/spring-original.svg"),
    "Laravel": ("Laravel", "Backend", "https://raw.githubusercontent.com/devicons/devicon/master/icons/laravel/laravel-original.svg"),

    # ── Database ─────────────────────────────────────────────────────────────
    "PostgreSQL": ("PostgreSQL", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/postgresql/postgresql-original.svg"),
    "MySQL": ("MySQL", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/mysql/mysql-original.svg"),
    "MongoDB": ("MongoDB", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/mongodb/mongodb-original.svg"),
    "Redis": ("Redis", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/redis/redis-original.svg"),
    "SQLite": ("SQLite", "Database", "https://www.vectorlogo.zone/logos/sqlite/sqlite-icon.svg"),
    "Supabase": ("Supabase", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/supabase/supabase-original.svg"),
    "Firebase": ("Firebase", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/firebase/firebase-original.svg"),
    "Prisma": ("Prisma", "Database", "https://raw.githubusercontent.com/devicons/devicon/master/icons/prisma/prisma-original.svg"),

    # ── DevOps & Cloud ───────────────────────────────────────────────────────
    "Docker": ("Docker", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/docker/docker-original.svg"),
    "Nginx": ("Nginx", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/nginx/nginx-original.svg"),
    "Vercel": ("Vercel", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/vercel/vercel-original.svg"),
    "GitHub Actions": ("GitHub Actions", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/githubactions/githubactions-original.svg"),
    "Kubernetes": ("Kubernetes", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/kubernetes/kubernetes-icon.svg"),
    "AWS": ("AWS", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/amazon_aws/amazon_aws-icon.svg"),
    "Google Cloud": ("Google Cloud", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/google_cloud/google_cloud-icon.svg"),
    "Azure": ("Azure", "DevOps & Cloud", "https://www.vectorlogo.zone/logos/microsoft_azure/microsoft_azure-icon.svg"),
    "Terraform": ("Terraform", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/terraform/terraform-original.svg"),
    "Netlify": ("Netlify", "DevOps & Cloud", "https://raw.githubusercontent.com/devicons/devicon/master/icons/netlify/netlify-original.svg"),

    # ── Tools ────────────────────────────────────────────────────────────────
    "Git": ("Git", "Tools", "https://www.vectorlogo.zone/logos/git-scm/git-scm-icon.svg"),
    "Vite": ("Vite", "Tools", "https://www.vectorlogo.zone/logos/vitejsdev/vitejsdev-icon.svg"),
    "Playwright": ("Playwright", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/playwright/playwright-original.svg"),
    "Vitest": ("Vitest", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/vitest/vitest-original.svg"),
    "Jest": ("Jest", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/jest/jest-plain.svg"),
    "ESLint": ("ESLint", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/eslint/eslint-original.svg"),
    "pnpm": ("pnpm", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/pnpm/pnpm-original.svg"),
    "Swagger": ("Swagger", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/swagger/swagger-original.svg"),
    "Webpack": ("Webpack", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/webpack/webpack-original.svg"),
    "Pytest": ("Pytest", "Tools", "https://raw.githubusercontent.com/devicons/devicon/master/icons/pytest/pytest-original.svg"),
    "Figma": ("Figma", "Tools", "https://www.vectorlogo.zone/logos/figma/figma-icon.svg"),
    "VS Code": ("VS Code", "Tools", "https://www.vectorlogo.zone/logos/visualstudio_code/visualstudio_code-icon.svg"),
    "Postman": ("Postman", "Tools", "https://www.vectorlogo.zone/logos/getpostman/getpostman-icon.svg"),
}

# Language aliases from GitHub /languages API -> catalog key
LANGUAGE_ALIASES: dict[str, str] = {
    "HTML": "HTML",
    "CSS": "CSS",
    "SCSS": "CSS",
    "PLpgSQL": "PostgreSQL",
    "SQL": "PostgreSQL",
    "Dockerfile": "Docker",
    "Jupyter Notebook": "Python",
}

# Language classification fallback for brand-new languages not in CATALOG
FRONTEND_LANGUAGES = {"HTML", "CSS", "SCSS", "Sass", "Less", "Vue", "Svelte", "Astro", "QML"}
DATABASE_LANGUAGES = {"SQL", "PLpgSQL", "TSQL", "PLSQL", "Cypher", "Prisma"}
DEVOPS_LANGUAGES = {"Dockerfile", "HCL", "Nix", "Bicep", "Makefile"}

# NPM package -> catalog key(s)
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

# Python package -> catalog key(s)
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
    req.add_header("User-Agent", "ZelalemAzmera-Readme-AutoStack/1.0")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def url_ok(url: str) -> bool:
    req = urllib.request.Request(url, method="HEAD")
    req.add_header("User-Agent", "ZelalemAzmera-Readme-AutoStack/1.0")
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            return 200 <= resp.status < 400
    except Exception:
        return False


def resolve_unknown_language(lang: str) -> tuple[str, str, str]:
    """Classify and find an icon for any brand-new GitHub language automatically."""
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
            return (lang, category, candidate)

    label = urllib.parse.quote(lang)
    fallback = f"https://img.shields.io/badge/{label}-111827?style=for-the-badge"
    return (lang, category, fallback)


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


def scan_repositories(
    username: str,
    token: str | None,
    config: dict[str, Any],
) -> tuple[dict[str, dict[str, int]], dict[str, tuple[str, str, str]]]:
    """Returns (category -> {tech_key: weight}, dynamic_catalog_entries)."""
    include_forks = bool(config.get("include_forks", False))
    ignore_repos = set(config.get("ignore_repos", []))
    ignore_items = set(config.get("ignore_items", []))

    repos = fetch_repos(username, token, include_forks, ignore_repos)
    detected: dict[str, dict[str, int]] = {c: {} for c in CATEGORIES}
    dynamic_catalog: dict[str, tuple[str, str, str]] = {}

    def add_item(key: str, weight: int = 1) -> None:
        if key in ignore_items:
            return
        if key in CATALOG:
            _, cat, _ = CATALOG[key]
        else:
            if key not in dynamic_catalog:
                dynamic_catalog[key] = resolve_unknown_language(key)
            _, cat, _ = dynamic_catalog[key]
        detected[cat][key] = detected[cat].get(key, 0) + weight

    # Git is always used across GitHub repositories
    if repos:
        add_item("Git", len(repos))

    for repo in repos:
        name = repo["name"]
        owner = repo["owner"]["login"]

        # 1. Programming languages from GitHub API
        try:
            langs = github_get(f"https://api.github.com/repos/{owner}/{name}/languages", token)
            for lang_name, byte_count in langs.items():
                mapped = LANGUAGE_ALIASES.get(lang_name, lang_name)
                # Give language a clear rank based on repo usage + byte presence
                add_item(mapped, max(1, int(byte_count // 1000) + 10))
        except Exception:
            pass

        # 2. Full file tree scan (single API call per repo)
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

        if not paths:
            continue

        # Path-level detections
        has_docker = any(re.search(r"(^|/)(Dockerfile.*|docker-compose.*\.ya?ml)$", p) for p in paths)
        has_nginx = any(p.endswith("nginx.conf") for p in paths)
        has_vercel = any(p.endswith("vercel.json") for p in paths)
        has_gh_actions = any(p.startswith(".github/workflows/") for p in paths)
        has_pnpm = any(p.endswith("pnpm-lock.yaml") or p.endswith("pnpm-workspace.yaml") for p in paths)
        has_prisma = any(p.endswith("schema.prisma") for p in paths)
        has_playwright = any(re.search(r"playwright\.config\.", p) for p in paths)
        has_vitest = any(re.search(r"vitest\.config\.", p) for p in paths)
        has_vite = any(re.search(r"vite\.config\.", p) for p in paths)
        has_tailwind = any(re.search(r"tailwind\.config\.", p) for p in paths)
        has_next = any(re.search(r"next\.config\.", p) for p in paths)
        has_openapi = any(re.search(r"(^|/)openapi\.ya?ml$", p) for p in paths)

        if has_docker:
            add_item("Docker", 20)
        if has_nginx:
            add_item("Nginx", 15)
        if has_vercel:
            add_item("Vercel", 15)
        if has_gh_actions:
            add_item("GitHub Actions", 15)
        if has_pnpm:
            add_item("pnpm", 15)
        if has_prisma:
            add_item("Prisma", 15)
        if has_playwright:
            add_item("Playwright", 15)
        if has_vitest:
            add_item("Vitest", 15)
        if has_vite:
            add_item("Vite", 15)
        if has_tailwind:
            add_item("Tailwind CSS", 15)
        if has_next:
            add_item("Next.js", 15)
        if has_openapi:
            add_item("Swagger", 12)

        # Manifest file inspection
        pkg_files = [p for p in paths if p == "package.json" or p.endswith("/package.json")]
        for pkg_path in pkg_files[:8]:
            if "/.agents/" in pkg_path:
                continue
            try:
                raw = fetch_file_text(owner, name, pkg_path, token)
                pkg_json = json.loads(raw)
                add_item("Node.js", 10)
                all_deps = {}
                all_deps.update(pkg_json.get("dependencies", {}) or {})
                all_deps.update(pkg_json.get("devDependencies", {}) or {})
                for dep in all_deps:
                    for key in NPM_PACKAGES.get(dep, []):
                        add_item(key, 15)
            except Exception:
                pass

        req_files = [p for p in paths if p == "requirements.txt" or p.endswith("/requirements.txt")]
        for req_path in req_files[:5]:
            try:
                raw = fetch_file_text(owner, name, req_path, token)
                for pkg in parse_requirements_names(raw):
                    for key in PY_PACKAGES.get(pkg, []):
                        add_item(key, 15)
            except Exception:
                pass

        pyproject_files = [p for p in paths if p == "pyproject.toml" or p.endswith("/pyproject.toml")]
        for pp_path in pyproject_files[:3]:
            try:
                raw = fetch_file_text(owner, name, pp_path, token).lower()
                for pkg, keys in PY_PACKAGES.items():
                    if re.search(rf'["\']{re.escape(pkg)}(?:\[|[<>=!~"\'])', raw):
                        for key in keys:
                            add_item(key, 15)
            except Exception:
                pass

        compose_files = [p for p in paths if re.search(r"(^|/)docker-compose.*\.ya?ml$", p)]
        for dc_path in compose_files[:3]:
            try:
                raw = fetch_file_text(owner, name, dc_path, token).lower()
                if "postgres" in raw:
                    add_item("PostgreSQL", 15)
                if "redis" in raw:
                    add_item("Redis", 15)
                if "mongo" in raw:
                    add_item("MongoDB", 15)
                if "mysql" in raw:
                    add_item("MySQL", 15)
                if "nginx" in raw:
                    add_item("Nginx", 15)
            except Exception:
                pass

        prisma_files = [p for p in paths if p.endswith("schema.prisma")]
        for pr_path in prisma_files[:2]:
            try:
                raw = fetch_file_text(owner, name, pr_path, token).lower()
                if 'provider = "postgresql"' in raw:
                    add_item("PostgreSQL", 15)
                elif 'provider = "mysql"' in raw:
                    add_item("MySQL", 15)
                elif 'provider = "sqlite"' in raw:
                    add_item("SQLite", 15)
                elif 'provider = "mongodb"' in raw:
                    add_item("MongoDB", 15)
            except Exception:
                pass

        cargo_files = [p for p in paths if p == "Cargo.toml" or p.endswith("/Cargo.toml")]
        for cg_path in cargo_files[:3]:
            try:
                raw = fetch_file_text(owner, name, cg_path, token).lower()
                if "anchor-lang" in raw or "solana" in raw:
                    add_item("Solana", 15)
            except Exception:
                pass

    # Merge any user-pinned items from stack-config.json
    pinned = config.get("pinned", {})
    for cat, items in pinned.items():
        if cat in detected and isinstance(items, list):
            for key in items:
                if key in CATALOG and key not in ignore_items:
                    detected[cat][key] = detected[cat].get(key, 0) + 1

    return detected, dynamic_catalog


def render_section(
    detected: dict[str, dict[str, int]],
    dynamic_catalog: dict[str, tuple[str, str, str]],
) -> str:
    lines: list[str] = [START_MARKER, "## 🛠️ Languages & Tools", ""]
    for cat in CATEGORIES:
        items = detected.get(cat, {})
        if not items:
            continue
        ordered = sorted(items.items(), key=lambda kv: (-kv[1], kv[0].lower()))
        imgs: list[str] = []
        for key, _ in ordered:
            display, _, icon_url = CATALOG.get(key) or dynamic_catalog[key]
            if "img.shields.io" in icon_url:
                imgs.append(f'<img src="{icon_url}" alt="{display}" height="32" style="margin: 4px;" />')
            else:
                imgs.append(f'<img src="{icon_url}" alt="{display}" width="48" height="48" style="margin: 4px;" />')
        lines.append(f"> ## {cat}")
        lines.append(f'<p align="center">{" ".join(imgs)}</p>')
        lines.append("")

    lines.append(END_MARKER)
    return "\n".join(lines)


def update_readme_file(section_md: str) -> bool:
    original = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    if not pattern.search(original):
        raise RuntimeError(f"Could not find {START_MARKER} ... {END_MARKER} in README.md")
    updated = pattern.sub(section_md, original, count=1)
    if updated == original:
        return False
    README_PATH.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    username = config.get("username", "ZelalemAzmera")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or None

    detected, dynamic_catalog = scan_repositories(username, token, config)
    section_md = render_section(detected, dynamic_catalog)
    changed = update_readme_file(section_md)

    print("Detected stack summary:")
    for cat in CATEGORIES:
        keys = [k for k, _ in sorted(detected[cat].items(), key=lambda kv: (-kv[1], kv[0].lower()))]
        print(f"  {cat}: {', '.join(keys) if keys else '(none)'}")
    print(f"README updated: {changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
