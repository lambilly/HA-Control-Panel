# -*- coding: utf-8 -*-
"""把 HCP 固件开发实录 Markdown 转成「一键复制」网页（富文本 / Markdown 双按钮）。

用法： python gen_forum_copy.py
输入： AVATTO_HA-XS01_测评报告.md
输出： 评测报告_一键复制.html
"""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "HCP_固件开发实录_论坛帖.md")
DST = os.path.join(HERE, "HCP_固件开发实录_一键复制.html")

# 复制到论坛时生效的行内样式（不依赖外部 CSS）
S_H2 = ("margin:22px 0 10px;padding:0 0 6px 10px;font-size:21px;font-weight:700;color:#0f172a;"
        "border-left:4px solid #2563eb;border-bottom:1px solid #e2e8f0;line-height:1.4;")
S_H3 = ("margin:16px 0 8px;font-size:17px;font-weight:700;color:#1d4ed8;line-height:1.5;")
S_P = "margin:10px 0;line-height:1.85;font-size:15px;color:#1f2937;"
S_QUOTE = ("margin:12px 0;padding:10px 14px;border-left:4px solid #60a5fa;"
           "background:#f1f5f9;color:#334155;line-height:1.8;font-size:14.5px;")
S_UL = "margin:10px 0 10px 22px;padding:0;line-height:1.85;font-size:15px;color:#1f2937;"
S_LI = "margin:8px 0;line-height:1.85;font-size:15px;color:#1f2937;"
S_HR = "margin:22px 0;border:none;border-top:1px solid #e2e8f0;height:1px;"
S_TABLE = "margin:12px 0;border-collapse:collapse;width:100%;font-size:14px;color:#1f2937;"
S_TH = ("border:1px solid #cbd5e1;padding:8px 10px;background:#eff6ff;color:#1e3a8a;"
        "font-weight:700;text-align:left;")
S_TD = "border:1px solid #cbd5e1;padding:8px 10px;vertical-align:top;line-height:1.7;"
S_CODE = ("font-family:Consolas,Menlo,monospace;font-size:13px;background:#f1f5f9;"
          "padding:1px 5px;border-radius:4px;color:#b91c1c;")


def inline(t: str) -> str:
    """行内：`code` / **粗体** / *斜体*；先抽走 code 占位，粗体可跨 code。"""
    parts = re.split(r"(`[^`]+`)", t)
    codes = []
    buf = []
    for seg in parts:
        if len(seg) >= 2 and seg.startswith("`") and seg.endswith("`"):
            buf.append('\x00%d\x00' % len(codes))
            codes.append('<code style="%s">%s</code>' % (S_CODE, html.escape(seg[1:-1])))
        else:
            buf.append(seg)
    s = html.escape("".join(buf))
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\*\w])\*(?!\*)(.+?)(?<!\*)\*(?![\*\w])", r"<em>\1</em>", s)
    for k, c in enumerate(codes):
        s = s.replace("\x00%d\x00" % k, c)
    return s


def conv(md: str) -> str:
    lines = md.replace("\r\n", "\n").split("\n")
    out, i, n = [], 0, len(lines)

    def is_table_sep(l):
        return bool(re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", l))

    def cells(l):
        l = l.strip()
        if l.startswith("|"):
            l = l[1:]
        if l.endswith("|"):
            l = l[:-1]
        return [c.strip() for c in l.split("|")]

    while i < n:
        raw = lines[i]
        l = raw.strip()
        if not l:
            i += 1
            continue
        if re.match(r"^-{3,}$", l):
            out.append('<hr style="%s">' % S_HR)
            i += 1
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", l)
        if m:
            lv, txt = len(m.group(1)), inline(m.group(2))
            if lv == 1:
                out.append('<h1 style="margin:0 0 14px;font-size:26px;font-weight:800;'
                           'line-height:1.4;color:#0f172a;">%s</h1>' % txt)
            elif lv == 2:
                out.append('<h2 style="%s">%s</h2>' % (S_H2, txt))
            else:
                out.append('<h3 style="%s">%s</h3>' % (S_H3, txt))
            i += 1
            continue
        if l.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(inline(lines[i].strip()[1:].strip()))
                i += 1
            out.append('<blockquote style="%s">%s</blockquote>' % (S_QUOTE, "<br>".join(buf)))
            continue
        if l.startswith("|") and i + 1 < n and is_table_sep(lines[i + 1]):
            th = cells(lines[i])
            i += 2
            trs = []
            while i < n and lines[i].strip().startswith("|"):
                tds = cells(lines[i])
                tds += [""] * (len(th) - len(tds))
                trs.append("<tr>" + "".join('<td style="%s">%s</td>' % (S_TD, inline(c))
                                            for c in tds[:len(th)]) + "</tr>")
                i += 1
            out.append('<table style="%s" border="1" cellspacing="0" cellpadding="6"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
                       % (S_TABLE, "".join('<th style="%s">%s</th>' % (S_TH, inline(c)) for c in th),
                          "".join(trs)))
            continue
        if re.match(r"^[-*]\s+", l) or re.match(r"^\d+\.\s+", l):
            ordered = bool(re.match(r"^\d+\.\s+", l))
            pat = r"^\d+\.\s+(.*)$" if ordered else r"^[-*]\s+(.*)$"
            items = []
            while i < n:
                mm = re.match(pat, lines[i].strip())
                if not mm:
                    break
                items.append('<li style="%s">%s</li>' % (S_LI, inline(mm.group(1))))
                i += 1
            tag = "ol" if ordered else "ul"
            out.append('<%s style="%s">%s</%s>' % (tag, S_UL, "".join(items), tag))
            continue
        # 普通段落（连续非空行合并）
        buf = []
        while i < n and lines[i].strip() and not re.match(r"^(#{1,3}\s|>|\||-{3,}$|[-*]\s|\d+\.\s)", lines[i].strip()):
            buf.append(inline(lines[i].strip()))
            i += 1
        out.append('<p style="%s">%s</p>' % (S_P, " ".join(buf)))
    return "\n".join(out)


def main():
    md = open(SRC, encoding="utf-8").read()
    body = conv(md)
    page = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>HCP 固件开发实录 · 一键复制到论坛</title>
<style>
  :root { color-scheme: light; }
  * { box-sizing: border-box; }
  body { margin: 0; background: #eef2f7; font-family: "Microsoft YaHei", "PingFang SC", system-ui, sans-serif; }
  .bar { position: sticky; top: 0; z-index: 9; background: #ffffff; border-bottom: 1px solid #dbe3ee;
         box-shadow: 0 2px 10px rgba(15,23,42,.06); padding: 12px 20px; display: flex; flex-wrap: wrap;
         gap: 10px; align-items: center; }
  .bar .t { font-weight: 700; color: #0f172a; font-size: 15px; margin-right: 6px; }
  .btn { border: 0; border-radius: 10px; padding: 10px 16px; font-size: 14px; font-weight: 700;
         cursor: pointer; color: #fff; background: #2563eb; box-shadow: 0 2px 6px rgba(37,99,235,.35); }
  .btn:hover { filter: brightness(1.06); }
  .btn.alt { background: #0f766e; box-shadow: 0 2px 6px rgba(15,118,110,.3); }
  .btn.ghost { background: #fff; color: #334155; border: 1px solid #cbd5e1; box-shadow: none; font-weight: 600; }
  .tip { color: #64748b; font-size: 12.5px; margin-left: auto; }
  .wrap { max-width: 900px; margin: 22px auto 60px; padding: 0 16px; }
  .card { background: #fff; border-radius: 14px; padding: 30px 34px 34px;
          box-shadow: 0 4px 24px rgba(15,23,42,.07); }
  .guide { background: #f8fafc; border: 1px dashed #cbd5e1; border-radius: 12px; padding: 14px 18px;
           margin-bottom: 18px; font-size: 13.5px; color: #475569; line-height: 1.85; }
  .guide b { color: #0f172a; }
  #doc { outline: none; }
  #doc h1, #doc h2, #doc h3 { scroll-margin-top: 80px; }
  details { margin-top: 26px; }
  summary { cursor: pointer; color: #2563eb; font-size: 14px; font-weight: 600; }
  textarea { width: 100%; height: 260px; margin-top: 10px; border: 1px solid #cbd5e1; border-radius: 10px;
             padding: 12px; font-family: Consolas, Menlo, monospace; font-size: 12.5px; line-height: 1.6;
             color: #334155; background: #f8fafc; resize: vertical; }
  #toast { position: fixed; left: 50%; bottom: 34px; transform: translate(-50%, 18px); opacity: 0;
           background: #0f172a; color: #fff; padding: 11px 20px; border-radius: 999px; font-size: 14px;
           pointer-events: none; transition: all .22s ease; z-index: 99; max-width: 90vw; text-align: center; }
  #toast.show { opacity: 1; transform: translate(-50%, 0); }
  @media print { .bar, .guide, details { display: none; } .card { box-shadow: none; } }
</style>
</head>
<body>
<div class="bar">
  <span class="t">HCP 固件开发实录 · 论坛发布</span>
  <button class="btn" id="bRich" onclick="copyRich()">① 一键复制富文本（粘贴到论坛编辑器）</button>
  <button class="btn alt" id="bMd" onclick="copyMd()">② 复制 Markdown 原文</button>
  <button class="btn ghost" onclick="window.print()">打印 / 存 PDF</button>
  <span class="tip">在浏览器里打开本文件后点按钮；预览面板里若不允许写入剪贴板，请用浏览器（Chrome/Edge）打开</span>
</div>
<div class="wrap">
  <div class="guide">
    <b>怎么用：</b>点 <b>①</b> → 切到论坛发帖页（富文本编辑器）→ 光标放进正文框 → <b>Ctrl+V</b> 直接粘贴，标题/粗体/表格/列表/引用块都会保留；<br>
    若论坛编辑器切到了 <b>Markdown 模式</b>，就点 <b>②</b> 复制原文再粘贴；也可以在下方「查看 Markdown 原文」里手动 Ctrl+A、Ctrl+C。
  </div>
  <div class="card">
    <article id="doc">__BODY__</article>
    <details>
      <summary>查看 Markdown 原文（备用，可手动全选复制）</summary>
      <textarea id="mdsrc" readonly spellcheck="false"></textarea>
    </details>
  </div>
</div>
<div id="toast"></div>
<script>
const MD = __MD_JSON__;
const mdsrc = document.getElementById('mdsrc');
mdsrc.value = MD;

function toast(msg){
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  clearTimeout(toast._tm);
  toast._tm = setTimeout(()=>t.classList.remove('show'), 2600);
}

async function copyRich(){
  const doc = document.getElementById('doc');
  // 方案一：选中节点 + execCommand（file:// 本地打开也稳定，同时写入 HTML 与纯文本两种剪贴板格式）
  try{
    const r = document.createRange();
    r.selectNodeContents(doc);
    const sel = window.getSelection();
    sel.removeAllRanges(); sel.addRange(r);
    const ok = document.execCommand('copy');
    sel.removeAllRanges();
    if(ok){ toast('✅ 已复制富文本，去论坛正文框 Ctrl+V 粘贴即可'); return; }
  }catch(e){}
  // 方案二：异步剪贴板 API
  try{
    const html = doc.innerHTML, text = doc.innerText;
    await navigator.clipboard.write([new ClipboardItem({
      'text/html': new Blob([html], {type:'text/html'}),
      'text/plain': new Blob([text], {type:'text/plain'})
    })]);
    toast('✅ 已复制富文本，去论坛正文框 Ctrl+V 粘贴即可');
  }catch(e){
    toast('⚠️ 浏览器拦截了剪贴板，请手动拖选正文后 Ctrl+C，或点 ② 复制 Markdown');
  }
}

async function copyMd(){
  try{
    mdsrc.select(); mdsrc.setSelectionRange(0, MD.length);
    const ok = document.execCommand('copy');
    mdsrc.setSelectionRange(0, 0); mdsrc.blur();
    if(ok){ toast('✅ 已复制 Markdown 原文'); return; }
  }catch(e){}
  try{
    await navigator.clipboard.writeText(MD);
    toast('✅ 已复制 Markdown 原文');
  }catch(e){
    toast('⚠️ 剪贴板被拦截，请展开「查看 Markdown 原文」手动 Ctrl+A、Ctrl+C');
  }
}
</script>
</body>
</html>
"""
    page = page.replace("__BODY__", body).replace("__MD_JSON__", json.dumps(md, ensure_ascii=False).replace("</", "<\\/"))
    with open(DST, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("written", DST, len(page), "bytes;",
          "h2=%d table=%d li=%d p=%d" % (body.count("<h2"), body.count("<table"),
                                          body.count("<li"), body.count("<p ")))


if __name__ == "__main__":
    main()
