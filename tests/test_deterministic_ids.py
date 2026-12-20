import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_converter(input_path: Path, output_path: Path, *extra_args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "ifc2citygml.py"), str(input_path), "-o", str(output_path), *extra_args],
        cwd=ROOT,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        timeout=180,
    )


def get_gml_ids(root: ET.Element) -> list[str]:
    return [
        value
        for element in root.iter()
        for key, value in element.attrib.items()
        if key.endswith("}id") or key == "id"
    ]


class TestDeterministicGmlIds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample_ifc = ROOT / "input" / "AC20-FZK-Haus.ifc"
        if not cls.sample_ifc.exists():
            raise unittest.SkipTest("Bundled sample IFC file is not available")

    def test_repeated_conversions_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            first = Path(tmp_dir) / "first.gml"
            second = Path(tmp_dir) / "second.gml"
            run_converter(self.sample_ifc, first)
            run_converter(self.sample_ifc, second)

            first_bytes = first.read_bytes()
            self.assertEqual(first_bytes, second.read_bytes())

            root = ET.fromstring(first_bytes)
            ids = get_gml_ids(root)
            self.assertTrue(ids)
            self.assertEqual(len(ids), len(set(ids)))
            id_set = set(ids)

            for element in root.iter():
                for key, value in element.attrib.items():
                    if key.endswith("}href") and value.startswith("#"):
                        self.assertIn(value[1:], id_set, f"Unresolved reference: {value}")

    def test_custom_gml_id_prefix(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            output = Path(tmp_dir) / "prefixed.gml"
            run_converter(self.sample_ifc, output, "--no-appearances", "--gml-id-prefix", "AF_")

            ids = get_gml_ids(ET.parse(output).getroot())
            self.assertTrue(ids)
            self.assertTrue(all(identifier.startswith("AF_") for identifier in ids))


if __name__ == "__main__":
    unittest.main()