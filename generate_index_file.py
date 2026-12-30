#!/usr/bin/env python3

import os
from pathlib import Path
import tempfile
from xml.etree import ElementTree as ET


def build_index(directory):
    """Validate every input before replacing the previous index."""
    root = ET.Element("list")
    files = sorted(path for path in directory.glob("*.xml") if path.is_file())
    if not files:
        raise ValueError("No participant XML files found")
    invalid = 0
    for path in files:
        try:
            ET.parse(path)
        except ET.ParseError:
            invalid += 1
            continue
        ET.SubElement(root, "entry", fileName=f"participants/{path.name}")
    if invalid:
        raise ValueError(f"{invalid} malformed participant XML file(s)")
    ET.indent(root)
    return ET.ElementTree(root)


def generate(folder=Path(".")):
    index = build_index(folder / "participants")
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as output:
        temporary = Path(output.name)
        try:
            index.write(output, encoding="utf-8")
            output.close()
            os.replace(temporary, folder / "index.xml")
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        generate()
    except (ValueError, OSError) as error:
        raise SystemExit(f"Index not updated. {error}")
