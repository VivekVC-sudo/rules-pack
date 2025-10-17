#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
newproj.py - Cross-platform project bootstrapper for Quant Rails

Usage:
    python newproj.py <project-name>

Example:
    python newproj.py my-quant-strategy

Requirements:
    - Python 3.10+
    - git
    - gh (GitHub CLI)
    - uv (Python package manager)
"""

import sys
import subprocess
import shutil
from pathlib import Path
from typing import Optional
import io

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


class Color:
    """ANSI color codes for terminal output"""
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def run(cmd: str, cwd: Optional[Path] = None, check: bool = True) -> subprocess.CompletedProcess:
    """Run shell command and return result"""
    print(f"{Color.BLUE}▶ {cmd}{Color.RESET}")
    result = subprocess.run(
        cmd,
        shell=True,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,  # We'll handle errors manually
    )

    if check and result.returncode != 0:
        print(f"{Color.RED}✗ Command failed:{Color.RESET}")
        print(f"  stdout: {result.stdout}")
        print(f"  stderr: {result.stderr}")
        sys.exit(1)

    return result


def check_dependencies():
    """Verify required tools are installed"""
    required = {
        "git": "git --version",
        "gh": "gh --version",
        "uv": "uv --version",
    }

    print(f"{Color.BOLD}Checking dependencies...{Color.RESET}")

    for tool, cmd in required.items():
        result = run(cmd, check=False)
        if result.returncode != 0:
            print(f"{Color.RED}✗ {tool} not found{Color.RESET}")
            print(f"  Install: https://github.com/{'cli/cli' if tool == 'gh' else 'astral-sh/uv'}")
            sys.exit(1)
        print(f"{Color.GREEN}✓ {tool} found{Color.RESET}")


def get_github_user() -> str:
    """Get GitHub username from git config"""
    result = run("git config --get github.user", check=False)

    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()

    # Fallback: parse from git remote
    result = run("git config --get remote.origin.url", check=False)
    if result.returncode == 0:
        url = result.stdout.strip()
        # Extract user from git@github.com:USER/repo.git or https://github.com/USER/repo
        if "github.com" in url:
            parts = url.split("github.com")[1].strip(":/").split("/")
            if parts:
                return parts[0]

    # Last resort: ask user
    user = input(f"{Color.YELLOW}GitHub username not found. Enter manually: {Color.RESET}")
    return user.strip()


def create_project(name: str, user: str):
    """Create new project from template"""
    template = f"{user}/cursor-quant-template"

    print(f"\n{Color.BOLD}Creating project: {name}{Color.RESET}")
    print(f"  Template: {template}")
    print(f"  User: {user}\n")

    # 1. Create repo from template and clone it
    print(f"{Color.BOLD}[1/6] Creating GitHub repo and cloning...{Color.RESET}")
    run(f'gh repo create {name} --template {template} --private --clone')

    proj_dir = Path.cwd() / name

    if not proj_dir.exists():
        print(f"{Color.RED}✗ Clone failed: {proj_dir} not found{Color.RESET}")
        sys.exit(1)

    # 2. Add rules-pack as submodule
    print(f"\n{Color.BOLD}[2/7] Adding rules-pack submodule...{Color.RESET}")
    run(
        f'git submodule add https://github.com/{user}/rules-pack .cursor/rules-pack',
        cwd=proj_dir
    )

    # Create symlink to rules (cross-platform)
    rules_link = proj_dir / ".cursor" / "rules"
    rules_target = proj_dir / ".cursor" / "rules-pack" / "cursor" / "rules"

    if rules_link.exists():
        print(f"{Color.YELLOW}⚠ .cursor/rules already exists, skipping symlink{Color.RESET}")
    else:
        # On Windows, use junction; on Unix, use symlink
        if sys.platform == "win32":
            run(f'mklink /J "{rules_link}" "{rules_target}"')
        else:
            rules_link.symlink_to(rules_target, target_is_directory=True)
        print(f"{Color.GREEN}✓ Created symlink: .cursor/rules → rules-pack/cursor/rules{Color.RESET}")

    # 3. Set up Claude workflow instructions
    print(f"\n{Color.BOLD}[3/7] Setting up Claude workflow...{Color.RESET}")
    claude_dir = proj_dir / ".claude"
    claude_dir.mkdir(exist_ok=True)

    # Copy CLAUDE_PROJECT_INSTRUCTIONS.md to .claude/CLAUDE.md
    instructions_source = proj_dir / ".cursor" / "rules-pack" / "docs" / "CLAUDE_PROJECT_INSTRUCTIONS.md"
    instructions_dest = claude_dir / "CLAUDE.md"

    if instructions_source.exists():
        shutil.copy(instructions_source, instructions_dest)
        print(f"{Color.GREEN}✓ Created .claude/CLAUDE.md with workflow instructions{Color.RESET}")
    else:
        print(f"{Color.YELLOW}⚠ Could not find CLAUDE_PROJECT_INSTRUCTIONS.md, skipping{Color.RESET}")

    # 4. Initialize Python environment
    print(f"\n{Color.BOLD}[4/7] Setting up Python environment...{Color.RESET}")
    run('uv sync --all-extras --dev', cwd=proj_dir)

    # 5. Install pre-commit hooks
    print(f"\n{Color.BOLD}[5/7] Installing pre-commit hooks...{Color.RESET}")
    run('uv run pre-commit install', cwd=proj_dir)

    # 6. Initial commit
    print(f"\n{Color.BOLD}[6/7] Creating initial commit...{Color.RESET}")
    run('git add .', cwd=proj_dir)
    run('git commit -m "chore: bootstrap project from template"', cwd=proj_dir)

    # 7. Push to remote
    print(f"\n{Color.BOLD}[7/7] Pushing to GitHub...{Color.RESET}")
    # Get the current branch name
    result = run('git branch --show-current', cwd=proj_dir, check=False)
    branch = result.stdout.strip() or 'master'
    run(f'git push -u origin {branch}', cwd=proj_dir)

    # Success message
    print(f"\n{Color.GREEN}{Color.BOLD}✓ Project created successfully!{Color.RESET}\n")
    print(f"  Location: {proj_dir.absolute()}")
    print(f"  GitHub: https://github.com/{user}/{name}")
    print(f"\n{Color.BOLD}Next steps:{Color.RESET}")
    print(f"  1. cd {name}")
    print(f"  2. Open in Cursor: cursor .")
    print(f"  3. Start building: 'Add FEI data loader'\n")


def main():
    if len(sys.argv) != 2:
        print(f"{Color.RED}Usage: python newproj.py <project-name>{Color.RESET}")
        sys.exit(1)

    project_name = sys.argv[1]

    # Validate project name
    if not project_name.replace("-", "").replace("_", "").isalnum():
        print(f"{Color.RED}✗ Invalid project name: {project_name}{Color.RESET}")
        print(f"  Use only letters, numbers, hyphens, and underscores")
        sys.exit(1)

    print(f"{Color.BOLD}{'='*60}{Color.RESET}")
    print(f"{Color.BOLD}  Quant Rails Project Bootstrapper{Color.RESET}")
    print(f"{Color.BOLD}{'='*60}{Color.RESET}\n")

    check_dependencies()
    user = get_github_user()
    create_project(project_name, user)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Color.YELLOW}⚠ Interrupted by user{Color.RESET}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Color.RED}✗ Unexpected error: {e}{Color.RESET}")
        sys.exit(1)
