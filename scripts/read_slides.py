#!/usr/bin/env python3
"""按演示文稿的页序读取 PPTX 文本。仅访问压缩包内的 XML，不渲染页面。"""

import argparse
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path


def read_xml(archive, path):
    root = ET.fromstring(archive.read(path))
    # 兼容 Strict 和 Transitional 命名空间。保留属性前缀以区分 id 和 r:id。
    for node in root.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    return root


def relationships(archive, part, kind):
    folder, name = posixpath.split(part)
    path = posixpath.join(folder, "_rels", name + ".rels")
    try:
        archive.getinfo(path)
    except KeyError:
        return {}
    links = {}
    for rel in read_xml(archive, path):
        if rel.get("TargetMode") == "External" or not rel.get("Type", "").endswith("/" + kind):
            continue
        target = posixpath.join(folder, rel.attrib["Target"])
        links[rel.attrib["Id"]] = posixpath.normpath(target).lstrip("/")
    return links


def page_numbers(spec, total):
    if spec is None:
        return range(1, total + 1)
    pages = set()
    for item in spec.split(","):
        match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", item)
        if not match:
            raise ValueError("页码格式应为 1,3-5")
        first, last = int(match[1]), int(match[2] or match[1])
        if not 1 <= first <= last <= total:
            raise ValueError(f"页码须在 1 至 {total} 之间，范围须按升序填写")
        pages.update(range(first, last + 1))
    return sorted(pages)


def paragraphs(shape):
    lines = []
    for para in shape.findall("txBody/p"):
        runs = []
        for run in para:
            if run.tag == "br":
                runs.append("\n")
            elif run.tag == "r" or (run.tag == "fld" and run.get("type") != "slidenum"):
                runs.append(run.findtext("t", ""))
        lines.append("".join(runs))
    return "\n".join(lines).strip()


def shapes(tree):
    for shape in tree:
        props = shape.find("*/cNvPr")
        if props is not None and props.get("hidden") in ("1", "true"):
            continue
        if shape.tag == "grpSp":
            yield from shapes(shape)
        elif shape.tag == "AlternateContent":
            yield from shapes(shape[0])
        else:
            yield shape


def content(root, notes=False):
    tree = root.find("cSld/spTree")
    if tree is None:
        raise ValueError("找不到幻灯片或备注的内容区")
    titles, body = [], []
    visual = root.find("cSld/bg//blip") is not None
    for shape in shapes(tree):
        ph = shape.find("*/nvPr/ph")
        kind = ph.get("type") if ph is not None else None
        if kind in ("ftr", "hdr", "dt", "sldNum", "sldImg") or (notes and kind != "body"):
            continue
        if any(el.tag in ("pic", "blip", "chart", "relIds") for el in shape.iter()):
            visual = True
        text = paragraphs(shape)
        if text:
            (titles if kind in ("title", "ctrTitle") else body).append(text)
        for row in shape.findall(".//tbl/tr"):
            cells = [paragraphs(cell).replace("\n", " ↵ ") for cell in row.findall("tc")]
            if any(cells):
                body.append(" | ".join(cells))
    return titles, body, visual


def extract(archive, pages, notes):
    part = "ppt/presentation.xml"
    slides = read_xml(archive, part).findall("sldIdLst/sldId")
    if not slides:
        raise ValueError("演示文稿没有可读取的幻灯片")
    links = relationships(archive, part, "slide")
    for number in page_numbers(pages, len(slides)):
        attrs = slides[number - 1].attrib
        rid = next((v for k, v in attrs.items() if k.endswith("}id")), None)
        if rid not in links:
            raise ValueError(f"第 {number} 页缺少幻灯片关系")
        path = links[rid]
        slide = read_xml(archive, path)
        hidden = "（隐藏页）" if slide.get("show") in ("0", "false") else ""
        titles, body, visual = content(slide)
        lines = [f"第 {number} 页{hidden}", "标题　" + (" / ".join(titles) or "（未标明）")]
        lines.extend(body or ["（无可提取的正文）"])
        if visual:
            lines.append("【需核图】请查看原页的图片或图表，核对图中文字和数据。")
        if notes:
            for target in relationships(archive, path, "notesSlide").values():
                _, remarks, _ = content(read_xml(archive, target), notes=True)
                if remarks:
                    lines.extend(["【演讲者备注】", *remarks])
        yield "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("input", type=Path, metavar="INPUT.pptx")
    parser.add_argument("--notes", action="store_true", help="同时读取演讲者备注正文")
    parser.add_argument("--pages", help="指定页码或范围，如 1,3-5。隐藏页计入页码")
    args = parser.parse_args()
    if args.input.suffix.lower() != ".pptx":
        parser.error("请提供 .pptx 文件")
    try:
        with zipfile.ZipFile(args.input) as archive:
            print("\n\n".join(extract(archive, args.pages, args.notes)))
    except (OSError, RuntimeError, ValueError, LookupError, ET.ParseError, zipfile.BadZipFile,
            zlib.error, EOFError) as exc:
        parser.error(f"无法读取 {args.input}，{exc}")


if __name__ == "__main__":
    main()
