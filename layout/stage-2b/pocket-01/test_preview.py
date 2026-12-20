"""Catch silent partial KiCad renders before accepting the saved project."""

import unittest
from pathlib import Path

import pcbnew as k


class Preview(unittest.TestCase):
    def test_one_local_model_per_fitted_part(self):
        board = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
        visible = {}
        for f in board.GetFootprints():
            ref = f.GetReference()
            models = [
                m.m_Filename for m in f.Models() if m.m_Show and m.m_Opacity > 0.99
            ]
            if f.IsExcludedFromBOM():
                self.assertEqual(models, [], ref)
                continue
            self.assertEqual(len(models), 1, ref)
            self.assertTrue(models[0].startswith("${KIPRJMOD}/Shapes/"), (ref, models))
            path = Path(models[0].split("/", 1)[1])
            self.assertEqual(path.parent, Path("Shapes"))
            self.assertTrue(path.read_bytes().startswith(b"ISO-10303-21;"), ref)
            visible[ref] = path
        self.assertEqual(len(visible), 54)
        self.assertEqual(set(visible.values()), set(Path("Shapes").glob("*.step")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
