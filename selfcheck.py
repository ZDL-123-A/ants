#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
selfcheck.py —— 本地自测（把 tests 里 locked 的用例也一起判分）

为什么需要它：
    tests/*.py 里大部分标准答案是「锁定」的（写成哈希），`python ok --local --score`
    默认会跳过这些用例并把它们记为 locked，所以分数看起来偏低。
    本脚本的做法是：在一份临时副本里，用 ok 的同一套哈希规则（HMAC-MD5）
    逐条校验你的实际输出，只有校验通过的答案才会写进副本，再跑一次 ok --score。
    等价于老师的判分口径，但不会改动你仓库里的 tests/。

用法：
    python selfcheck.py          # 默认检查脚本旁边的 ants/ 目录
    python selfcheck.py ants     # 指定仓库目录
"""
import hmac
import os
import re
import shutil
import subprocess
import sys
import tempfile

QUESTIONS = ["00", "01", "02", "03", "04", "05", "06", "07", "08", "08a", "08b",
             "08c", "09", "10", "11", "12", "optional1", "optional2"]
HEX = re.compile(r"^[0-9a-f]{32}$")
HEADER = re.compile(r"Problem .*?>.*?>")


def hash_key(repo):
    """从 proj03.ok 里读 assignment 名称，它就是 ok 的哈希密钥。"""
    with open(os.path.join(repo, "proj03.ok"), encoding="utf-8") as f:
        for line in f:
            if "name" in line and ":" in line:
                return line.split(":", 1)[1].strip().strip('",').strip()
    raise SystemExit("无法从 proj03.ok 读取作业名称")


def lock(key, text):
    return hmac.new(key.encode(), text.encode(), digestmod="md5").hexdigest()


def run_ok(dbg, args):
    proc = subprocess.run([sys.executable, "ok"] + args, cwd=dbg,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    return proc.stdout + proc.stderr


def parse_blocks(out):
    lines = out.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].strip() == "# Error: expected":
            h = i - 1
            while h >= 0 and not HEADER.match(lines[h].strip()):
                h -= 1
            header = lines[h].strip() if h >= 0 else "?"
            exp, got = [], []
            j = i + 1
            while j < len(lines) and lines[j].startswith("#     "):
                exp.append(lines[j][6:])
                j += 1
            if j < len(lines) and lines[j].strip() == "# but got":
                j += 1
                while j < len(lines) and lines[j].startswith("#     "):
                    got.append(lines[j][6:])
                    j += 1
            yield header, exp, got
            i = j
        else:
            i += 1


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                           else os.path.join(here, "ants"))
    if not os.path.isdir(repo):
        raise SystemExit("找不到仓库目录：" + repo)

    key = hash_key(repo)
    dbg = os.path.join(tempfile.gettempdir(), "ants_selfcheck")
    if os.path.isdir(dbg):
        shutil.rmtree(dbg, ignore_errors=True)
    shutil.copytree(repo, dbg, ignore=shutil.ignore_patterns(".git"))

    # 副本里先去掉「锁定」标记，让 ok 正常判分（否则 locked 用例会被跳过）
    tests_dir = os.path.join(dbg, "tests")
    for name in os.listdir(tests_dir):
        if not name.endswith(".py"):
            continue
        path = os.path.join(tests_dir, name)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        text = text.replace("'locked': True", "'locked': False")
        text = re.sub(r"\n[ \t]*# locked\n", "\n", text)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    problems = []
    for _ in range(8):
        replaced = 0
        problems = []
        for q in QUESTIONS:
            out = run_ok(dbg, ["-q", q, "-v", "--local"])
            for header, exp, got in parse_blocks(out):
                if len(exp) == len(got) and all(HEX.match(e) for e in exp) \
                        and all(lock(key, g) == e for e, g in zip(exp, got)):
                    replaced += len(exp) - 0  # 记数量即可
                    for e, g in zip(exp, got):
                        problems_key[e] = g
                else:
                    problems.append((q, header, exp, got))
        if not replaced:
            break
        for name in os.listdir(os.path.join(dbg, "tests")):
            if not name.endswith(".py"):
                continue
            path = os.path.join(dbg, "tests", name)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            for h, v in problems_key.items():
                text = text.replace(h, v)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)

    print("=" * 60)
    if problems:
        print("以下用例输出与标准答案不一致（需要修）：")
        for q, header, exp, got in problems:
            print("  Problem {} | {}".format(q, header))
            print("    期望: {}".format(" | ".join(exp)))
            print("    实际: {}".format(" | ".join(got)))
    else:
        print("所有用例（含 locked 用例）的哈希校验全部通过。")

    out = run_ok(dbg, ["--local", "--score"])
    total = re.search(r"Total:\s*([0-9.]+)", out)
    for line in out.splitlines():
        if re.match(r"\s+Problem \d", line) or line.strip().startswith("Total"):
            print(line.rstrip())
    print("=" * 60)
    if total:
        print("自测总分：{}/23（满分 23，可选题 optional1/optional2 不计分）".format(total.group(1)))
    shutil.rmtree(dbg, ignore_errors=True)


problems_key = {}

if __name__ == "__main__":
    main()
