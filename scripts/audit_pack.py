"""Read-only check for MTR vehicle ZIPs enabled together. Python 3.9+."""
import argparse
import hashlib
import json
import re
import sys
import zipfile
import zlib
from pathlib import Path

REG = "assets/mtr/mtr_custom_resources.json"
LOCATION = re.compile(r"([a-z0-9_.-]+):([a-z0-9_./-]+)")
FIELDS = ("modelResource", "textureResource", "modelPropertiesResource",
          "positionDefinitionsResource")


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key {key!r}")
        out[key] = value
    return out


def document(z, name):
    if z.getinfo(name).file_size > 32 * 1024**2:
        raise ValueError(f"{name} exceeds 32 MiB inspection limit")
    try:
        data = json.loads(z.read(name).decode("utf-8-sig"), object_pairs_hook=unique)
    except ValueError as exc:
        raise ValueError(f"{name}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{name} must be an object")
    return data


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(256 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def sequence(obj, key):
    items = obj.get(key, [])
    if not isinstance(items, list):
        raise ValueError(f"{key} must be an array")
    return items


def registrations(data):
    old = data.get("custom_trains", {})
    if not isinstance(old, dict):
        raise ValueError("custom_trains must be an object")
    for vid, train in old.items():
        if not isinstance(train, dict):
            raise ValueError(f"{vid!r} must be an object")
        yield "custom_trains", vid, sequence(train, "script_files")
    for train in sequence(data, "vehicles"):
        if not isinstance(train, dict):
            raise ValueError("vehicle must be an object")
        refs = []
        for group in ("models", "bogie1Models", "bogie2Models"):
            for model in sequence(train, group):
                if not isinstance(model, dict):
                    raise ValueError(f"invalid entry in {group}")
                refs.extend(model[k] for k in FIELDS if k in model and model[k] != "")
        yield "vehicles", train.get("id"), refs


def audit(paths):
    ids, assets, refs, errors, warnings = {}, {}, set(), set(), set()
    for path in paths:
        try:
            with path.open("rb") as stream:
                print(f"{path} sha256={digest(stream)}")
            with zipfile.ZipFile(path) as z:
                names = set()
                files = z.infolist()
                if sum(f.file_size for f in files) > 2 * 1024**3:
                    raise ValueError("expanded data exceeds 2 GiB inspection limit")
                for f in files:
                    if f.is_dir():
                        continue
                    n = f.filename
                    if n in names:
                        raise ValueError(f"duplicate ZIP entry {n!r}")
                    names.add(n)
                    if "\\" in n or any(s in ("", ".", "..") for s in n.split("/")):
                        raise ValueError(f"ambiguous path {n!r}")
                    with z.open(f) as stream:
                        sha = digest(stream)
                    if n.startswith("assets/") and n != REG:
                        if not re.fullmatch(r"assets/[a-z0-9_.-]+/[a-z0-9_./-]+", n):
                            warnings.add(f"{path}: check asset path {n!r}")
                        owner, old = assets.setdefault(n, (path, sha))
                        if sha != old:
                            warnings.add(f"priority conflict {n}: {owner} / {path}")
                meta = document(z, "pack.mcmeta").get("pack")
                if not isinstance(meta, dict):
                    raise ValueError("missing pack object in pack.mcmeta")
                if type(meta.get("pack_format")) is not int:
                    warnings.add(f"{path}: check pack_format against Minecraft version")
                entries = list(registrations(document(z, REG)))
                if not entries:
                    raise ValueError("no supported vehicle registrations")
                for family, vid, links in entries:
                    if not isinstance(vid, str) or not vid.strip():
                        raise ValueError(f"invalid {family} ID {vid!r}")
                    print(f"  {family} {vid!r} direct_refs={len(links)}")
                    if vid in ids:
                        errors.add(f"duplicate ID {vid!r}: {ids[vid]} / {path}")
                    ids[vid] = path
                    for link in links:
                        m = LOCATION.fullmatch(link) if isinstance(link, str) else None
                        if not m or m[1] in (".", "..") or any(
                                p in ("", ".", "..") for p in m[2].split("/")):
                            errors.add(f"{path} {vid}: invalid resource {link!r}")
                        else:
                            target = f"assets/{m[1]}/{m[2]}"
                            if target not in names:
                                refs.add((path, vid, target))
        except (OSError, zipfile.BadZipFile, KeyError, ValueError, RuntimeError,
                EOFError, zlib.error) as exc:
            errors.add(f"{path}: {exc}")
    for path, vid, name in refs:
        if name not in assets:
            warnings.add(f"{path} {vid}: unresolved {name} (missing or external)")
        else:
            warnings.add(f"{path} {vid}: cross-pack reference {name} in {assets[name][0]}")
    for label, messages in (("WARN", warnings), ("ERROR", errors)):
        for message in sorted(messages):
            print(label, message)
    print(f"ids={len(ids)} warnings={len(warnings)} errors={len(errors)}")
    return 1 if errors else 2 if warnings else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packs", type=Path, nargs="+")
    sys.exit(audit(parser.parse_args().packs))
