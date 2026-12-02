#!/bin/sh
# -*- coding: utf-8 -*-
# tools/xinka_freshness_watch.sh — Xinka 保鲜看门（开源最小件）
# Copyright (C) 2026 任世燎
# SPDX-License-Identifier: Apache-2.0
# 改动标注：2026-12-02 新增：保鲜看门最小件——绿静默、红才报
#   （红=卡已过期须复核，或卡文件不可解析）。
#
# 用法:
#   bash tools/xinka_freshness_watch.sh [卡目录]    # 缺省 cards/；绿静默，红才报
#
# 口径（如实）：绿（含临期）静默 exit 0；红才报 exit 1——
# 红 = 有过期卡（freshness_until 已过、须复核降级）或不可解析卡文件。
# 过期/临期全量清单用 tools/xinka_pipeline.py scan 卡目录/ 查。

set -u

DIR="${1:-cards}"
ROOT=$(cd "$(dirname "$0")/.." && pwd)

if [ ! -d "${DIR}" ]; then
  echo "✗ 保鲜看门: 卡目录不存在: ${DIR}" >&2
  exit 1
fi
DIR=$(cd "${DIR}" && pwd)   # 先归绝对路径——scan 在仓库根下跑，相对目录不失位

OUT=$(cd "$ROOT" && python3 tools/xinka_pipeline.py scan "$DIR" 2>&1) || {
  echo "$OUT"
  echo "✗ 保鲜看门: 扫描器异常（红）"
  exit 1
}

SUMMARY=$(printf '%s\n' "$OUT" | head -n 1)
EXPIRED=$(printf '%s\n' "$SUMMARY" | sed -n 's/.*过期 \([0-9][0-9]*\).*/\1/p')
BAD=$(printf '%s\n' "$SUMMARY" | sed -n 's/.*不可解析 \([0-9][0-9]*\).*/\1/p')
EXPIRED="${EXPIRED:-0}"
BAD="${BAD:-0}"

if [ "$EXPIRED" -gt 0 ] || [ "$BAD" -gt 0 ]; then
  printf '%s\n' "$OUT"
  echo "✗ 保鲜看门: 红（过期 ${EXPIRED} · 不可解析 ${BAD}）——须复核降级，exit 1"
  exit 1
fi

# 绿（含临期）：静默
exit 0
