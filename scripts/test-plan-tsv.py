#!/usr/bin/env python3
"""試験項目書（docs/test-plans/M{n}.md）から、Google Sheets に貼り付ける TSV を作る。

使い方:
  python3 scripts/test-plan-tsv.py docs/test-plans/M3.md              # → docs/test-plans/M3.tsv
  python3 scripts/test-plan-tsv.py docs/test-plans/M3.md --retest 2   # → docs/test-plans/M3-retest2.tsv

人間は TSV の中身をコピーして、新しいスプレッドシートの A1 に貼り付ける。
結果を記入すると、J 列に PR コメントにそのまま貼れる文面が数式で組み立てられる。

TSV の決まり（このスクリプトを使えない場合に手で作るときも守る）:
  - Claude が書く文字列のセルは、すべて ="..." の数式にする（"01" が 1 に、"1/2" が日付に変わるのを防ぐ）
  - セルの中にタブと改行を入れない
  - 人間が記入するセル（判定・指示・感触・結果・理由）は空にする
"""
import argparse
import re
import sys
from pathlib import Path

FIRST_ITEM_ROW = 8  # 項目の 1 行目（7 行目が見出し）


def text(s):
    """文字列を、Sheets がそのまま文字として表示する数式にする。"""
    s = re.sub(r"[\t\r\n]+", " ", s).strip()
    if not s:
        return ""
    return '="' + s.replace('"', '""') + '"'


def section(lines, title_prefix):
    """`## {title_prefix}` で始まる節の本文の行を返す。"""
    out, inside = [], False
    for line in lines:
        if line.startswith("## "):
            inside = line[3:].startswith(title_prefix)
            continue
        if inside:
            out.append(line)
    return out


def strip_comments(lines):
    joined = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)
    return joined.split("\n")


def parse_items(lines):
    """「人間が確認する項目」の各項目を {id, title, spec, 前提, 操作, 期待結果} で返す。"""
    items, cur, key = [], None, None
    for line in strip_comments(section(lines, "人間が確認する項目")):
        m = re.match(r"^###\s*(\d+)[\s　]+(.*)$", line)
        if m:
            title = m.group(2).strip()
            spec = ""
            sm = re.match(r"^(.*?)[（(]\s*(spec[^）)]*)[）)]\s*$", title)
            if sm:
                title, spec = sm.group(1).strip(), sm.group(2).strip()
            cur = {"id": m.group(1).zfill(2), "title": title, "spec": spec,
                   "前提": "", "操作": "", "期待結果": ""}
            items.append(cur)
            key = None
            continue
        if cur is None:
            continue
        m = re.match(r"^-\s*(前提|操作|期待結果|結果|コメント)\s*[:：]\s*(.*)$", line)
        if m:
            key = m.group(1) if m.group(1) in ("前提", "操作", "期待結果") else None
            if key:
                cur[key] = m.group(2).strip()
            continue
        # 箇条書きの続き（字下げされた行）は、直前の欄に足す
        if key and line.startswith((" ", "\t")) and line.strip():
            cur[key] = (cur[key] + " / " + line.strip().lstrip("-*0123456789. ").strip()).strip(" /")
    return items


def parse_feel(lines):
    out = []
    for line in strip_comments(section(lines, "感触の確認")):
        s = line.strip().lstrip("-*").strip()
        if s:
            out.append(s)
    return out


def parse_retest(lines, round_no):
    """「再試験の記録」の第 N 回の対象を {id: 修正内容} で返す。"""
    targets, inside = {}, False
    for line in strip_comments(section(lines, "再試験の記録")):
        m = re.match(r"^###\s*第\s*(\d+)\s*回", line)
        if m:
            inside = int(m.group(1)) == round_no
            continue
        if not inside:
            continue
        m = re.match(r"^-\s*(?:M\d+-)?(\d+)[\s　]+修正内容\s*[:：]\s*(.*)$", line)
        if m:
            targets[m.group(1).zfill(2)] = m.group(2).strip()
    return targets


def report_formula(last_row):
    """J1 に置く、PR コメントの文面を組み立てる数式。

    記入漏れや読めない記号があるときは、/approve か /revise で始まらない「※」の行だけを出す。
    そのまま貼られても、Claude は承認や差し戻しとして扱わない。
    """
    rng = lambda col: f"{col}{FIRST_ITEM_ROW}:{col}{last_row}"
    return (
        "=ARRAYFORMULA(LET("
        f"id,{rng('A')},"
        f"r,TRIM({rng('G')}),"
        f'why,TRIM(SUBSTITUTE({rng("H")},CHAR(10)," ")),'
        "cmd,TRIM(B3),"
        'ok,REGEXMATCH(r,"^[○oO〇]$"),'
        'valid,REGEXMATCH(r,"^[○oO〇×xX✕\\-ー－]$"),'
        'blank,r="",'
        "unreadable,(NOT(valid))*(NOT(blank))=1,"
        'nowhy,(NOT(ok))*valid*(why="")=1,'
        "errs,VSTACK("
        'IF(OR(cmd="/approve",cmd="/revise"),"","※ B3 に /approve か /revise を書いてください"),'
        'IF(COUNTIF(blank,TRUE)=0,"","※ 結果が空の項目: "&TEXTJOIN(", ",TRUE,IFERROR(FILTER(id,blank),""))),'
        'IF(COUNTIF(unreadable,TRUE)=0,"","※ 結果の記号が読めない項目: "&TEXTJOIN(", ",TRUE,IFERROR(FILTER(id,unreadable),""))),'
        'IF(COUNTIF(nowhy,TRUE)=0,"","※ 理由が空の項目: "&TEXTJOIN(", ",TRUE,IFERROR(FILTER(id,nowhy),"")))'
        "),"
        'nerr,COUNTIF(errs,"※*"),'
        "body,VSTACK("
        "cmd,"
        'TRIM(SUBSTITUTE(B4,CHAR(10)," ")),'
        'IFERROR(FILTER(id&" "&r&" "&why,NOT(ok)),""),'
        '"他は○",'
        'IF(TRIM(B5)="","","感触: "&TRIM(SUBSTITUTE(B5,CHAR(10)," ")))'
        "),"
        "all,VSTACK(errs,body),"
        "keep,VSTACK(IF(LEN(errs)>=0,nerr>0),IF(LEN(body)>=0,nerr=0)),"
        'FILTER(all,keep,all<>"")'
        "))"
    )


def build_rows(title, items, feel, retest_round=None, fixes=None):
    last_row = FIRST_ITEM_ROW + len(items) - 1
    rows = [
        [text(title), "", "", "", "", "", "", "", "", report_formula(last_row)],
        [text("記入方法: B3〜B5 と G・H 列を記入する。J1 を選び Ctrl+Shift+↓ で J 列の文面を選択してコピーし、PR にコメントとして貼り付ける")],
        [text("判定"), "", text("← /approve（承認）か /revise（差し戻し）を書く")],
        [text("指示"), "", text("← /revise のとき、直してほしいことを書く（任意）")],
        [text("感触"), "", text("← 手触り・テンポ・見た目の感想（任意。下の「感触の確認」の問いも参考に）")],
        [],
        [text(h) for h in ("ID", "確認する内容", "仕様", "前提", "操作", "期待結果", "結果", "理由")],
    ]
    for it in items:
        content = it["title"]
        if fixes and it["id"] in fixes:
            content += f"（修正: {fixes[it['id']]}）"
        rows.append([text(it["id"]), text(content), text(it["spec"]),
                     text(it["前提"]), text(it["操作"]), text(it["期待結果"]), "", ""])
    rows.append([])
    rows.append([text("結果の記号: ○ 期待結果のとおり / × 期待結果と違った / - 確認できなかった（試さなかったときは - にして理由に「未実施」）")])
    rows.append([text("× と - には理由を書く。期待結果と違っても良いと感じたら × にして「こちらの方が良い」と書く")])
    if feel and retest_round is None:
        rows.append([])
        rows.append([text("感触の確認（答えは B5 に書く）")])
        rows.extend([[text(q)] for q in feel])
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("plan", type=Path, help="docs/test-plans/M{n}.md")
    ap.add_argument("--retest", type=int, metavar="N", help="再試験の第 N 回の対象だけを出力する")
    args = ap.parse_args()

    lines = args.plan.read_text(encoding="utf-8").splitlines()
    heading = next((l[2:].strip() for l in lines if l.startswith("# ")), args.plan.stem)
    items = parse_items(lines)
    if not items:
        sys.exit(f"{args.plan}: 「人間が確認する項目」に項目が見つかりません")

    fixes = None
    title = heading
    out = args.plan.with_suffix(".tsv")
    if args.retest is not None:
        fixes = parse_retest(lines, args.retest)
        if not fixes:
            sys.exit(f"{args.plan}: 再試験の第 {args.retest} 回に対象の項目が見つかりません")
        missing = sorted(set(fixes) - {it["id"] for it in items})
        if missing:
            sys.exit(f"{args.plan}: 再試験の対象 {', '.join(missing)} が項目にありません")
        items = [it for it in items if it["id"] in fixes]
        title = f"{heading}（再試験 第 {args.retest} 回）"
        out = args.plan.with_name(f"{args.plan.stem}-retest{args.retest}.tsv")

    rows = build_rows(title, items, parse_feel(lines), args.retest, fixes)
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write("\t".join(row).rstrip("\t") + "\n")
    print(out)


if __name__ == "__main__":
    main()
