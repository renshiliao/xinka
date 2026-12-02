#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xinka_pipeline.py — 信卡自动收录流水线（Xinka 0.1）

用法:
  python3 xinka_pipeline.py run request.json [--out DIR] [--online]
  python3 xinka_pipeline.py scan DIR          # 保鲜期扫描（临期/过期清单）

request.json 结构（单条或列表均可）:
[
  {
    "claim": "断言句（不可再拆而保持语义完整的最小命题）",
    "sources": ["https://...", "https://...", "https://..."],   # ≥3 独立源
    "position": "product/projector/xgimi/market-share",          # 树内坐标
    "trust_level": "verified",        # 缺省: sources≥3 → verified, 否则 pending
    "freshness_years": 2,             # 缺省 2
    "collected_at": "2026-10-03T12:30:00Z"   # 缺省: 当前时刻
  }
]

sources 条目可为 URL 字符串，或 {url, tier, note} 对象：
  note = first-party 申报依据（键名正案，与 schema/xinka-0.2.schema.json 同刀）；
  旧键 first_party_note = 入料兼容别名——接受并归一为 note 后出厂（禁静默丢），
  两键同现且值不一致 = 显式报错。卡面（schema 形制）只认 note。

落盘语义（先到先得、冲突显式）：目标卡文件用 O_EXCL 语义原子建目——
先到者落盘，后到者拿显式冲突回执（REJECTED(slug冲突)），绝不静默覆盖；
索引追加走锁内读-改-写，并发双跑不互抹条目。

崩溃语义与恢复法（X6 修刺 2026-12-03）：写序=落盘→登记索引，两步之间崩溃会留下
「卡已落盘、索引无记」的孤儿卡（卡↔索引撕裂中间态）。恢复法两条——
1) 重跑同请求即自动收编：碰撞时先辨孤儿（目标文件在盘但索引无记），孤儿卡过校验器
   且业务身位相同（claim/source_url/trust_level/position 同——时戳类字段每次生成
   本就不同，不作比对）→ 收编进索引，回执 OK(崩溃恢复·孤儿卡收编)，不永久卡死；
2) 孤儿卡与本次不同身位/不过检 → 显式回执 REJECTED(孤儿卡待处置)＋处置指令
   （核对后删除孤儿卡重交，或人工登记后改 position 重交），不静默死锁；
   同身位且已在索引 = 真先到先得冲突，照旧显式拒。
   每轮流水线收尾自检孤儿卡并列出（不静默）。

流水线六步: 补全 → 独立性预检(R8) → 时间理顺 → 生成卡 → 过校验器(R1-R7) → 入库+登记索引
抓取边界：源抓取只走公网（http/https 且解析地址全公网）——内网/环回/保留段拒，
见 xinka_evidence.check_url_allowed。
零依赖（stdlib only）· Created by Ren Shiliao（任世燎）
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "xinka_check.py")
sys.path.insert(0, HERE)
try:
    import xinka_evidence as ev
except ImportError:
    ev = None


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_rfc3339(v):
    """RFC 3339 -> aware datetime（容忍 Z 与 +08:00 偏移；非法抛 ValueError）"""
    if not isinstance(v, str) or not re.search(r"(Z|[+-]\d{2}:\d{2})$", v.strip()):
        raise ValueError(f"非 RFC 3339 时间（须带时区）: {v!r}")
    dt = datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError(f"非 RFC 3339 时间（须带时区）: {v!r}")
    return dt


def slug(pos):
    # BUG-10 修复：保留大小写；'/'→'__'、非法字符→'_'（合法 position 不含 '_'，两级映射无歧义，防 a/b 与 a_b 碰撞）
    s = re.sub(r"[^A-Za-z0-9\-/\.]+", "_", str(pos))
    return s.replace("/", "__").strip("_")


def domain(url):
    # BUG-7 修复：lstrip("www.") 按字符集剥离会剥坏 wiley.com 等——只按前缀剥
    # X4（2026-12-03）：startswith+切片——3.8 兼容写法，不用 3.9+ API
    try:
        d = urllib.parse.urlparse(url).netloc.lower()
    except Exception:
        return ""
    return d[4:] if d.startswith("www.") else d


def normalize_source(s):
    """源条目键名归一（X1）：正案 note；旧键 first_party_note 是入料兼容别名——
    接受并归一为 note（禁静默丢）；两键同现且值不一致 = 显式报错（不猜、不择一）。
    返回 (归一条目|None, 错误|None)。"""
    if not isinstance(s, dict):
        return s, None
    note, alias = s.get("note"), s.get("first_party_note")
    if note is not None and alias is not None and note != alias:
        return None, ("R9 源注键名分叉：note 与 first_party_note 同现且值不一致——"
                      "键名正案 note（first_party_note 只是入料兼容别名），请择一后重交")
    note = note if note is not None else alias
    out = {"url": s.get("url", ""), "tier": s.get("tier")}
    if note is not None:
        out["note"] = note
    return out, None


def independence_check(sources, trust_level):
    """R8 独立性预检: 源须互不相同；verified 须 ≥2 个独立域名（防伪互证雏形）"""
    issues = []
    if len(set(sources)) != len(sources):
        issues.append("R8 源列表有重复 URL")
    domains = [domain(u) for u in sources]
    uniq = set(d for d in domains if d)
    if trust_level == "verified":
        if len(sources) < 3:
            issues.append("R8 verified 须 ≥3 源")
        if len(uniq) < 2:
            issues.append(f"R8 三源同域名({','.join(uniq)})=疑似转载互抄，不算独立互证")
    return issues


def online_check(urls):
    """--online: HEAD 探活（4xx/5xx/超时=警示，不作为硬拦——网况会抖）
    X5：先过抓取边界闸——内网/非法 scheme 不探活（探活也是抓取面）。"""
    warns = []
    import urllib.request
    for u in urls:
        if ev is not None:
            reason = ev.check_url_allowed(u)
            if reason:
                warns.append(f"R8 源探活跳过（抓取边界·只抓公网）: {u}")
                continue
        try:
            req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "xinka-pipeline/0.1"})
            with urllib.request.urlopen(req, timeout=8) as r:
                if r.status >= 400:
                    warns.append(f"R8 源不可达(HTTP {r.status}): {u}")
        except Exception as e:
            warns.append(f"R8 源探活失败({type(e).__name__}): {u}")
    return warns


def bind_evidence(item, card):
    """R10 引文绑定 + R9 源分级 + 可达硬拦 + 快照（v0.2 全链）。

    返回 (errors, notes)。errors 非空 = 卡不过。
    """
    errors, notes = [], []
    if ev is None:
        return ["R10 xinka_evidence 模块缺失——无法完成引文绑定"], []
    sources = item.get("sources", [])
    # ① 可达硬拦 + 抓正文（每源只抓一次）
    texts = {}
    for s in sources:
        url = s["url"] if isinstance(s, dict) else s
        try:
            texts[url] = ev.fetch_text(url)
        except Exception as e:
            if isinstance(e, getattr(ev, "FetchBlocked", ())):
                errors.append(f"R10 抓取边界拦下——只抓公网（内网/非法 scheme 拒）: {url}")
            else:
                errors.append(f"R10 源不可达（{type(e).__name__}）——硬拦: {url}")
    if errors:
        return errors, notes
    # ② 引文绑定（quote 可在 item 顶层=主证源，或每源带 quote）
    quotes = item.get("quotes", [])
    if not quotes and item.get("quote"):
        quotes = [{"url": sources[0]["url"] if isinstance(sources[0], dict) else sources[0],
                   "quote": item["quote"]}]
    evidence = []
    for q in quotes:
        url = q["url"]
        if url not in texts:
            errors.append(f"R10 引文源不在 sources 内: {url}")
            continue
        b = ev.bind_quote(url, q["quote"], fetched_text=texts[url])
        if not b["ok"]:
            errors.append(f"R10 引文绑定失败: {b['reason']}（{url}）")
        evidence.append({k: b[k] for k in ("url", "quote", "sha256", "fetched_at")})
    if not evidence:
        errors.append("R10 未提供任何引文（item.quote 或 item.quotes）——v0.2 卡必须引文绑定")
    # ③ R9 源分级（机器核验+归一）——键名正案 note（X1 修刺 2026-12-03）：
    #    旧键 first_party_note 是入料兼容别名，接受并归一为 note（禁静默丢）；
    #    两键同现且值不一致 = 显式报错。卡面只落 note。
    norm_sources = []
    for s in sources:
        ns, key_err = normalize_source(s)
        if key_err:
            errors.append(key_err)
            continue
        if isinstance(ns, dict):
            tier, err = ev.classify_tier(ns.get("url", ""), ns.get("tier"), ns.get("note") or "")
            if err:
                errors.append(err)
            rec = {"url": ns.get("url", ""), "tier": tier}
            if ns.get("note"):
                rec["note"] = ns["note"]
            norm_sources.append(rec)
        else:
            tier, _ = ev.classify_tier(ns, None)
            norm_sources.append({"url": ns, "tier": tier})
    # ④ 快照存档（尽力而为，失败只记不拦）
    snaps = {}
    for s in norm_sources:
        snap = ev.snapshot(s["url"])
        if snap:
            snaps[s["url"]] = snap
        else:
            notes.append(f"快照存档失败（不影响过卡）: {s['url']}")
    if snaps:
        notes.append(f"archive.org 快照 {len(snaps)}/{len(norm_sources)} 成功")
    card["xinka_version"] = "0.2"
    card["verification"]["sources"] = norm_sources
    card["evidence"] = evidence
    if snaps:
        card["snapshots"] = snaps
    return errors, notes


def build_card(item, index):
    sources = item.get("sources", [])
    src_urls = [s["url"] if isinstance(s, dict) else s for s in sources]
    trust = item.get("trust_level") or ("verified" if len(src_urls) >= 3 else "pending")
    collected = item.get("collected_at") or now_iso()
    # BUG-9 修复：claim 缺失/时间非 RFC3339/年限非数——抛 ValueError 由上层转校验错误，不裸崩
    if "claim" not in item:
        raise ValueError("缺 claim 字段")
    try:
        years = float(item.get("freshness_years", 2))
    except (TypeError, ValueError):
        raise ValueError(f"freshness_years 非法: {item.get('freshness_years')!r}")
    try:
        t0 = parse_rfc3339(collected)
    except ValueError:
        raise ValueError(f"collected_at 非 RFC 3339: {collected!r}")
    fresh = (t0 + timedelta(days=365 * years)).strftime("%Y-%m-%dT%H:%M:%SZ")
    card = {
        # 2026-12-02 修件二批：三个造卡口统一出厂形——0.1 形 + card_type（默认 knowledge），
        # 产出必过自家校验器（无引文绑定不冒充 0.2+；要绑定档走 evidence 后升版）
        "xinka_version": "0.1",
        "card_type": item.get("card_type", "knowledge"),
        "claim": item["claim"],
        "source_url": src_urls[0] if src_urls else "",
        "collected_at": collected,
        "trust_level": trust,
        "freshness_until": fresh,
        "position": item["position"],
        "verification": {
            "method": "three-source cross-check" if trust == "verified" else "single/partial source",
            "sources": src_urls,
            "checked_at": now_iso() if trust == "verified" else None,
        },
    }
    return card


def run_check(card_path):
    """过校验器 R1-R7: 返回 (ok, 输出)"""
    r = subprocess.run([sys.executable, CHECKER, card_path],
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def _read_index(out_dir):
    """索引现值（缺失/坏=空表）。"""
    index_path = os.path.join(out_dir, "cards_index.json")
    if not os.path.exists(index_path):
        return []
    try:
        return json.load(open(index_path, encoding="utf-8"))
    except Exception:
        return []


def _update_index(out_dir, entry):
    """索引追加（X3 落盘语义）：锁内读-改-写——并发双跑不互抹条目。
    锁用 O_EXCL 预占；烂锁（>60s）兜底拆除；等锁超时 5s 放行（如实降级，不挂死）。"""
    index_path = os.path.join(out_dir, "cards_index.json")
    lock = index_path + ".lock"
    deadline = time.time() + 5
    got = False
    while time.time() < deadline:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            got = True
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock) > 60:
                    os.remove(lock)
                    continue
            except OSError:
                pass
            time.sleep(0.05)
    try:
        data = _read_index(out_dir)
        data.append(entry)
        tmp = "%s.tmp.%d" % (index_path, os.getpid())
        json.dump(data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        os.replace(tmp, index_path)
    finally:
        if got:
            try:
                os.remove(lock)
            except OSError:
                pass


def _index_has_file(out_dir, basename):
    """索引里是否已登记该卡件名。"""
    return any(e.get("file") == basename for e in _read_index(out_dir))


def _same_identity(orphan, card):
    """孤儿卡与本次卡业务身位是否相同（X6）：claim/source_url/trust_level/position 同——
    时戳类字段（collected_at/freshness/checked_at/fetched_at）每次生成本就不同，不作比对。"""
    return all(orphan.get(k) == card.get(k)
               for k in ("claim", "source_url", "trust_level", "position"))


def _orphan_receipt(out_dir, fn, card):
    """孤儿卡碰撞处置（X6）：同身位且过检→收编进索引（崩溃恢复）；
    否则给带恢复指令的显式回执。返回 (status, notes, recovered(bool))。"""
    base = os.path.basename(fn)
    try:
        orphan = json.load(open(fn, encoding="utf-8"))
    except Exception as e:
        return ("REJECTED(孤儿卡待处置)",
                ["目标文件已落盘但索引无记（疑似崩溃中间态），且卡件不可解析（%s）——"
                 "处置法：核对后删除孤儿卡 %s 再重交本单（本口不代删）" % (type(e).__name__, base)],
                False)
    if not _same_identity(orphan, card):
        return ("REJECTED(孤儿卡待处置)",
                ["目标文件已落盘但索引无记（疑似崩溃中间态），与本次卡身位不同（claim/source_url"
                 "/trust_level/position 不全同）——处置法二选一：核对后删除孤儿卡 %s 重交本单，"
                 "或人工登记 %s 进 cards_index.json 后改 position 重交（本口不代删）" % (base, base)],
                False)
    ok, out = run_check(fn)
    if not ok:
        return ("REJECTED(孤儿卡待处置)",
                ["目标文件已落盘但索引无记（疑似崩溃中间态），且过不了校验器——"
                 "处置法：删除孤儿卡 %s 后重交（本口不代删）：%s" % (base, out.splitlines()[:2])],
                False)
    _update_index(out_dir, {"position": orphan.get("position"), "file": base,
                            "trust_level": orphan.get("trust_level"),
                            "freshness_until": orphan.get("freshness_until"),
                            "collected_at": orphan.get("collected_at"),
                            "registered": now_iso()})
    return ("OK(崩溃恢复·孤儿卡收编)",
            ["卡已落盘、索引无记（崩溃中间态）——同身位孤儿收编进索引（不删卡、不重造）"], True)


def _place_card(tmp_fn, fn):
    """原子落盘（X3）：O_EXCL 语义先到先得——存在即显式冲突，绝不静默覆盖。
    硬链建目（内容整块可见，无半截卡）；文件系统不支持硬链时退 O_EXCL 预占直写。
    临时件无论成败都清走。返回 None=落盘成功；str=显式冲突回执文案。"""
    conflict = None
    try:
        os.link(tmp_fn, fn)
    except FileExistsError:
        conflict = "目标文件已存在（先到先得），显式冲突拒绝覆盖: %s" % os.path.basename(fn)
    except OSError:
        # 硬链不可用（文件系统不支持/跨设备）——退 O_EXCL 预占，仍拒覆盖
        try:
            fd = os.open(fn, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            conflict = "目标文件已存在（先到先得），显式冲突拒绝覆盖: %s" % os.path.basename(fn)
        else:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(open(tmp_fn, encoding="utf-8").read())
    os.remove(tmp_fn)
    return conflict


def cmd_run(req_path, out_dir):
    # BUG-9 修复：请求文件缺失/坏 JSON——一行报错不裸崩
    try:
        req = json.load(open(req_path, encoding="utf-8"))
    except FileNotFoundError:
        print(f"✗ 请求文件不存在: {req_path}")
        sys.exit(2)
    except json.JSONDecodeError as e:
        print(f"✗ 请求文件 JSON 解析失败: {e}")
        sys.exit(2)
    items = req if isinstance(req, list) else [req]
    os.makedirs(out_dir, exist_ok=True)

    report = {"total": len(items), "passed": 0, "failed": 0, "warned": 0, "details": []}
    for i, item in enumerate(items, 1):
        entry = {"claim": item.get("claim", "")[:40], "status": "", "notes": []}
        src_urls = [s["url"] if isinstance(s, dict) else s for s in item.get("sources", [])]
        issues = independence_check(src_urls, item.get("trust_level") or ("verified" if len(src_urls) >= 3 else "pending"))
        if issues:
            entry["status"] = "REJECTED(R8)"
            entry["notes"] = issues
            report["failed"] += 1
            report["details"].append(entry)
            print(f"✗ [{i}/{len(items)}] R8 独立性预检拦下: {entry['claim']}…")
            for x in issues:
                print(f"    {x}")
            continue
        try:
            card = build_card(item, i)
        except ValueError as e:
            # BUG-9 修复：请求字段非法转校验错误，不裸崩
            entry["status"] = "REJECTED(请求非法)"
            entry["notes"] = [str(e)]
            report["failed"] += 1
            report["details"].append(entry)
            print(f"✗ [{i}/{len(items)}] 请求非法: {entry['claim'] or '(无claim)'}… — {e}")
            continue
        # v0.2 全链：可达硬拦 + 引文绑定 + 源分级 + 快照
        ev_errors, ev_notes = bind_evidence(item, card)
        if ev_errors:
            entry["status"] = "REJECTED(R9/R10)"
            entry["notes"] = ev_errors
            report["failed"] += 1
            report["details"].append(entry)
            print(f"✗ [{i}/{len(items)}] R9/R10 拦下: {entry['claim']}…")
            for x in ev_errors:
                print(f"    {x}")
            continue
        fn = os.path.join(out_dir, slug(card["position"]) + ".json")
        # BUG-10 修复：先校验后写盘；slug 碰撞拒绝（防好卡被坏卡静默覆盖）；坏卡不入库
        # X3 修刺（2026-12-03）：check-then-write 窗口收口——快路径显式拒照旧，
        # 真闸在落盘那步（_place_card：O_EXCL 原子建目，先到先得、冲突显式回执）
        # X6 修刺（2026-12-03）：碰撞先辨孤儿——卡已落盘、索引无记=崩溃中间态，
        # 同身位收编进索引（重跑即恢复）；异身位给带恢复指令的显式回执，禁永久卡死
        if os.path.exists(fn):
            if not _index_has_file(out_dir, os.path.basename(fn)):
                status, notes, recovered = _orphan_receipt(out_dir, fn, card)
                entry["status"] = status
                entry["notes"] = notes
                if recovered:
                    report["passed"] += 1
                    print(f"↻ [{i}/{len(items)}] 崩溃恢复（孤儿卡收编进索引）: {entry['claim']}…")
                else:
                    report["failed"] += 1
                    print(f"✗ [{i}/{len(items)}] 孤儿卡待处置（显式回执·不永久卡死）: {entry['claim']}…")
                for x in notes:
                    print(f"    {x}")
                report["details"].append(entry)
                continue
            entry["status"] = "REJECTED(slug碰撞)"
            entry["notes"] = [f"目标文件已存在（先到先得），拒绝覆盖: {os.path.basename(fn)}"]
            report["failed"] += 1
            report["details"].append(entry)
            print(f"✗ [{i}/{len(items)}] slug 碰撞拦下: {entry['claim']}…（{os.path.basename(fn)} 已存在）")
            continue
        tmp_fn = "%s.tmp.%d" % (fn, os.getpid())  # 每写者独有临时件——并发不互踩
        json.dump(card, open(tmp_fn, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        # 双闸硬接 2026-10-06：pipeline 写卡面同样过 background_review（堵第二条写盘裸奔路径）
        # 2026-12-02 修件二批：脚本走 tools/ 旁路径（防 CWD 断头静默跳过）；缺失即报错禁写盘；实参传真路径
        review = os.path.join(HERE, "background_review.sh")
        if not os.path.exists(review):
            raise RuntimeError("双闸件缺失：tools/background_review.sh 不在——自纠：补齐双闸件，禁止无闸写盘")
        import subprocess
        p = subprocess.run(["bash", review, os.path.abspath(tmp_fn)],
                           input=json.dumps(card, ensure_ascii=False),
                           capture_output=True, text=True)
        if p.returncode != 0:
            os.remove(tmp_fn)
            entry["status"] = "REJECTED(双闸)"
            entry["notes"] = [p.stdout.strip()]
            report["failed"] += 1
            report["details"].append(entry)
            print(f"🚫 [{i}/{len(items)}] 双闸拦下: {entry['claim']}…")
            continue
        ok, out = run_check(tmp_fn)
        if ok:
            conflict = _place_card(tmp_fn, fn)
            if conflict:
                entry["status"] = "REJECTED(slug冲突)"
                entry["notes"] = [conflict]
                report["failed"] += 1
                report["details"].append(entry)
                print(f"✗ [{i}/{len(items)}] slug 冲突拦下（先到先得·显式回执）: {entry['claim']}…")
                print(f"    {conflict}")
                continue
            entry["status"] = "OK"
            report["passed"] += 1
            entry["notes"] = ev_notes
            _update_index(out_dir, {"position": card["position"], "file": os.path.basename(fn),
                                    "trust_level": card["trust_level"],
                                    "freshness_until": card["freshness_until"],
                                    "collected_at": card["collected_at"], "registered": now_iso()})
            print(f"✓ [{i}/{len(items)}] 信卡合法（v0.2·引文绑定）→ {fn}")
            for w in ev_notes:
                print(f"    · {w}")
        else:
            # BUG-10 修复：失败分支删除临时文件——被拦坏卡不留在库
            if os.path.exists(tmp_fn):
                os.remove(tmp_fn)
            entry["status"] = "REJECTED(R1-R7)"
            entry["notes"] = out.splitlines()[:4]
            report["failed"] += 1
            print(f"✗ [{i}/{len(items)}] 校验器拦下: {entry['claim']}…")
            for line in entry["notes"]:
                print(f"    {line}")
        report["details"].append(entry)

    # X6 落盘后自检：孤儿卡（卡在盘、索引无记）=崩溃中间态——显式列出，不静默
    idx_files = set(e.get("file") for e in _read_index(out_dir))
    orphans = [f for f in sorted(os.listdir(out_dir))
               if f.endswith(".json") and f not in ("cards_index.json", "pipeline_report.json")
               and f not in idx_files]
    if orphans:
        report["orphans"] = orphans
        print(f"\n⚠ 孤儿卡自检: {len(orphans)} 张已落盘但索引无记录（疑似崩溃中间态）: "
              f"{', '.join(orphans)}")
        print("  恢复法: 重跑同请求即自动收编（同身位）；异身位按回执处置（见 pipeline 文档『崩溃语义与恢复法』）")

    json.dump(report, open(os.path.join(out_dir, "pipeline_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"\n—— 流水线完成: {report['passed']}/{report['total']} 过卡 · "
          f"{report['failed']} 拦下 · 索引累计 {len(_read_index(out_dir))} 条")


def cmd_reverify(dir_path):
    """复检: 重抓源正文→比对 evidence.sha256 指纹——源改稿/消失当场现形"""
    if ev is None:
        print("xinka_evidence 模块缺失")
        return
    total = ok = drifted = vanished = 0
    for fn in sorted(os.listdir(dir_path)):
        if not fn.endswith(".json") or fn == "cards_index.json":
            continue
        card = json.load(open(os.path.join(dir_path, fn), encoding="utf-8"))
        for e in card.get("evidence", []):
            total += 1
            url, digest = e["url"], e["sha256"]
            try:
                text = ev.fetch_text(url)
            except Exception as ex:
                vanished += 1
                print(f"  ✗ 源已失效: {fn} ← {url}（{type(ex).__name__}）")
                continue
            import hashlib
            now_digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if now_digest == digest:
                ok += 1
            else:
                drifted += 1
                print(f"  ⚠ 源已改稿（指纹漂移）: {fn} ← {url}")
                q = ev.normalize(e.get("quote", ""))
                if q and q in text:
                    print(f"    （引文仍在正文中——断言未受影响）")
                else:
                    print(f"    ✗✗ 引文已不在正文——断言失据，须复核降级！")
    print(f"\n—— 复检完成: {total} 引文 · 指纹一致 {ok} · 改稿 {drifted} · 失效 {vanished}")


def cmd_scan(dir_path):
    """保鲜期扫描: 过期=须复核降级 / 临期 60 天=提醒"""
    now = datetime.now(timezone.utc)
    warn_before = now + timedelta(days=60)
    expired, soon, bad = [], [], []
    for fn in sorted(os.listdir(dir_path)):
        if not fn.endswith(".json") or fn == "cards_index.json":
            continue
        try:
            c = json.load(open(os.path.join(dir_path, fn), encoding="utf-8"))
            fu = parse_rfc3339(c["freshness_until"])
        except Exception:
            # BUG-13 修复：坏卡/坏时间不静默——计数并警示
            bad.append(fn)
            continue
        row = {"file": fn, "position": c.get("position"), "trust_level": c.get("trust_level"),
               "freshness_until": c.get("freshness_until")}
        if fu < now:
            expired.append(row)
        elif fu < warn_before:
            soon.append(row)
    print(f"保鲜扫描 {dir_path}: 过期 {len(expired)} · 临期60天 {len(soon)}"
          + (f" · 不可解析 {len(bad)}" if bad else ""))
    for b in bad:
        print(f"  ⚠ 不可解析（坏 JSON/坏时间）: {b}")
    for r in expired:
        print(f"  ✗ 已过期须复核: {r['file']} [{r['trust_level']}] 鲜至 {r['freshness_until']}")
    for r in soon:
        print(f"  ⚠ 临期: {r['file']} [{r['trust_level']}] 鲜至 {r['freshness_until']}")
    return expired, soon


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ("run", "scan", "reverify"):
        print(__doc__)
        sys.exit(1)
    # BUG-9 修复：缺参数/悬空 --out——报错退出，不 IndexError 裸崩
    def need(idx, what):
        if len(args) <= idx:
            print(f"✗ 缺参数: {what}")
            sys.exit(2)
        return args[idx]
    if args[0] == "run":
        req = need(1, "run 需要请求文件路径")
        out = "cards"
        if "--out" in args:
            i = args.index("--out")
            out = need(i + 1, "--out 需要输出目录")
        cmd_run(req, out)
    elif args[0] == "reverify":
        cmd_reverify(need(1, "reverify 需要卡目录"))
    else:
        cmd_scan(need(1, "scan 需要卡目录"))


if __name__ == "__main__":
    main()
