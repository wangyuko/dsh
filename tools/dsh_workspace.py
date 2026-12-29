#!/usr/bin/env python3
"""DSH selected workspace files only. Local, encrypted, no app sandbox access."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata
import warnings

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt


MAGIC = b"DSH-WORKSPACE\0"
VERSION = b"\x01"
HEADER_SIZE = len(MAGIC) + 1 + 16 + 12
MAX_DATA = 64 * 1024 * 1024
MAX_INDEX = 512 * 1024
MAX_FILES = 1000
MAX_ARCHIVE = HEADER_SIZE + 4 + MAX_INDEX + MAX_DATA + 16
DOCUMENTS = set("txt md csv pdf png jpg jpeg webp gif heic mp3 wav m4a mp4 mov docx xlsx pptx odt ods".split())
RESERVED = re.compile(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?$", re.I)
EXCLUDED = {"node_modules", "dsh-home", "databases", "datastore", "no_backup", "plugins",
            "secrets", "shared_prefs", "logs", "credentials", "keys"}


class Stop(Exception):
    pass


def check(ok, message="格式、路径或内容校验失败。"):
    if not ok:
        raise Stop(message)


def valid_path(name):
    check(isinstance(name, str) and 0 < len(name.encode()) <= 400)
    parts = name.split("/")
    check(len(parts) <= 12)
    for part in parts:
        normalized = unicodedata.normalize("NFKC", part).casefold()
        check(part and len(part.encode()) <= 200 and normalized and normalized == normalized.strip())
        check(not normalized.startswith(".") and not normalized.endswith("."))
        check(not RESERVED.fullmatch(normalized) and normalized not in EXCLUDED)
        check(not any(c in '\\/:*?"<>|' or unicodedata.category(c)[0] == "C" for c in normalized))
    check(Path(parts[-1]).suffix.lower()[1:] in DOCUMENTS, "选区含不支持的文件类型。请仅放入核准的个人文档。")
    return parts


def validate(entries):
    check(0 < len(entries) <= MAX_FILES, "需要选择 1 至 1000 个文件。")
    names = {}
    total = 0
    for item in entries:
        check(isinstance(item, list) and len(item) == 3)
        name, length, digest = item
        check(type(length) is int and length >= 0)
        check(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest))
        total += length
        check(total <= MAX_DATA, "单批超过 64 MiB，请分批处理。")
        parts = valid_path(name)
        for i in range(1, len(parts) + 1):
            part = "/".join(parts[:i])
            key = unicodedata.normalize("NFKC", part).casefold()
            directory = i < len(parts)
            check(key not in names or (directory and names[key] == (part, True)), "存在重复或冲突路径。")
            names[key] = (part, directory)
    return total


def normal(path, directory=False):
    info = path.lstat()
    check((stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode))
    check(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    if not directory:
        check(info.st_nlink == 1, "不处理链接文件。")
    return info


def read_regular(path, limit):
    info = normal(path)
    check(info.st_size <= limit, "文件超过大小限制。")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as source:
        actual = os.fstat(fd)
        check(os.path.samestat(info, actual) and stat.S_ISREG(actual.st_mode))
        data = source.read(info.st_size + 1)
        check(len(data) == info.st_size and os.fstat(fd).st_mtime_ns == info.st_mtime_ns)
        return data


def snapshot(root):
    """Read only the selected, locally staged copies. Reject unsupported input, never skip it."""
    normal(root, True)
    entries, data = [], bytearray()
    seen = 0

    def visit(folder, depth):
        nonlocal seen
        check(depth <= 12)
        normal(folder, True)
        for src in folder.iterdir():
            seen += 1
            check(seen <= 4000)
            if stat.S_ISDIR(src.lstat().st_mode):
                valid_path(src.relative_to(root).as_posix() + "/check.txt")
                visit(src, depth + 1)
                continue
            name = src.relative_to(root).as_posix()
            valid_path(name)
            check(len(entries) < MAX_FILES)
            part = read_regular(src, MAX_DATA - len(data))
            entries.append([name, len(part), hashlib.sha256(part).hexdigest()])
            data.extend(part)

    visit(root, 1)
    validate(entries)
    return entries, data


def cipher(password, salt):
    check(len(password) >= 12, "请使用至少 12 个字符的独立长口令。")
    key = Scrypt(salt=salt, length=32, n=2**16, r=8, p=1).derive(password.encode())
    return AESGCM(key)


def seal(entries, data, password):
    check(validate(entries) == len(data))
    index = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).encode()
    check(len(index) <= MAX_INDEX)
    salt, nonce = os.urandom(16), os.urandom(12)
    header = MAGIC + VERSION + salt + nonce
    body = len(index).to_bytes(4, "big") + index + data
    return header + cipher(password, salt).encrypt(nonce, body, header)


def unlock(blob, password):
    check(HEADER_SIZE + 20 <= len(blob) <= MAX_ARCHIVE and blob.startswith(MAGIC))
    check(blob[len(MAGIC):len(MAGIC)+1] == VERSION, "备份格式版本不兼容。")
    header = blob[:HEADER_SIZE]
    salt, nonce = header[-28:-12], header[-12:]
    body = cipher(password, salt).decrypt(nonce, blob[HEADER_SIZE:], header)
    length = int.from_bytes(body[:4], "big")
    check(0 < length <= MAX_INDEX and 4 + length <= len(body))
    entries = json.loads(body[4:4+length].decode())
    data = memoryview(body)[4+length:]
    check(isinstance(entries, list) and validate(entries) == len(data))
    offset = 0
    for _, size, digest in entries:
        check(hashlib.sha256(data[offset:offset+size]).hexdigest() == digest)
        offset += size
    return entries, data


def exclusive(path, data):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                           getattr(os, "O_BINARY", 0), 0o600), "wb") as out:
        check(out.write(data) == len(data))
        out.flush()
        os.fsync(out.fileno())


def compare(entries, folder):
    copied, _ = snapshot(folder)
    check(sorted(copied) == sorted(entries), "文件数、路径或文件摘要不一致，请保留源文件。")


def export(root, archive, password, entries, data):
    check(archive.suffix == ".dshw" and not archive.resolve().is_relative_to(root.resolve()),
          "请在选区外新建 .dshw 备份。")
    blob = seal(entries, data, password)
    # Link a verified, private file into place without replacing an existing destination.
    with tempfile.TemporaryDirectory(dir=archive.parent) as temp:
        stage = Path(temp) / "encrypted"
        exclusive(stage, blob)
        verified, _ = unlock(read_regular(stage, MAX_ARCHIVE), password)
        compare(verified, root)
        os.link(stage, archive)


def restore(entries, data, destination):
    # Reserve a fresh outer directory. Only publish 'files' once read-back checks pass.
    check(validate(entries) == len(data))
    destination.mkdir(mode=0o700)
    try:
        with tempfile.TemporaryDirectory(dir=destination) as temp:
            stage = Path(temp) / "data"
            stage.mkdir(mode=0o700)
            offset = 0
            for name, length, _ in entries:
                target = stage.joinpath(*valid_path(name))
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                exclusive(target, data[offset:offset+length])
                offset += length
            compare(entries, stage)
            stage.rename(destination / "files")
    except BaseException:
        try:
            destination.rmdir()  # Never remove a nonempty folder.
        except OSError:
            pass
        raise


def secret(prompt="本地备份口令（不回显） "):
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass(prompt)


def summary(entries):
    print(f"{len(entries)} 个文件，共 {validate(entries)} 字节。")


def main():
    parser = argparse.ArgumentParser(description="仅处理从 DSH 工作目录手动复制到本机的个人文件。")
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("export")
    create.add_argument("source", type=Path)
    create.add_argument("archive", type=Path)
    verify = commands.add_parser("verify")
    verify.add_argument("archive", type=Path)
    verify.add_argument("--against", type=Path)
    extract = commands.add_parser("restore")
    extract.add_argument("archive", type=Path)
    extract.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.action == "export":
        print("只选择已核准的个人文档副本。不要包含凭据、私钥、插件、配置或整个应用目录。")
        check(input("确认选区后输入 EXPORT 再读取文件 ") == "EXPORT", "操作已取消。")
        entries, data = snapshot(args.source)
        summary(entries)
        password = secret()
        check(password == secret("再次输入备份口令 "), "两次口令不一致。")
        export(args.source, args.archive, password, entries, data)
        print("已加密并回读核对。请保留旧版和源文件，另行保管口令。")
    else:
        entries, data = unlock(read_regular(args.archive, MAX_ARCHIVE), secret())
        summary(entries)
        if args.action == "verify":
            if args.against:
                compare(entries, args.against)
                print("文件路径、字节数和 SHA-256 与指定目录逐项一致。")
            else:
                print("备份认证及文件摘要校验通过，尚未与源目录比对。")
        else:
            print("将恢复到新建目录内的 files 子目录，文件将是明文。")
            check(input("仅在可信本地磁盘操作，确认请输入 RESTORE ") == "RESTORE", "操作已取消。")
            restore(entries, data, args.destination)
            print("文件已恢复并回读核对。不会写入应用数据库。")


if __name__ == "__main__":
    try:
        main()
    except (InvalidTag, ValueError, RecursionError):
        sys.exit("备份损坏、口令不正确或格式无效。")
    except Stop as error:
        sys.exit(str(error))
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        sys.exit("操作已取消。请使用支持隐藏口令输入的本地终端。")
    except FileExistsError:
        sys.exit("目标已存在，未覆盖。")
    except OSError:
        sys.exit("本地文件操作失败，请检查磁盘空间、权限和文件系统支持。")
