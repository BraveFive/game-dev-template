"""scripts/test-plan-tsv.py のテスト。実行: python3 -m unittest discover -s scripts/tests"""
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "test-plan-tsv.py"

PLAN = textwrap.dedent("""\
    # M1 試験項目書：動作確認

    ## 人間が確認する項目

    ### 01　起動（spec 2.1）
    - 前提: テスト用の clone のフォルダにいる
    - 操作:
      1. 次のコマンドで起動する
         ```
         cargo run --release
         ```
      2. Enter を押す
         - 1 回だけ押す
      3. 次のコマンドで記録を見る
         ```
         cat log.txt
         ```
    - 期待結果: ステージ 1 が表示される
    - 結果:
    - コメント:

    ### 02　右端で止まる（spec 4.1 / AC-4.1-01）
    - 前提: ステージ 1 にいる
    - 操作: → を 5 秒押し続ける
    - 期待結果: キャラクターが画面右端で止まる

    ## 感触の確認（自由記述）
    - 移動は気持ちいいか（spec 4.1）

    ## 再試験の記録
    ### 第 1 回
    - 02　修正内容: 右端の判定を直した
    """)
MANY = PLAN.replace("- 期待結果: キャラクターが画面右端で止まる", "- 期待結果:\n  - 右端で止まる\n  - 音が鳴る")


class ScriptCase(unittest.TestCase):
    def run_script(self, plan, *args):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "M1.md"
            path.write_text(plan, encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), str(path), *args], capture_output=True, encoding="utf-8")
            tsv = {p.name: p.read_text(encoding="utf-8") for p in Path(d).glob("*.tsv")}
            return r, tsv

    def sheet(self, plan=PLAN, *args):
        r, _ = self.run_script(plan, "--sheet-json", "0", *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)


class TestPlanTsv(ScriptCase):
    def test_one_row_per_step(self):
        rows = self.sheet()["values"][7:11]
        self.assertEqual([r[0] for r in rows], ['="01"', "", "", '="02"'])
        self.assertEqual(rows[0][4], '="1. 次のコマンドで起動する（→ コマンド列）"')
        self.assertEqual(rows[1][4], '="2. Enter を押す"&CHAR(10)&"・1 回だけ押す"')
        self.assertEqual([r[5] for r in rows], ['="cargo run --release"', "", '="cat log.txt"', ""])
        self.assertEqual([r[6] for r in rows], ["", "", '="ステージ 1 が表示される"', '="キャラクターが画面右端で止まる"'])

    def test_many_results_is_error(self):
        r, tsv = self.run_script(MANY)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("期待結果は 1 項目につき 1 つ", r.stderr)
        self.assertIn("02", r.stderr)
        self.assertEqual(tsv, {})

    def test_retest_accepts_old_format(self):
        r, tsv = self.run_script(MANY, "--retest", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('="・右端で止まる"&CHAR(10)&"・音が鳴る"', tsv["M1-retest1.tsv"])
        self.assertIn("（修正: 右端の判定を直した）", tsv["M1-retest1.tsv"])

    def test_empty_result_is_error(self):
        r, _ = self.run_script(PLAN.replace("ステージ 1 が表示される", ""))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("期待結果が空の項目があります: 01", r.stderr)

    def test_two_commands_in_a_step_is_error(self):
        r, _ = self.run_script(PLAN.replace("     cat log.txt\n", "     cat log.txt\n     ls\n"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("コマンドは 1 手順につき 1 行", r.stderr)

    def test_paste_marks_id_by_own_result(self):
        _, tsv = self.run_script(PLAN)
        rows = [l.split("\t") for l in tsv["M1.tsv"].split("\n")]
        self.assertTrue(rows[7][0].startswith('=IF(TRIM(H10)="","⬜",'))  # 最後の手順の行の結果を見る
        self.assertTrue(rows[10][0].startswith('=IF(TRIM(H11)="","⬜",'))
        self.assertTrue(rows[10][0].endswith('&" 02"'))
        self.assertIn("H8:H11", rows[0][10])

    def test_sheet_inputs_and_colors(self):
        reqs = self.sheet()["requests"]
        dropdowns = [r["setDataValidation"]["range"]["startRowIndex"] for r in reqs if "setDataValidation" in r]
        self.assertEqual(dropdowns, [9, 10])  # 期待結果のある行だけ
        rules = [r["addConditionalFormatRule"]["rule"] for r in reqs if "addConditionalFormatRule" in r]
        self.assertEqual(len(rules), 9)  # ○・×・- のそれぞれに、番号・結果・理由
        for rule in rules:
            for rng in rule["ranges"]:
                self.assertEqual((rng["startRowIndex"], rng["endRowIndex"]), (7, 11))


class TestAutoItems(ScriptCase):
    AUTO = textwrap.dedent("""\
        ## 自動確認済み（人間の確認は不要）
        ### A01　左端で止まる（spec 4.1 / AC-4.1-02）
        - 前提: ステージ 1 にいる
        - 操作:
          1. ← を 5 秒押し続ける
          2. 離す
        - 期待結果: キャラクターが画面左端で止まる
        - テスト: `test_AC_4_1_02_left_edge`

        """)
    WITH_AUTO = PLAN.replace("## 再試験の記録", AUTO + "## 再試験の記録")

    def test_listed_below_human_items(self):
        before, after = self.sheet(), self.sheet(self.WITH_AUTO)
        self.assertEqual(before["values"][0][10], after["values"][0][10])  # K 列の数式は、人間の項目だけを読む
        self.assertEqual(before["values"][7:], after["values"][7:len(before["values"])])
        self.assertEqual(after["values"][-1][:9], [
            '="A01"', '="左端で止まる"', '="spec 4.1 / AC-4.1-02"', '="ステージ 1 にいる"',
            '="1. ← を 5 秒押し続ける"&CHAR(10)&"2. 離す"', "", '="キャラクターが画面左端で止まる"',
            '="自動で確認済み"', '="test_AC_4_1_02_left_edge"'])
        dropdowns = lambda d: [r for r in d["requests"] if "setDataValidation" in r]
        self.assertEqual(dropdowns(before), dropdowns(after))
        gray = [r["repeatCell"]["range"] for r in after["requests"] if "repeatCell" in r][-1]
        self.assertEqual(gray["endRowIndex"], len(after["values"]))

    def test_not_in_retest(self):
        _, tsv = self.run_script(self.WITH_AUTO, "--retest", "1")
        self.assertNotIn("A01", tsv["M1-retest1.tsv"])

    def test_missing_test_is_error(self):
        for name in ("", "未作成"):
            r, _ = self.run_script(self.WITH_AUTO.replace("`test_AC_4_1_02_left_edge`", name))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("「テスト」がありません", r.stderr)

    def test_old_table_is_ignored(self):
        old = "## 自動確認済み（人間の確認は不要）\n| 仕様 | 内容 | テスト |\n|---|---|---|\n| spec 4.1 | x | `t` |\n\n## 再試験の記録"
        self.assertEqual(self.sheet(PLAN.replace("## 再試験の記録", old))["values"], self.sheet()["values"])


def item(no, steps, cont="", pre="タイトル画面にいる"):
    lines = [f"### {no}　項目{no}（spec 2.1）", f"- 前提: {pre}", "- 操作:"]
    lines += [f"  {i}. {s}" for i, s in enumerate(steps, 1)]
    lines += [f"- 続き: {cont}"] * bool(cont) + [f"- 期待結果: 結果{no}", "- 結果:", "- コメント:", ""]
    return "\n".join(lines)


def plan(*items):
    return ("# M1 試験項目書\n\n## 人間が確認する項目\n\n" + "\n".join(items)
            + "\n## 再試験の記録\n### 第 1 回\n- 02　修正内容: 直した\n\n### 第 2 回\n- 01　修正内容: 直した\n- 02　修正内容: 直した\n")


class TestContinuation(ScriptCase):
    def rows(self, *items, args=()):
        d = self.sheet(plan(*items), *args)
        return [(r[0], r[3], r[4], r[6]) for r in d["values"][7:] if r[4]]

    def test_omits_done_steps(self):
        rows = self.rows(item("01", ["A", "B"]), item("02", ["A", "B", "C"], "手順 2 まで"))
        self.assertEqual(rows[2:], [('="02"', '="【01 の続き】そのまま続ける（手順 1〜2 は 01 で実施済み）"', '="3. C"', '="結果02"')])

    def test_omits_partial_overlap(self):
        rows = self.rows(item("01", ["A", "B", "C"]), item("02", ["A", "B", "D"], "手順 1 まで"))
        self.assertIn("（手順 1 は 01 で実施済み）", rows[3][1])
        self.assertEqual([r[2] for r in rows[3:]], ['="2. B"', '="3. D"'])

    def test_all_steps_done(self):
        rows = self.rows(item("01", ["A"]), item("02", ["A"], "手順 1 まで"))
        self.assertEqual(rows[1][2:], ('="（操作なし。01 を終えた状態で確かめる）"', '="結果02"'))

    def test_restart_keeps_steps(self):
        rows = self.rows(item("01", ["A", "B"]), item("02", ["A", "C"], "最初から"))
        self.assertTrue(rows[2][1].startswith('="【最初から】'))
        self.assertIn("タイトル画面にいる", rows[2][1])
        self.assertEqual([r[2] for r in rows[2:]], ['="1. A"', '="2. C"'])

    def test_chain(self):
        rows = self.rows(item("01", ["A"]), item("02", ["A", "B"], "手順 1 まで"), item("03", ["A", "B", "C"], "手順 2 まで"))
        self.assertEqual([r[2] for r in rows], ['="1. A"', '="2. B"', '="3. C"'])
        self.assertIn("【02 の続き】", rows[2][1])

    def assert_error(self, message, *items):
        r, _ = self.run_script(plan(*items))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(message, r.stderr)

    def test_errors(self):
        first = item("01", ["A", "B"])
        self.assert_error("02: 直前の 01 と手順 1 まで同じ", first, item("02", ["A", "C"]))
        self.assert_error("同じ手順は 1 個", first, item("02", ["A", "C"], "手順 2 まで"))
        self.assert_error("同じ手順は 0 個", first, item("02", ["A", "B"], "手順 2 まで", pre="ステージ 1 にいる"))
        self.assert_error("「続き」は「手順 N まで」か「最初から」と書く", first, item("02", ["A", "B"], "01 から"))

    def test_different_precondition_needs_nothing(self):
        rows = self.rows(item("01", ["A"]), item("02", ["A"], pre="ステージ 1 にいる"))
        self.assertEqual(rows[1][1], '="ステージ 1 にいる"')

    def test_retest(self):
        items = item("01", ["A"]), item("02", ["A", "B"], "手順 1 まで")
        alone = self.rows(*items, args=("--retest", "1"))
        self.assertEqual([r[2] for r in alone], ['="1. A"', '="2. B"'])
        self.assertEqual(alone[0][1], '="タイトル画面にいる"')
        both = self.rows(*items, args=("--retest", "2"))
        self.assertEqual([r[2] for r in both], ['="1. A"', '="2. B"'])
        self.assertIn("【01 の続き】", both[1][1])
        old = self.rows(item("01", ["A"]), item("02", ["A", "B"]), args=("--retest", "2"))
        self.assertEqual(len(old), 3)


if __name__ == "__main__":
    unittest.main()
