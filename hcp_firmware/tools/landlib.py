# -*- coding: utf-8 -*-
"""设备端 YAML 往返读写小工具（保留 !lambda / !secret / !include 等自定义标签与十六进制颜色）。

仅用于本地改版落地脚本，不参与固件运行时。
"""
import io
import yaml


class Tagged(str):
    def __new__(cls, value, tag):
        obj = str.__new__(cls, value)
        obj.tag = tag
        return obj


class Hex(int):
    pass


class Loader(yaml.SafeLoader):
    pass


def _tag_ctor(loader, node):
    return Tagged(loader.construct_scalar(node), node.tag)


for _t in ('!lambda', '!secret', '!include', '!include_dir_merge_list',
           '!include_dir_list', '!include_dir_merge_named', '!env_var'):
    Loader.add_constructor(_t, _tag_ctor)


def _hex_int_ctor(loader, node):
    v = loader.construct_scalar(node)
    if isinstance(v, str) and v.lower().startswith(('0x', '0b')):
        return Hex(int(v, 0))
    return int(v)


Loader.add_constructor('tag:yaml.org,2002:int', _hex_int_ctor)


class Dumper(yaml.SafeDumper):
    pass


def _tag_rep(dumper, data):
    style = '|' if '\n' in str(data) else None
    return dumper.represent_scalar(data.tag, str(data), style=style)


def _hex_rep(dumper, data):
    return dumper.represent_scalar('tag:yaml.org,2002:int', '0x%06X' % int(data))


Dumper.add_representer(Tagged, _tag_rep)
Dumper.add_representer(Hex, _hex_rep)


def load(path):
    with io.open(path, encoding='utf-8') as f:
        return yaml.load(f, Loader=Loader)


def dump(path, data, header=None):
    body = yaml.dump(data, Dumper=Dumper, allow_unicode=True, sort_keys=False,
                     default_flow_style=False, width=1000, indent=2)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        if header:
            f.write(header.rstrip('\n') + '\n')
        f.write(body)


def kw(v):
    """YAML 颜色整数 → 0x 十六进制 int（供 Hex 输出）"""
    if isinstance(v, str):
        v = v.lstrip('#')
        return Hex(int(v, 16))
    return Hex(int(v))


def pages(data):
    return {p['id']: p for p in data['lvgl']['pages']}


def find_widget(node, pred):
    """深度优先查找子控件（不含 node 本身）"""
    for c in (node.get('widgets') or []):
        if pred(c):
            return c
        r = find_widget(c, pred)
        if r is not None:
            return r
    return None
