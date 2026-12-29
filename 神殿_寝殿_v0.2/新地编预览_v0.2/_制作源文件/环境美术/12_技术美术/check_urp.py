"""Offline SM5 sanity check for Yuan/Stone, using the local URP headers + Windows FXC.
Does not start Unity, create a project, generate .meta files or write shader caches.
"""
from pathlib import Path
import ctypes as c
import re
import sys

SHADERS = Path(__file__).resolve().parents[2] / "Unity试走工程/Assets/Shaders"
DEFAULT = Path("C:/Program Files/Unity/Hub/Editor/6000.6.12f1/Editor/Data/Resources/PackageManager/BuiltInPackages")
P, U, H = c.c_void_p, c.c_uint32, c.c_long
compiler = c.WinDLL("d3dcompiler_47.dll")
compiler.D3DCompile.argtypes = [P, c.c_size_t, P, P, P, P, P, U, U, P, P]
compiler.D3DDisassemble.argtypes = [P, c.c_size_t, U, P, P]

def consume(ptr):
    if not ptr.value:
        return b""
    vt = c.cast(ptr, c.POINTER(c.POINTER(P)))[0]
    data = c.WINFUNCTYPE(P, P)(vt[3])(ptr)
    size = c.WINFUNCTYPE(c.c_size_t, P)(vt[4])(ptr)
    raw = c.string_at(data, size)
    c.WINFUNCTYPE(U, P)(vt[2])(ptr)
    return raw

def compile_hlsl(src, entry, profile, packages=DEFAULT):
    tree = SHADERS.parents[4]
    if any((p / "环境暂停.flag").exists() for p in (tree, tree.parent)):
        raise SystemExit("环境暂停.flag")
    # ID3DInclude keeps paths relative to the parent file, without staging a copy.
    opened = {}
    @c.WINFUNCTYPE(H, P, U, c.c_char_p, P, c.POINTER(P), c.POINTER(U))
    def read_header(_, kind, name, parent, data, size):
        rel = name.decode("utf-8")
        folder = opened[parent][0].parent if parent in opened else SHADERS
        path = packages / rel[9:] if rel.startswith("Packages/") else folder / rel
        try:
            content = path.read_text(encoding="utf-8-sig").encode("utf8")
            # FXC's preprocessor cannot parse an empty macro argument list.
            content = content.replace(b"#define PopMarker()", b"#define PopMarker(unused)")
        except OSError as err:
            print(err)
            return -1
        block = c.create_string_buffer(content)
        opened[c.addressof(block)] = path, block
        data[0], size[0] = c.addressof(block), len(content)
        return 0
    @c.WINFUNCTYPE(H, P, P)
    def close_header(_, data):
        del opened[data]
        return 0
    vt = (P * 2)(c.cast(read_header, P), c.cast(close_header, P))
    includes = c.pointer(vt)
    shader, errors = P(), P()
    code = src.encode("utf8")
    result = compiler.D3DCompile(code, len(code), b"Stone", None, c.byref(includes),
                                 entry.encode(), profile.encode(), (1 << 15) | (1 << 12), 0,
                                 c.byref(shader), c.byref(errors))
    log = consume(errors).rstrip(b"\0").decode(errors="replace")
    raw = consume(shader)
    if log:
        print(log)
    if result < 0:
        raise RuntimeError(f"FXC failed for {entry} {profile}")
    return raw

def disasm(raw):
    listing = P()
    if compiler.D3DDisassemble(raw, len(raw), 0, None, c.byref(listing)) < 0:
        raise RuntimeError("D3DDisassemble failed")
    return consume(listing).decode(errors="replace")

def verify(packages):
    source = (SHADERS / "Stone.shader").read_text(encoding="utf-8-sig")
    common = source.split("HLSLINCLUDE")[1].split("ENDHLSL")[0]
    passes = re.findall(r"HLSLPROGRAM(.*?)ENDHLSL", source, re.S)
    assert len(passes) == 4
    # Representative combinations only. The editor handles actual variant stripping.
    basic = "_ADDITIONAL_LIGHTS _ADDITIONAL_LIGHT_SHADOWS _REFLECTION_PROBE_BLENDING _REFLECTION_PROBE_BOX_PROJECTION"
    high = basic + " _SCREEN_SPACE_OCCLUSION _CLUSTER_LIGHT_LOOP _REFLECTION_PROBE_ATLAS "
    variants = {"frag": ["", basic + " _SHADOWS_SOFT"] +
                [high + "_SHADOWS_SOFT_" + q for q in ("LOW", "MEDIUM", "HIGH")],
                "Cast": ["", "_CASTING_PUNCTUAL_LIGHT_SHADOW"]}
    count = 0
    for block in passes:
        for stage, profile in [("vertex", "vs_5_0"), ("fragment", "ps_5_0")]:
            entry = re.search(r"#pragma " + stage + r" (\w+)", block)[1]
            for index, keys in enumerate(variants.get(entry, [""])):
                opts = ["SHADER_API_D3D11", "UNITY_COMPILER_HLSL", "UNITY_PLATFORM_WINDOWS",
                        "SHADER_STAGE_" + stage.upper(), *keys.split()]
                header = "#define SHADER_TARGET 45\n" + "".join("#define " + k + " 1\n" for k in opts)
                src = header + common + re.sub(r"(?m)^\s*#pragma .*?$", "", block)
                listing = disasm(compile_hlsl(src, entry, profile, packages))
                samplers = re.findall(r"^dcl_sampler", listing, re.M)
                slots = re.search(r"approximately (\d+) instruction", listing, re.I)
                print(f"{entry}[{index}] {profile}: {len(samplers)} samplers, {slots[1] if slots else '?'} slots")
                count += 1
    print(f"Passed {count} stage/variant checks")

if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)
