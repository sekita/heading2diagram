import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

exampleNumbers = range(1, 11)


class ProgramRunner:
    rootDir = Path(__file__).resolve().parents[1]
    programPath = rootDir / "heading2diagram.py"
    examplesDir = rootDir / "examples"

    @classmethod
    def run(cls, inputPath, outputPath=None):
        command = [sys.executable, str(cls.programPath), str(inputPath)]
        if outputPath is not None:
            command += ["-o", str(outputPath)]
        return subprocess.run(command, capture_output=True, text=True, encoding="utf-8")


class ExampleOutputTests(unittest.TestCase):
    """examples/exampleN.md の変換結果が参照出力 outN.md と完全一致することを確認する。"""

    def checkExamples(self, suffix):
        with tempfile.TemporaryDirectory() as tempDir:
            tempPath = Path(tempDir)
            for number in exampleNumbers:
                inputName = f"example{number}{suffix}.md"
                outputName = f"out{number}{suffix}.md"
                with self.subTest(output=outputName):
                    generatedPath = tempPath / outputName
                    result = ProgramRunner.run(ProgramRunner.examplesDir / inputName, generatedPath)
                    self.assertEqual(result.returncode, 0, msg=result.stderr)
                    expectedText = (ProgramRunner.examplesDir / outputName).read_text(encoding="utf-8")
                    actualText = generatedPath.read_text(encoding="utf-8")
                    self.assertEqual(actualText, expectedText)

    def testJapaneseReferenceOutputs(self):
        self.checkExamples("")

    def testEnglishReferenceOutputs(self):
        self.checkExamples("_en")


class DocumentHandlingTests(unittest.TestCase):
    """heading2diagramブロック以外の部分の扱いとエラー終了を確認する。"""

    def runText(self, text):
        with tempfile.TemporaryDirectory() as tempDir:
            inputPath = Path(tempDir) / "input.md"
            inputPath.write_text(text, encoding="utf-8", newline="\n")
            return ProgramRunner.run(inputPath)

    def testDocumentWithoutBlocksIsCopied(self):
        text = "# 見出し\n\n本文\n\n```text\n# そのまま\n```\n"
        result = self.runText(text)
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, text)
        self.assertIn("warning:", result.stderr)

    def testOnlyBlocksAreReplaced(self):
        text = ("前の文\n\n"
                "```heading2diagram -t fishBone\n# 結果\n## 要因\n```\n\n"
                "````markdown\n```heading2diagram -t fishBone\n# 置き換えない\n```\n````\n")
        expected = ("前の文\n\n"
                    "```mermaid\nishikawa-beta\n  結果\n    要因\n```\n\n"
                    "````markdown\n```heading2diagram -t fishBone\n# 置き換えない\n```\n````\n")
        result = self.runText(text)
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, expected)

    def testInvalidBlockOptionIsError(self):
        result = self.runText("```heading2diagram -t star --layout wide\n# 中心\n## 周囲\n```\n")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr)

    def testExplicitTypeConditionIsError(self):
        result = self.runText("```heading2diagram -t pie\n# 表題\n## 数値なし\n```\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error:", result.stderr)

    def testRemovedStarOptionsAreErrors(self):
        for option in ("--span 2", "--radius 1.5", "--blockWidth 1.2"):
            with self.subTest(option=option):
                result = self.runText(f"```heading2diagram -t star {option}\n# 中心\n## 周囲\n```\n")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("error:", result.stderr)

    def testFirstErrorStopsConversion(self):
        text = ("```heading2diagram -t pie\n# 表題\n## 数値なし\n```\n\n"
                "```heading2diagram -t quadrant\n# 軸\n```\n")
        result = self.runText(text)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        errorLines = [line for line in result.stderr.splitlines() if line.startswith("error:")]
        self.assertEqual(len(errorLines), 1)
        self.assertIn("line 1", errorLines[0])

    def testGenogramSinglePersonWithChildrenIsError(self):
        result = self.runText("```heading2diagram -t genogram\n# m父\n## m子\n```\n")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("error:", result.stderr)

if __name__ == "__main__":
    unittest.main()
