#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3, ID3NoHeaderError

KEYS = ("title", "artist", "album", "date", "tracknumber", "genre")

def _ensure_id3(p: Path) -> EasyID3:
    try:
        return EasyID3(p)
    except Exception:
        try:
            ID3(p)
        except ID3NoHeaderError:
            ID3().save(p)
        return EasyID3(p)

def _iter_mp3(target: Path):
    target = target.expanduser().resolve(strict=False)
    if target.is_dir():
        for f in sorted(target.rglob("*.mp3")):
            if f.is_file() and not f.is_symlink():
                yield f
    elif target.is_file() and target.suffix.lower() == ".mp3" and not target.is_symlink():
        yield target

def bulk(target: Path, key: str, value: str | None) -> int:
    key = key.lower()
    if key not in KEYS:
        print(f"Unsupported key '{key}'. Use: {', '.join(KEYS)}")
        return 0

    changed = 0
    for f in _iter_mp3(target):
        tags = _ensure_id3(f)
        if value is None:
            tags.pop(key, None)
        else:
            tags[key] = [value]
        tags.save()
        changed += 1
        print(f"Updated: {f.name}")

    print(f"\nDone. Files updated: {changed}")
    return changed

def interactive(target: Path) -> None:
    for f in _iter_mp3(target):
        if input(f"\nEdit {f.name}? (y/N): ").strip().lower() != "y":
            continue
        tags = _ensure_id3(f)
        print(f"\n{f.name}")
        for k in KEYS:
            cur = ", ".join(tags.get(k, [""]))
            new = input(f"{k} [{cur}]: ").strip()
            if not new:
                continue
            if new == "-":
                tags.pop(k, None)
            else:
                tags[k] = [new]
        tags.save()
    print("\nInteractive pass complete.")

def _prompt_target() -> Path:
    while True:
        raw = input("Enter MP3 file or folder path: ").strip().strip('"')
        if raw:
            return Path(raw)
        print("No path provided. Try again.")

def _prompt_key() -> str:
    while True:
        key = input(f"Key ({', '.join(KEYS)}): ").strip().lower()
        if key in KEYS:
            return key
        print("Invalid key. Try again.")

def _prompt_bulk() -> tuple[str, str | None]:
    print("\nBulk edit mode")
    key = _prompt_key()
    while True:
        action = input("Set or clear? [s/c]: ").strip().lower()
        if action == "c":
            return key, None
        if action == "s":
            value = input("Value (applied to ALL files): ").strip()
            return key, value
        print("Invalid choice. Enter 's' or 'c'.")

def _is_dir(p: Path) -> bool:
    try:
        return p.expanduser().is_dir()
    except OSError:
        return False

def main():
    ap = argparse.ArgumentParser(prog="mtag.py")
    ap.add_argument("target", nargs="?", type=Path,
                    help="MP3 file or folder (optional; will prompt if omitted)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"),
                   help="Bulk set tag then return to menu")
    g.add_argument("--clear", metavar="KEY",
                   help="Bulk clear tag then return to menu")
    args = ap.parse_args()

    target = args.target or _prompt_target()

    if args.set:
        bulk(target, args.set[0], args.set[1])
    elif args.clear:
        bulk(target, args.clear, None)

    while True:
        print("\n=== AUDITAG MAIN MENU ===")
        print(f"Target: {target}")
        print("1) Interactive edit (per file)")
        print("2) Bulk edit (set/clear one tag)")
        print("3) Change target path")
        print("4) Quit")

        choice = input("> ").strip()

        if choice == "1":
            interactive(target)

        elif choice == "2":
            if _is_dir(target):
                if input("Folder detected. Bulk edit this folder? (y/N): ").strip().lower() != "y":
                    continue
            key, value = _prompt_bulk()
            bulk(target, key, value)

        elif choice == "3":
            target = _prompt_target()

        elif choice == "4":
            break

        else:
            print("Invalid option. Choose 1–4.")

if __name__ == "__main__":
    main()
