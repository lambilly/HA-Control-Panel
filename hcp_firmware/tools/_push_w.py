# -*- coding: utf-8 -*-
"""推送 HCP 本轮改动到 W 盘（HA 配置）：主配置/发行版加 ha_control_panel/ 前缀，UI/头文件原样，HA packages 原样。"""
import io, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = 'W:/esphome'
PK = 'W:/packages'
BK = os.path.join(ROOT, '_backup_w_20261226_0030')

def prefix_cfg(text):
    out = text
    out = out.replace('      path: components\n', '      path: ha_control_panel/components\n')
    for sub in ('board/', 'ui_ha_control_panel/', 'include/'):
        out = out.replace('!include ' + sub, '!include ha_control_panel/' + sub)
    out = out.replace('\n    - include/', '\n    - ha_control_panel/include/')
    out = out.replace('    file: "assets/', '    file: "ha_control_panel/assets/')
    return out

def backup(rel, wroot):
    src = os.path.join(wroot, rel)
    dst = os.path.join(BK, rel.replace(':', '').replace('\\', '/'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(src):
        shutil.copy2(src, dst)

def main():
    dry = '--dry' in sys.argv
    os.makedirs(BK, exist_ok=True)
    # 1) 备份 W 现有文件
    for name in ('ha-control-panel.yaml', 'ha-control-panel-release.yaml'):
        if os.path.exists(os.path.join(W, name)):
            backup(name, W)
    for fn in os.listdir(os.path.join(W, 'ha_control_panel/ui_ha_control_panel')):
        backup('ha_control_panel/ui_ha_control_panel/' + fn, W)
    for fn in os.listdir(os.path.join(W, 'ha_control_panel/include')):
        backup('ha_control_panel/include/' + fn, W)
    for fn in ('hcp_state_push.yaml', 'hcp_scene_dispatch.yaml'):
        backup(fn, PK)
    # 2) 生成主配置/发行版
    for name in ('ha-control-panel.yaml', 'ha-control-panel-release.yaml'):
        src = os.path.join(ROOT, name)
        if not os.path.exists(src):
            continue
        t = prefix_cfg(io.open(src, encoding='utf-8').read())
        # 自检：不应残留未加前缀的相对 include
        import re
        bad = [l for l in t.split('\n') if re.search(r'!include (board|include|ui_ha_control_panel)/', l)]
        bad += [l for l in t.split('\n') if re.match(r'\s*- include/', l) or l.strip() == 'path: components']
        if bad:
            print('PREFIX FAIL', name, bad[:3]); sys.exit(1)
        dst = os.path.join(W, name)
        if not os.path.exists(dst):
            print('SKIP (W 盘无此文件，不创建): ' + name)
            continue
        cur = io.open(dst, encoding='utf-8').read()
        print(('DRY ' if dry else 'PUT ') + name, 'changed' if cur != t else 'same', len(cur), '->', len(t))
        if not dry:
            io.open(os.path.join(W, name), 'w', encoding='utf-8', newline='\n').write(t)
    # 3) UI yaml（跳过 fonts.yaml：W 版已带字体路径前缀）
    ui_src = os.path.join(ROOT, 'ui_ha_control_panel')
    ui_dst = os.path.join(W, 'ha_control_panel/ui_ha_control_panel')
    for fn in sorted(os.listdir(ui_src)):
        if not fn.endswith('.yaml') or fn == 'fonts.yaml':
            continue
        a = io.open(os.path.join(ui_src, fn), encoding='utf-8', newline=None).read()
        p = os.path.join(ui_dst, fn)
        b = io.open(p, encoding='utf-8', newline=None).read() if os.path.exists(p) else None
        if a != b:
            print(('DRY ' if dry else 'PUT ') + 'ui/' + fn, 'changed')
            if not dry:
                shutil.copyfile(os.path.join(ui_src, fn), p)
    # 4) include 头文件（仅 hcp_theme.h 与有差异的）
    inc_src = os.path.join(ROOT, 'include')
    inc_dst = os.path.join(W, 'ha_control_panel/include')
    for fn in ('hcp_theme.h', 'hcp_ac_runtime.h', 'hcp_media_runtime.h'):
        a = io.open(os.path.join(inc_src, fn), encoding='utf-8', newline=None).read()
        p = os.path.join(inc_dst, fn)
        b = io.open(p, encoding='utf-8', newline=None).read() if os.path.exists(p) else None
        if a != b:
            print(('DRY ' if dry else 'PUT ') + 'include/' + fn, 'changed')
            if not dry:
                shutil.copyfile(os.path.join(inc_src, fn), p)
    # 5) HA packages
    for fn in ('hcp_state_push.yaml', 'hcp_scene_dispatch.yaml'):
        a = io.open(os.path.join(ROOT, 'ha', fn), encoding='utf-8', newline=None).read()
        p = os.path.join(PK, fn)
        b = io.open(p, encoding='utf-8', newline=None).read()
        if a != b:
            print(('DRY ' if dry else 'PUT ') + 'packages/' + fn, 'changed')
            if not dry:
                shutil.copyfile(os.path.join(ROOT, 'ha', fn), p)
    # 6) 窗帘插画资源（R36：12 张→2 套 4 张）：同步新增/修改，W 上多余的旧图移入备份目录
    asrc = os.path.join(ROOT, 'assets', 'curtain_icons')
    adst = os.path.join(W, 'ha_control_panel', 'assets', 'curtain_icons')
    if os.path.isdir(asrc) and os.path.isdir(adst):
        want = sorted(f for f in os.listdir(asrc) if f.endswith('.png'))
        for fn in want:
            a = io.open(os.path.join(asrc, fn), 'rb').read()
            p = os.path.join(adst, fn)
            b = io.open(p, 'rb').read() if os.path.exists(p) else None
            if a != b:
                print(('DRY ' if dry else 'PUT ') + 'assets/curtain_icons/' + fn, 'changed')
                if not dry:
                    shutil.copyfile(os.path.join(asrc, fn), p)
        for fn in sorted(os.listdir(adst)):
            if fn.endswith('.png') and fn not in want:
                print(('DRY ' if dry else 'DEL->BK ') + 'assets/curtain_icons/' + fn, 'stale')
                if not dry:
                    bk = os.path.join(BK, 'assets_curtain_icons')
                    os.makedirs(bk, exist_ok=True)
                    shutil.move(os.path.join(adst, fn), os.path.join(bk, fn))

    # 7) 壁纸与缩略图资源（R45：山水壁纸重绘；任何背景图更新需同步到 W）
    bsrc = os.path.join(ROOT, 'assets', 'backgrounds')
    bdst = os.path.join(W, 'ha_control_panel', 'assets', 'backgrounds')
    for sub, dsub in ((bsrc, bdst), (os.path.join(bsrc, 'thumbs'), os.path.join(bdst, 'thumbs'))):
        if not os.path.isdir(dsub):
            continue
        for fn in sorted(os.listdir(sub)):
            if not fn.endswith('.png'):
                continue
            fp = os.path.join(sub, fn)
            if sub == bsrc and not os.path.isfile(fp):
                continue
            a = io.open(fp, 'rb').read()
            dstp = os.path.join(dsub, fn)
            b = io.open(dstp, 'rb').read() if os.path.exists(dstp) else None
            if a != b:
                print(('DRY ' if dry else 'PUT ') + 'assets/backgrounds/' + ('thumbs/' if sub != bsrc else '') + fn, 'changed')
                if not dry:
                    shutil.copyfile(fp, dstp)


main()
