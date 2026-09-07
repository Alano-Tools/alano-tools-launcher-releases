#!/usr/bin/env python3
# ==============================================================================
# Alano Tools Ecosystem — Build Tagging & Version Tracker Automation
# ==============================================================================
# Este script automatiza o padrão de engenharia da indústria para builds contínuas:
# 1. Consulta o mono-counter global unificado de tags (bXXXX) no GitHub.
# 2. Prepara as pastas locais de compilação em releases/<platform>/bXXXX/.
# 3. Gera e embute version.json com rastreabilidade forense (build_id, commit SHA).
# 4. Cria e envia tags para o GitHub anexando o artefato compilado.
# 5. Instala hooks de proteção pré-commit contra binários acidentais.
# ==============================================================================

import argparse
import datetime
import hashlib
import json
import os
import platform as sys_platform
import re
import shutil
import subprocess
import sys

def log(msg, level="INFO"):
    icons = {"INFO": "*", "SUCCESS": "+", "WARN": "!", "ERROR": "x", "STEP": ">"}
    prefix = icons.get(level, "*")
    print(f"[{prefix}] {msg}")

def get_repo_root():
    """Retorna a raiz do repositório Git onde o script está sendo executado."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, check=True
        )
        return proc.stdout.strip()
    except subprocess.CalledProcessError:
        return os.getcwd()

def get_short_commit():
    """Retorna o hash SHA curto do commit atual."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True
        )
        return proc.stdout.strip()
    except Exception:
        return "unknown"

def detect_platform_and_arch():
    """Detecta a plataforma canônica e arquitetura de execução."""
    if sys.platform == "darwin":
        plat = "macos"
        arch = "arm64" if sys_platform.machine() == "arm64" else "x64"
    elif sys.platform == "win32":
        plat = "windows"
        arch = "x64"
    else:
        plat = sys.platform
        arch = sys_platform.machine().lower()
    return plat, arch

def detect_product_name(repo_root):
    """Infere o nome/slug do produto baseado no diretório ou manifest.json."""
    base = os.path.basename(repo_root)
    if "plugin" in base or "link" in base:
        return "alano-link"
    if "launcher" in base:
        return "alano-tools-launcher"
    if "admin" in base:
        return "alano-tools-admin"
    if "dashboard" in base or "web" in base:
        return "alano-tools-web-dashboard"

    manifest_candidates = [
        os.path.join(repo_root, "manifest.json"),
        os.path.join(repo_root, "package.json"),
        os.path.join(repo_root, "src-tauri", "tauri.conf.json"),
    ]
    for mf in manifest_candidates:
        if os.path.isfile(mf):
            try:
                with open(mf, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    name = data.get("product_id") or data.get("name")
                    if name:
                        return name.lower().replace("_", "-")
            except Exception:
                pass

    return base

def fetch_and_get_all_build_tags():
    """Faz fetch das tags remotas e retorna lista de tags ordenadas no padrão bXXXX."""
    try:
        subprocess.run(["git", "fetch", "--tags", "origin"], capture_output=True, text=True, timeout=10)
    except Exception:
        pass

    try:
        proc = subprocess.run(["git", "tag", "-l", "b*"], capture_output=True, text=True, check=True)
        tags = proc.stdout.strip().splitlines()
    except Exception:
        tags = []

    valid_builds = []
    pattern = re.compile(r"^b(\d+)$")
    for t in tags:
        m = pattern.match(t.strip())
        if m:
            valid_builds.append(int(m.group(1)))

    valid_builds.sort()
    return valid_builds

def get_next_build_tag():
    """Calcula o próximo build tag no padrão unificado (mono-counter)."""
    builds = fetch_and_get_all_build_tags()
    if not builds:
        return "b0001"
    next_num = builds[-1] + 1
    return f"b{next_num:04d}"

def compute_sha256(file_path):
    """Calcula o hash SHA-256 de um arquivo."""
    sha = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha.update(chunk)
    return sha.hexdigest()

def cmd_next():
    """Exibe o próximo build tag."""
    tag = get_next_build_tag()
    print(tag)
    return tag

def cmd_prepare(tag=None):
    """Prepara a pasta local de compilação e gera o version.json rastreável."""
    repo_root = get_repo_root()
    plat, arch = detect_platform_and_arch()
    product = detect_product_name(repo_root)

    if not tag or tag == "auto":
        tag = get_next_build_tag()

    build_dir = os.path.join(repo_root, "releases", plat, tag)
    os.makedirs(build_dir, exist_ok=True)

    short_commit = get_short_commit()
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    version_info = {
        "product": product,
        "build": tag,
        "commit": short_commit,
        "platform": plat,
        "arch": arch,
        "built_at": now_utc
    }

    version_file = os.path.join(build_dir, "version.json")
    with open(version_file, "w", encoding="utf-8") as f:
        json.dump(version_info, f, indent=2, ensure_ascii=False)

    log(f"Build Tag : {tag}", "SUCCESS")
    log(f"Produto   : {product}")
    log(f"Plataforma: {plat} ({arch})")
    log(f"Commit    : {short_commit}")
    log(f"Diretório : {build_dir}")
    log(f"Manifesto : {version_file}")

    return build_dir, version_info

def cmd_publish(tag, archive_file, description):
    """Gera tag no Git, faz push para o GitHub e anexa o pacote via gh release se disponível."""
    if not os.path.isfile(archive_file):
        log(f"Arquivo de pacote não encontrado: {archive_file}", "ERROR")
        sys.exit(1)

    repo_root = get_repo_root()
    plat, arch = detect_platform_and_arch()
    product = detect_product_name(repo_root)
    file_size = os.path.getsize(archive_file)
    file_sha = compute_sha256(archive_file)
    short_commit = get_short_commit()
    base_name = os.path.basename(archive_file)

    log(f"Publicando Build Tag '{tag}' para '{product}' [{plat} {arch}]...", "STEP")
    log(f"Arquivo : {base_name} ({file_size:,} bytes)")
    log(f"SHA-256 : {file_sha}")
    log(f"Commit  : {short_commit}")

    # 1. Criação e push da Git Tag
    tag_msg = f"{tag}: {description}"
    try:
        subprocess.run(["git", "tag", "-a", tag, "-m", tag_msg], cwd=repo_root, check=True)
        log(f"Tag Git '{tag}' criada com sucesso.", "SUCCESS")
    except subprocess.CalledProcessError as e:
        log(f"Aviso: Tag '{tag}' já existia localmente ou falhou ao criar: {e}", "WARN")

    try:
        subprocess.run(["git", "push", "origin", tag], cwd=repo_root, check=True)
        log(f"Tag Git '{tag}' enviada para o repositório remoto (origin).", "SUCCESS")
    except subprocess.CalledProcessError as e:
        log(f"Erro ao enviar tag para o origin: {e}", "ERROR")
        sys.exit(1)

    # 2. Criação do GitHub Release (Pre-release de Build Tag) via gh CLI
    release_notes = f"""## Build {tag} — {product} [{plat.upper()} {arch.upper()}]

{description}

---
### 📦 Metadados de Rastreabilidade Forense:
- **Build ID**: `{tag}`
- **Plataforma**: `{plat}`
- **Arquitetura**: `{arch}`
- **Commit Hash**: `{short_commit}`
- **Arquivo**: `{base_name}`
- **Tamanho**: `{file_size:,} bytes`
- **SHA-256**: `{file_sha}`
"""

    if shutil.which("gh"):
        log("Criando pre-release no GitHub via 'gh CLI'...", "STEP")
        gh_cmd = [
            "gh", "release", "create", tag, archive_file,
            "--prerelease",
            "--title", f"{product} {tag} [{plat.upper()} {arch.upper()}]",
            "--notes", release_notes
        ]
        try:
            subprocess.run(gh_cmd, cwd=repo_root, check=True)
            log(f"Pre-release com asset anexado publicada com sucesso no GitHub!", "SUCCESS")
        except subprocess.CalledProcessError as e:
            log(f"Aviso: Não foi possível anexar o asset via gh release: {e}", "WARN")
    else:
        log("Aviso: 'gh CLI' não encontrado no PATH. A tag Git foi enviada ao GitHub com sucesso.", "WARN")

    # 3. Sincronização automática com a tabela product_versions do Supabase (Canal Nightly)
    sync_build_to_supabase(product, tag, plat, description)

def sync_build_to_supabase(product, tag, plat, description):
    """Sincroniza automaticamente a nova build publicada com a tabela product_versions do Supabase."""
    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

    if not supabase_url or not supabase_key:
        repo_root = get_repo_root()
        candidates = [
            os.path.join(repo_root, ".env"),
            os.path.join(repo_root, "..", "alano-tools-database", ".env"),
            os.path.join(repo_root, "alano-tools-database", ".env"),
            os.path.join(repo_root, "..", "alano-tools-admin", ".env"),
            os.path.join(repo_root, "alano-tools-admin", ".env"),
        ]
        for c in candidates:
            if os.path.isfile(c):
                try:
                    with open(c, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith("#") and "=" in line:
                                k, v = line.split("=", 1)
                                k = k.strip()
                                v = v.strip().strip("'\"")
                                if k == "SUPABASE_URL" and not supabase_url:
                                    supabase_url = v
                                elif k == "SUPABASE_SERVICE_ROLE_KEY" and not supabase_key:
                                    supabase_key = v
                except Exception:
                    pass
            if supabase_url and supabase_key:
                break

    if not supabase_url or not supabase_key:
        log("Aviso: SUPABASE_URL ou SUPABASE_SERVICE_ROLE_KEY não encontrados. Sincronização com Supabase ignorada.", "WARN")
        return

    log(f"Sincronizando build '{tag}' [{plat}] com o Supabase DB (Canal Nightly)...", "STEP")
    payload = {
        "product_slug": product,
        "version": tag,
        "channel": "nightly",
        "platform": plat,
        "download_url": f"{supabase_url}/functions/v1/download-release?slug={product}&version={tag}&platform={plat}",
        "changelog": description,
        "is_mandatory": False,
        "is_active": True,
        "min_launcher_version": "1.0.0"
    }

    import urllib.request
    import urllib.error
    import ssl

    endpoint = f"{supabase_url}/rest/v1/product_versions"
    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data_bytes,
        headers={
            "apikey": supabase_key,
            "Authorization": f"Bearer {supabase_key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates"
        },
        method="POST"
    )

    try:
        try:
            ctx = ssl.create_default_context()
            resp = urllib.request.urlopen(req, context=ctx, timeout=10)
        except (ssl.SSLError, urllib.error.URLError):
            ctx = ssl._create_unverified_context()
            resp = urllib.request.urlopen(req, context=ctx, timeout=10)

        with resp:
            if resp.status in (200, 201, 204):
                log(f"Build '{tag}' registrada com sucesso no Supabase! (Canal: Nightly, Plataforma: {plat})", "SUCCESS")
            else:
                log(f"Aviso ao registrar no Supabase: HTTP {resp.status}", "WARN")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        log(f"Aviso ao registrar no Supabase: HTTP {e.code} - {body}", "WARN")
    except Exception as e:
        log(f"Aviso: Erro ao conectar com Supabase REST API: {e}", "WARN")



def cmd_install_hooks():
    """Instala o hook de segurança pré-commit de bloqueio de binários."""
    repo_root = get_repo_root()
    hooks_dir = os.path.join(repo_root, ".githooks")
    os.makedirs(hooks_dir, exist_ok=True)

    hook_content = """#!/bin/sh
# ==============================================================================
# Alano Tools — Pre-commit Hook de Bloqueio de Binários e Artefatos de Build
# ==============================================================================
# Diretriz Sagrada (AGENTS.md):
# Binários e pacotes compilados pertencem ao GitHub Releases ou Supabase Storage.
# O Git rastreia unicamente código-fonte, metadados, vetores e documentação.
# ==============================================================================

PROHIBITED_EXTENSIONS="zip|exe|msi|dmg|pkg|app|dll|dylib|so|ofx|aex|pdb|obj|recipe|tlog"

staged_files=$(git diff --cached --name-only | grep -E "\\.(${PROHIBITED_EXTENSIONS})$|\\/(node_modules|target)\\/")

if [ -n "$staged_files" ]; then
    echo "================================================================================"
    echo "⛔ BLOQUEIO DE SEGURANÇA: TENTATIVA DE COMMITAR BINÁRIOS / ARTEFATOS NO GIT!"
    echo "================================================================================"
    echo "Os seguintes arquivos proibidos foram encontrados na área de staging:"
    echo "$staged_files"
    echo ""
    echo "Binários compilados e arquivos compactados pertencem exclusivamente ao GitHub"
    echo "Releases ou Supabase Storage, nunca à árvore do Git."
    echo ""
    echo "Para corrigir:"
    echo "  git reset HEAD <arquivo>"
    echo "  git rm --cached <arquivo>"
    echo "================================================================================"
    exit 1
fi

exit 0
"""
    hook_path = os.path.join(hooks_dir, "pre-commit")
    with open(hook_path, "w", encoding="utf-8") as f:
        f.write(hook_content)

    if sys.platform != "win32":
        import stat
        os.chmod(hook_path, os.stat(hook_path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    try:
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=repo_root, check=True)
        log(f"Pre-commit hook instalado e ativado com sucesso em: {hook_path}", "SUCCESS")
    except Exception as e:
        log(f"Erro ao configurar core.hooksPath: {e}", "ERROR")

def main():
    parser = argparse.ArgumentParser(description="Automação de Build Tags e Rastreabilidade Alano Tools")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--next", action="store_true", help="Exibe o próximo build tag incremental (ex: b0001)")
    group.add_argument("--prepare", nargs="?", const="auto", help="Cria pasta de build e version.json para a tag informada (ou auto)")
    group.add_argument("--publish", action="store_true", help="Publica a build tag no GitHub com o asset anexado")
    group.add_argument("--install-hooks", action="store_true", help="Instala e configura o pre-commit hook de bloqueio de binários")

    parser.add_argument("--tag", help="Identificador da tag de build (ex: b0011)")
    parser.add_argument("--file", help="Caminho para o pacote ZIP a ser anexado na tag do GitHub")
    parser.add_argument("--desc", default="Build de desenvolvimento automatizada", help="Descrição curta de 1 linha sobre a compilação")

    args = parser.parse_args()

    if args.next:
        cmd_next()
    elif args.prepare:
        cmd_prepare(args.prepare)
    elif args.publish:
        if not args.tag:
            args.tag = get_next_build_tag()
        if not args.file:
            log("Flag --file é obrigatória para publicar a build tag.", "ERROR")
            sys.exit(1)
        cmd_publish(args.tag, args.file, args.desc)
    elif args.install_hooks:
        cmd_install_hooks()

if __name__ == "__main__":
    main()
