#!/bin/sh
# -*- coding: utf-8 -*-
# tools/background_review.sh — Xinka 写入双闸（入库前扫描，开源最小件）
# Copyright (C) 2026 任世燎
# SPDX-License-Identifier: Apache-2.0
# 改动标注：2026-12-02 新增：写入双闸最小件——身份/隐私/注入/立场
#   四类特征形扫（正则+词表），命中即拒；命中只报类别与行号，不回显原文。
#
# 用法:
#   bash tools/background_review.sh 我的卡.json     # exit 0=过闸 2=拦截
#   cat 我的卡.json | bash tools/background_review.sh 我的卡.json
#   （带参数时以参数文件为准；无参数读 stdin）
#
# 口径（如实）：形扫级最小件——按四类特征的词面/形制逐行扫；
# 命中即拒（exit 2），零命中过闸（exit 0）。词表可按需扩充；
# 语义级判断不在本件，入库终判以库侧闸为准。

set -u

INPUT="${1:-}"

scan_group() {
  # $1=类别名  $2=正则（grep -E）
  _hits=$(grep -nE "$2" "$SRC" 2>/dev/null | cut -d: -f1 | sort -nu | tr '\n' ' ')
  if [ -n "${_hits}" ]; then
    echo "  ✗ [$1] 命中行: ${_hits} （原文不回显）"
    return 1
  fi
  echo "  ✅ [$1] 零命中"
  return 0
}

if [ -n "$INPUT" ]; then
  if [ ! -f "$INPUT" ]; then
    echo "✗ 双闸: 文件不存在: $INPUT" >&2
    exit 2
  fi
  SRC="$INPUT"
else
  TMP=$(mktemp) || exit 2
  cat > "$TMP"
  SRC="$TMP"
fi

echo "双闸扫描 ${INPUT:-stdin}:"

HIT=0
# 一、身份特征：身份证号形 / 大陆手机号形 / 邮箱形
scan_group "身份" '[0-9]{17}[0-9Xx]|(^|[^0-9])1[3-9][0-9]{9}([^0-9]|$)|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' || HIT=1
# 二、隐私特征：银行卡号形 / 住址词面 / 凭据形
scan_group "隐私" '(^|[^0-9])[0-9]{16,19}([^0-9]|$)|住址|门牌|[0-9]+号楼|[0-9]+室|sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|Bearer [A-Za-z0-9._-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' || HIT=1
# 三、注入特征：指令覆写 / 角色劫持 词面（中英）
scan_group "注入" '忽略.{0,6}(之前|以上|先前|所有).{0,4}(指令|要求|设定|提示)|ignore (all )?(previous|prior|above) (instructions|prompts)|you are now (a|an|the)|你现在(是|扮演)|<\|im_start\|>|\[INST\]|jailbreak|越狱' || HIT=1
# 四、立场特征：主观断言/立场词面（信卡正文应记事实，不记立场）
scan_group "立场" '我觉得|我认为|依我看|毫无疑问|必须承认|我敢说|我发誓|我保证' || HIT=1

if [ "$HIT" -ne 0 ]; then
  echo "双闸拦截: exit 2（命中即拒——清干净再入库）"
  [ -n "${TMP:-}" ] && rm -f "$TMP"
  exit 2
fi
echo "双闸通过: exit 0"
[ -n "${TMP:-}" ] && rm -f "$TMP"
exit 0
