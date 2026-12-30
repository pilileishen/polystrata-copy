from pathlib import Path

def replace_all_exact(path: str, old: str, new: str, expected: int, label: str) -> None:
    p = Path(path)
    source = p.read_text(encoding="utf-8-sig")
    count = source.count(old)
    if count != expected:
        raise RuntimeError(f"{label}: expected {expected} matches in {path}, found {count}")
    p.write_text(source.replace(old, new), encoding="utf-8")

# Change only the explicit-reserve floor. Automatic/default reserve policy remains unchanged.
replace_all_exact(
    "polystrata/engine/src/poly/engine.cpp",
    "std::max(opt_.vram_reserve_mib, 256)",
    "std::max(opt_.vram_reserve_mib, 50)",
    5,
    "explicit VRAM reserve floor",
)
replace_all_exact(
    "polystrata/engine/src/poly/engine.cpp",
    "// 256 MiB at least, whatever was asked: the launches recorded later take theirs out of the reserve (mind_vram())",
    "// 50 MiB at least for an explicit reserve; automatic reserve policy remains unchanged.",
    1,
    "reserve floor comment",
)
replace_all_exact(
    "polystrata/engine/src/poly/main.cpp",
    '"  --vram-reserve-mib N   VRAM left free beside the expert cache, 256 at least (default: a\\n"',
    '"  --vram-reserve-mib N   VRAM left free beside the expert cache, 50 at least (default: a\\n"',
    1,
    "CLI help text",
)
print("PASS: explicit --vram-reserve-mib floor changed from 256 MiB to 50 MiB.")
print("PASS: automatic/default reserve sizing is unchanged.")
