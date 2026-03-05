#!/usr/bin/env python
"""
organize_downloads.py

Windows용 다운로드 정리 스크립트.
Python 3.10+ / 표준 라이브러리만 사용.
"""

from __future__ import annotations

import argparse
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

# =========================
# 설정값 (필요 시 여기만 수정)
# =========================

SOURCE_DIR = Path(r"C:\Users\kuroi\OneDrive\문서\다운로드")
TARGET_ROOT = Path(r"C:\Users\kuroi\OneDrive\문서\Cowork Data")

IMAGE_EXTS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
    ".heic",
    ".heif",
    ".svg",
}

VIDEO_EXTS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".wmv",
    ".flv",
    ".webm",
    ".m4v",
}

AUDIO_EXTS = {
    ".mp3",
    ".wav",
    ".flac",
    ".m4a",
    ".aac",
    ".ogg",
    ".wma",
    ".aiff",
}

DOC_EXTS = {
    ".md",
    ".txt",
    ".rtf",
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".ppt",
    ".pptx",
    ".hwp",
    ".hwpx",
    ".csv",
}

# 대상 폴더 이름 (한글 폴더명)
CATEGORY_DIRNAMES = {
    "image": "이미지",
    "video": "비디오",
    "audio": "음악",
    "document": "문서",
}

# 로그 파일 위치 (스크립트와 같은 폴더)
SCRIPT_DIR = Path(__file__).resolve().parent
MOVED_LOG_PATH = SCRIPT_DIR / "moved.log"
ERROR_LOG_PATH = SCRIPT_DIR / "errors.log"


@dataclass
class Stats:
    scanned: int = 0
    moved_images: int = 0
    moved_videos: int = 0
    moved_audios: int = 0
    moved_docs: int = 0
    skipped: int = 0
    failed: int = 0

    @property
    def moved_total(self) -> int:
        return (
            self.moved_images
            + self.moved_videos
            + self.moved_audios
            + self.moved_docs
        )


def append_log(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def get_category(path: Path) -> Optional[str]:
    ext = path.suffix.lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in VIDEO_EXTS:
        return "video"
    if ext in AUDIO_EXTS:
        return "audio"
    if ext in DOC_EXTS:
        return "document"
    return None


def ensure_target_dir(category: str) -> Path:
    dirname = CATEGORY_DIRNAMES[category]
    dest_dir = TARGET_ROOT / dirname
    dest_dir.mkdir(parents=True, exist_ok=True)
    return dest_dir


def resolve_collision(dest: Path) -> Path:
    """
    대상 경로에 이미 파일이 있으면
    file.ext -> file (1).ext -> file (2).ext ... 형태로 새 이름을 만든다.
    """
    if not dest.exists():
        return dest

    stem = dest.stem
    suffix = dest.suffix
    counter = 1

    while True:
        candidate = dest.with_name(f"{stem} ({counter}){suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def move_file(
    src: Path,
    dest_dir: Path,
    dry_run: bool,
    category: str,
    stats: Stats,
) -> None:
    dest = dest_dir / src.name
    dest = resolve_collision(dest)

    category_label = {
        "image": "IMAGE",
        "video": "VIDEO",
        "audio": "AUDIO",
        "document": "DOCUMENT",
    }.get(category, "UNKNOWN")

    if dry_run:
        msg = f"[DRY-RUN][{category_label}] {src} -> {dest}"
        print(msg)
        append_log(MOVED_LOG_PATH, msg)
        if category == "image":
            stats.moved_images += 1
        elif category == "video":
            stats.moved_videos += 1
        elif category == "audio":
            stats.moved_audios += 1
        elif category == "document":
            stats.moved_docs += 1
        return

    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        msg = f"[MOVED][{category_label}] {src} -> {dest}"
        print(msg)
        append_log(MOVED_LOG_PATH, msg)

        if category == "image":
            stats.moved_images += 1
        elif category == "video":
            stats.moved_videos += 1
        elif category == "audio":
            stats.moved_audios += 1
        elif category == "document":
            stats.moved_docs += 1
    except Exception as e:  # noqa: BLE001
        stats.failed += 1
        err_msg = f"[ERROR] {src} -> {dest} :: {e}"
        print(err_msg)
        append_log(ERROR_LOG_PATH, err_msg)


def scan_and_organize(dry_run: bool) -> Stats:
    stats = Stats()

    if not SOURCE_DIR.exists():
        raise SystemExit(f"소스 폴더가 존재하지 않습니다: {SOURCE_DIR}")

    print(f"소스 폴더: {SOURCE_DIR}")
    print(f"대상 루트: {TARGET_ROOT}")
    print(f"드라이런 모드: {dry_run}")
    print("-" * 60)

    for path in SOURCE_DIR.rglob("*"):
        # 폴더는 건너뛴다.
        if not path.is_file():
            continue

        stats.scanned += 1

        category = get_category(path)
        if category is None:
            stats.skipped += 1
            continue

        dest_dir = ensure_target_dir(category)
        move_file(path, dest_dir, dry_run, category, stats)

    # 파일 이동 후, 비어 있는 하위 폴더들을 정리한다.
    cleanup_empty_dirs(SOURCE_DIR, dry_run=dry_run)

    return stats


def cleanup_empty_dirs(root: Path, dry_run: bool) -> None:
    """
    root 하위의 빈 폴더를 하위부터 위로 올라가며 삭제한다.
    dry_run 일 때는 실제 삭제 대신 어떤 폴더가 지워질지 출력만 한다.
    """
    # 하위 경로들을 깊이 기준으로 역순 정렬 (가장 깊은 폴더부터)
    dirs: list[Path] = [
        p for p in root.rglob("*") if p.is_dir()
    ]
    dirs.sort(key=lambda p: len(p.parts), reverse=True)

    for d in dirs:
        try:
            # 안에 뭐가 있으면 건너뜀
            if any(d.iterdir()):
                continue
        except Exception as e:  # noqa: BLE001
            # 폴더 내용을 읽을 수 없는 경우도 에러 로그만 남기고 계속 진행
            err_msg = f"[ERROR][SCAN_DIR] {d} :: {e}"
            print(err_msg)
            append_log(ERROR_LOG_PATH, err_msg)
            continue

        if dry_run:
            msg = f"[DRY-RUN][DELETE_DIR] {d}"
            print(msg)
            append_log(MOVED_LOG_PATH, msg)
        else:
            try:
                d.rmdir()
                msg = f"[DELETE_DIR] {d}"
                print(msg)
                append_log(MOVED_LOG_PATH, msg)
            except Exception as e:  # noqa: BLE001
                err_msg = f"[ERROR][DELETE_DIR] {d} :: {e}"
                print(err_msg)
                append_log(ERROR_LOG_PATH, err_msg)


def print_summary(stats: Stats, dry_run: bool) -> None:
    print("\n===== 요약 =====")
    print(f"총 스캔 파일 수 : {stats.scanned}")
    if dry_run:
        print(f"이미지 이동 예정 개수 : {stats.moved_images}")
        print(f"비디오 이동 예정 개수 : {stats.moved_videos}")
        print(f"음악 이동 예정 개수 : {stats.moved_audios}")
        print(f"문서 이동 예정 개수 : {stats.moved_docs}")
    else:
        print(f"이미지 이동 개수 : {stats.moved_images}")
        print(f"비디오 이동 개수 : {stats.moved_videos}")
        print(f"음악 이동 개수 : {stats.moved_audios}")
        print(f"문서 이동 개수 : {stats.moved_docs}")
    print(f"분류 대상 아님(스킵) 개수 : {stats.skipped}")
    print(f"실패 개수 : {stats.failed}")
    print(f"로그 파일 : {MOVED_LOG_PATH}, {ERROR_LOG_PATH}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="다운로드 폴더에서 이미지/비디오/음악 파일을 정리하여 Cowork Data 폴더로 이동합니다.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="실제 이동 없이 어떤 파일이 어디로 이동될지 출력/로그만 합니다.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    stats = scan_and_organize(dry_run=args.dry_run)
    print_summary(stats, dry_run=args.dry_run)


if __name__ == "__main__":
    main()

