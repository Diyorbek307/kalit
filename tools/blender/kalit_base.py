# -*- coding: utf-8 -*-
"""Общее для спальни, ванной и прихожей: помощники и материалы из kalit_apartment/detail/mats/neo по меткам, мебель гостиной не грузится."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
R_ = lambda f: open(os.path.join(HERE, f), encoding='utf-8').read()
def part(src, a_, b_=None):
    i = src.index(a_) if a_ else 0
    return src[i:src.index(b_, i) if b_ else None]


ap_ = R_('kalit_apartment.py')
exec(compile(part(ap_, None, '# --- оболочка, кухня'), 'ap1', 'exec'))
exec(compile(part(ap_, 'def box(name, x, y, z', '# добор кухни'), 'ap2', 'exec'))
exec(compile(part(ap_, 'def switch(', "switch(4.355"), 'ap3', 'exec'))
exec(compile(part(ap_, 'def light(', 'warm = '), 'ap4', 'exec'))
exec(compile(part(R_('kalit_detail.py'), None, "if 'floor' not in NO"), 'dt', 'exec'))
exec(compile(R_('kalit_mats.py'), 'mats', 'exec'))
ne_ = R_('kalit_neo.py')
exec(compile(part(ne_, None, '# ------------------------------------------------------------------ замена отделки'), 'ne1', 'exec'))
exec(compile(part(ne_, 'base_ = ', 'for i, (pl, u0, u1)'), 'ne2', 'exec'))
exec(compile(part(ne_, 'cas = ', "drop_parts('Shell'"), 'ne3', 'exec'))
exec(compile(part(ne_, 'def door(', "door('DoorHall'"), 'ne4', 'exec'))
exec(compile(part(ne_, 'P_OUT = ', 'P_IN = '), 'ne7', 'exec'))
exec(compile(part(ne_, 'corn = ', "sweep('Cornice'"), 'ne5', 'exec'))
exec(compile(part(ne_, 'def ornament(', "ornament('Corn_ova'"), 'ne6', 'exec'))
DZ = .012; H = 2.8
warm = (1, .85, .68)
MAT['wall_neo'] = lime('wall_neo_b', '#C6BDB0', '#D0C7BA', tile=2.6, bump=.00022, grain=.10, amp=.8)
MAT['trim'] = plain('trim_b', '#CFC6BA', .36, .5, 1.2)
MAT['bronze'] = plain('bronze', '#7A6049', .24, .29, 1.1, metal=1)
MAT['bronze_dark'] = plain('bronze_dark', '#3B3029', .30, .36, .6, metal=1)
MAT['ink'] = None
g = N('ink'); p_ = g.add('ShaderNodeBsdfPrincipled'); uv_ = g.uv(1.5); c_ = g.tex(V4('inklines'), uv_); g.link(c_, p_.inputs['Base Color'])
bw_ = g.add('ShaderNodeRGBToBW'); bp_ = g.add('ShaderNodeBump'); g.link(g.tex(s4('rough_linen', 'diff'), g.uv(.32), mx=2048), bw_.inputs[0]); g.link(bw_.outputs[0], bp_.inputs['Height'])
bp_.inputs['Distance'].default_value = .0008; g.link(bp_.outputs[0], p_.inputs['Normal']); p_.inputs['Roughness'].default_value = .9; p_.inputs['Specular IOR Level'].default_value = .2; p_.inputs['Sheen Weight'].default_value = .2; g.link(p_.outputs[0], g.out.inputs[0]); MAT['ink'] = g.m
MAT['velvet_graph'] = cloth4('velvet_graph', 'velour_velvet', .5, '#43474A', bump=.0004, sheen=.9, sr=.28, rough=.75, nap=.2, gray=.13)
MAT['grey_stone'] = stone('grey_stone', 'calacatta', 1.1, rot=64, mul=(.62, .60, .58), gamma=1.9, sat=.5, r=(.06, .2))
MAT['white_stone'] = stone('white_stone', 'calacatta', 1.9, rot=12, gamma=1.3, mul=(.94, .92, .90), r=(.04, .14))
MAT['shade'] = curtain('shade', '#EFE3CF', .6, tile=.3, ns=.4)
MAT['branch'] = plain('branch', '#4A3A2C', .7, .9); MAT['bloom'] = plain('bloom', '#E9DFCD', .8, .95)



_find = find


def find(model):
    q = glob.glob(os.path.join(INBOX, 'abo', model, '*.glb'))
    try:
        return _find(model)
    except FileNotFoundError:
        if q:
            return q[0]
        raise
