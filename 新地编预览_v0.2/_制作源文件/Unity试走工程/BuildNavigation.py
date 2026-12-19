"""在游戏工程内重新生成或核对 Unity 巡路数据，只使用 Python 3 标准库。"""
from argparse import ArgumentParser
from ast import literal_eval
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from struct import iter_unpack, pack
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "Blender脚本" / "out" / "walk.npz"
OUTPUT = ROOT / "Assets" / "StreamingAssets" / "SentinelWalk.bytes"


def samples(path):
    # 读取 chk_walk.py 写出的 C 顺序 (x, s, 高度) float32 三元组。
    with ZipFile(path) as archive, archive.open("seen.npy") as stream:
        signature = stream.read(8)
        if signature[:6] != b"\x93NUMPY" or signature[6:] not in (b"\x01\x00", b"\x02\x00"):
            raise ValueError("只支持 NumPy 1.0 和 2.0 数值数组")
        size = 2 if signature[6] == 1 else 4
        length = int.from_bytes(stream.read(size), "little")
        if not 1 <= length <= 4096:
            raise ValueError("异常数组头")
        meta = literal_eval(stream.read(length).decode("ascii").strip())
        count, columns = meta["shape"]
        if (meta["descr"] != "<f4" or meta["fortran_order"] or columns != 3
                or not 1 <= count <= 300000):
            raise ValueError("请从批准的地编重新生成 seen.npy")
        values = stream.read(12 * count + 1)
        if len(values) != 12 * count:
            raise ValueError("采样点数量不一致")
    points = sorted((round(z * 100), round(s * 5), round(x * 5))
                    for x, s, z in iter_unpack("<fff", values))
    if len(set(points)) != count:
        raise ValueError("巡路网格含有重复采样")
    return points


def encode(points):
    data = bytearray(b"SWG1" + pack("<I", len(points)))
    for (y, row), cells in groupby(points, key=lambda point: point[:2]):
        if not (-1300 <= y <= 1800 and 0 <= row < 656):
            raise ValueError("采样行或高度超出 SentinelWalk 范围")
        left = right = None
        for _, _, x in cells:
            if not -84 <= x <= 84:
                raise ValueError("采样列超出 SentinelWalk 范围")
            if left is None:
                left = x
            elif x != right + 1:
                data.extend(pack("<hHbb", y, row, left, right))
                left = x
            right = x
        data.extend(pack("<hHbb", y, row, left, right))
    return bytes(data)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="确认重建时写入项目，默认只做逐字节比对")
    args = parser.parse_args()
    points = samples(SOURCE)
    data = encode(points)
    if args.write:
        temporary = OUTPUT.with_suffix(".pending")
        temporary.write_bytes(data)
        temporary.replace(OUTPUT)
    if not OUTPUT.is_file() or data != OUTPUT.read_bytes():
        raise SystemExit("巡路文件与模型采样不一致。请先核对地编版本。")
    print(f"{len(points)} samples / {(len(data)-8)//6} runs / SHA256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
