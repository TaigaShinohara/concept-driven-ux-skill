"""Install this release into local Agent Skills directories (Python 3.9+)."""

import argparse
import hashlib
import json
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "skills"
PREVIOUS = {
    "concept-driven-ux-improvement-skill": "3903ba85546eb87eca4a064a96e4d75f13fdb2ae6e7ae262ac2ef7346fc31931",
    "experience-balance-review-skill": "d7a934ed9691954de3bd9a9b4ab52489a1da766d08d95618359d2b98eefddfb8",
    "design-independent-review-skill": "56823b555631efc2718cc2cd72e8dd658d64ddcd1476b021838954ce27cc81b1",
}
V1 = {
    "concept-driven-ux-improvement-skill": "7c217e81cfc3524a48f6416545ee6fb6ff64b69d900be3e348a5f1442473022f",
    "experience-balance-review-skill": "d3b1d6f8d2e7feb38a500ad069f154ce1cfe39e070a06cddda6dbe83d7630e71",
    "design-independent-review-skill": "cd17aeb488eff820f79ba29eb627a8590284fb978353bb87933561bab9b593c1",
}
OLD_NAMES = ("concept-driven-ux", "experience-balance", "independent-review")
SHARED = (
    "shared",
    "codex",
    "cursor",
    "copilot",
    "vscode",
    "antigravity",
    "gemini",
    "devin",
    "windsurf",
    "opencode",
    "kilo",
    "roo",
)
ROOTS = {key: ".agents" for key in SHARED}
ROOTS.update(
    {
        "claude": ".claude",
        "cline": ".cline",
        "kiro": ".kiro",
        "cursor-cli": ".cursor",
        "antigravity-native": ".gemini/config",
    }
)


def snapshot(root):
    """Read only regular files. Never follow a link into another installation."""
    result = {}

    def visit(directory):
        for item in directory.iterdir():
            if item.name == ".DS_Store" and not item.is_symlink() and item.is_file():
                continue
            if item.is_symlink():
                raise ValueError(f"リンクを検出しました。配置を確認してください {item}")
            if item.is_dir():
                visit(item)
            elif item.is_file():
                result[item.relative_to(root).as_posix()] = item.read_bytes()
            else:
                raise ValueError(f"通常のファイルではありません {item}")

    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"実体のあるスキルフォルダが必要です {root}")
    visit(root)
    return result


def fingerprint(files):
    digest = hashlib.sha256()
    for name, data in sorted(files.items()):
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(data.replace(b"\r\n", b"\n")).digest())
    return digest.hexdigest()


def read_pack(source):
    expected = json.loads((source.parent / "pack.json").read_text(encoding="utf-8"))
    files = {name: snapshot(source / name) for name in PREVIOUS}
    if {name: fingerprint(data) for name, data in files.items()} != expected:
        raise ValueError("配布元が pack.json と一致しません。完全な配布版を確認してください。")
    return expected, files


def state(path, expected):
    if path.is_symlink():
        raise ValueError(f"リンクのため中止 {path}")
    if not path.exists():
        return None
    digest = fingerprint(snapshot(path))
    if digest not in (PREVIOUS[path.name], V1[path.name], expected[path.name]):
        raise ValueError(f"独自編集または未対応の版です。差分を確認してください {path}")
    return digest


def checked_folder(home, root):
    folder = home / root / "skills"
    parent = home
    for component in folder.relative_to(home).parts:
        parent /= component
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError(f"配置先のリンクまたはファイルを確認してください {parent}")
    return folder


def plan_install(home, editors, expected, consolidate):
    roots = {ROOTS[key] for key in editors if key != "all"}
    if "all" in editors:
        roots.update((".agents", ".claude", ".cline", ".kiro"))
    if consolidate and ".agents" not in roots:
        raise ValueError("Codex の統合には shared または codex を指定してください")
    # Treat discovery outside the explicit targets separately from content checks.
    duplicates = []
    if ".agents" in roots:
        for alias in ("cursor-cli", "antigravity-native"):
            extra = ROOTS[alias]
            if extra in roots:
                continue
            try:
                folder = checked_folder(home, extra)
                for name in expected:
                    path = folder / name
                    if path.is_symlink() or path.exists():
                        print(f"対象外（変更なし、更新には {alias} を指定）", path)
            except (OSError, ValueError) as error:
                print(f"対象外（未確認、変更なし） {error}")
        folder = checked_folder(home, ".codex")
        for name in expected:
            path = folder / name
            if path.is_symlink() or path.exists():
                duplicates.append(path)
        if duplicates and consolidate:
            roots.add(".codex")
    plan = []
    # Process Codex only after the shared copy has been verified.
    for root in sorted(roots, key=lambda key: (key == ".codex", key)):
        folder = checked_folder(home, root)
        print("指定先" if root != ".codex" else "統合元", folder)
        for old in OLD_NAMES:
            if (folder / old).exists():
                raise ValueError(f"旧名を検索先の外に退避してください {folder / old}")
        for name, want in expected.items():
            dest = folder / name
            current = state(dest, expected)
            if root == ".codex" and consolidate:
                if current is None:
                    continue
                action = "重複を退避"
            else:
                action = "新規" if current is None else "一致" if current == want else "更新"
            print(action, dest)
            if action != "一致":
                plan.append((dest, current, action))
    for path in duplicates:
        shared = home / ".agents" / "skills" / path.name
        print("重複" if shared.exists() else "配置すると重複", path, shared)
    if duplicates and not consolidate:
        print("変更を中止しました。共通版に統合する場合は --consolidate-codex を指定してください。")
        return None
    return plan


def apply(plan, expected, files):
    # Each rename stays on the same filesystem. On failure unwind in reverse order.
    with ExitStack() as staging, ExitStack() as undo:
        backups = {}
        for dest, previous, action in plan:
            parent = dest.parent.parent
            dest.parent.mkdir(parents=True, exist_ok=True)
            stage = None
            if action != "重複を退避":
                temp = staging.enter_context(tempfile.TemporaryDirectory(dir=parent))
                stage = Path(temp) / dest.name
                for name, content in files[dest.name].items():
                    path = stage / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(content)
                if fingerprint(snapshot(stage)) != expected[dest.name]:
                    raise ValueError(f"準備中に内容が変わりました {stage}")
            if state(dest, expected) != previous:
                raise ValueError(f"配置先が変更されました {dest}")
            if previous is not None:
                if parent not in backups:
                    backups[parent] = Path(tempfile.mkdtemp(prefix=".ux-pack-backup-", dir=parent))
                    print("退避先", backups[parent])
                backup = backups[parent] / dest.name
                dest.rename(backup)
                undo.callback(backup.rename, dest)
            if stage:
                stage.rename(dest)
                undo.callback(dest.rename, stage)
                if state(dest, expected) != expected[dest.name]:
                    raise ValueError(f"配置後の照合に失敗しました {dest}")
        undo.pop_all()


def main(argv=None, *, home=None, source=SOURCE):
    parser = argparse.ArgumentParser(description="UX の3スキルを個人用フォルダに配置します。")
    parser.add_argument("editors", nargs="+", choices=["all", *ROOTS])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="変更予定のみを表示")
    mode.add_argument("--check", action="store_true", help="配布版と照合")
    parser.add_argument(
        "--consolidate-codex", action="store_true", help="共通版を使い、重複する Codex 版を退避"
    )
    try:
        args = parser.parse_args(argv)
        expected, files = read_pack(source)
        plan = plan_install(home or Path.home(), args.editors, expected, args.consolidate_codex)
        if plan is None:
            return 1
        if args.check:
            return int(bool(plan))
        if plan and not args.dry_run:
            apply(plan, expected, files)
        return 0
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
