"""Build Wyatt's performance materials. Safe to run without reimporting the mesh."""

import unreal as u

E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
P = u.MaterialProperty
dst = "/Game/ICanFixHim/Characters/FaultyWiring/Studio/"

# Component-space centimetres on the unposed head. The face atlas contains
# many small, disconnected islands. Interpolate position, then shade the
# cheeks in the pixel shader so UV seams and triangle edges stay invisible.
BLUSH = """
float x = abs(BindPoint.x), y = BindPoint.y, z = BindPoint.z;
float2 p = float2((x - 4.22) / 2.61, (z - 159.58 - 0.15 * (x - 4.22)) / 1.84);
float flush = exp2(-1.17 * dot(p, p));
float2 tip = float2(x / 1.31, (z - 160.2) / 1.22);
float nose = 0.24 * exp2(-dot(tip,tip)) * smoothstep(8.0, 9.7, y);
float warmth = saturate(BlushAmount) * saturate(flush + nose)
                * smoothstep(0.1,4.2,y) * (1.0 - smoothstep(161.2,162.45,z));
float3 rose = SkinRGB.rgb * float3(1.035, 0.58, 0.85) + float3(0.035, 0.002, 0.011);
return lerp(SkinRGB.rgb, rose, warmth);
"""


def scalar(mat, name, x, y):
    node = L.create_material_expression(mat, u.MaterialExpressionScalarParameter, x, y)
    node.set_editor_properties({"parameter_name": name, "default_value": 0.0})
    return node


def custom(mat, title, code, kind, inputs, x, y):
    pins = []
    for name in inputs:
        pin = u.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    node = L.create_material_expression(mat, u.MaterialExpressionCustom, x, y)
    node.set_editor_properties({"inputs": pins, "description": title, "code": code, "output_type": kind})
    for name, (source, output) in inputs.items():
        assert L.connect_material_expressions(source, output, node, name), name
    return node


def face_material(parent):
    path = dst + "M_Wyatt_Face"
    mat = E.load_asset(path) if E.does_asset_exist(path) else E.duplicate_asset(parent.get_path_name(), path)
    color = L.get_material_property_input_node(mat, P.MP_BASE_COLOR)
    if "Blush" in map(str, L.get_scalar_parameter_names(mat)):
        assert isinstance(color, u.MaterialExpressionCustom)
        color.set_editor_property("code", BLUSH)
    else:
        output = L.get_material_property_input_node_output_name(mat, P.MP_BASE_COLOR)
        point = L.create_material_expression(mat, u.MaterialExpressionPreSkinnedPosition, -1140, -880)
        bind = L.create_material_expression(mat, u.MaterialExpressionVertexInterpolator, -890, -880)
        assert L.connect_material_expressions(point, "", bind, "")
        amount = scalar(mat, "Blush", -880, -690)
        layer = custom(
            mat,
            "Cheek and nose warmth",
            BLUSH,
            u.CustomMaterialOutputType.CMOT_FLOAT3,
            {"SkinRGB": (color, output), "BindPoint": (bind, ""), "BlushAmount": (amount, "")},
            -500,
            -700,
        )
        assert L.connect_material_property(layer, "", P.MP_BASE_COLOR)
    L.recompile_material(mat)
    assert E.save_loaded_asset(mat, False)
    return mat


def panel_reveal(mat):
    """Reveal his head at the fuse box first. Object position is the animated
    bounds centre, not the floor, so use both halves of the height range."""
    if "SteadyFade" in map(str, L.get_scalar_parameter_names(mat)):
        return
    opacity = L.get_material_property_input_node(mat, P.MP_OPACITY_MASK)
    (sweep,) = L.get_inputs_for_material_expression(mat, opacity)
    assert isinstance(sweep, u.MaterialExpressionCustom)
    code = sweep.get_editor_property("code")
    original = "float h = saturate((WorldPos.z - ObjPos.z) / max(FormHeight, 1.0));"
    head_first = "float h = saturate(0.5 - (WorldPos.z - ObjPos.z) / max(FormHeight, 1.0));"
    assert original in code or head_first in code
    sweep.set_editor_property("code", code.replace(original, head_first))

    # The repaired goodbye needs a uniform fade across every surface.
    # Share the screen-space dither across skin, glasses, eyes and enamel.
    fade = scalar(mat, "SteadyFade", -1150, 2470)
    fade.set_editor_property("default_value", 1.0)
    dither = L.create_material_expression(mat, u.MaterialExpressionMaterialFunctionCall, -820, 2370)
    dither.set_editor_property(
        "material_function",
        u.load_object(
            None, "/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA.DitherTemporalAA"
        ),
    )
    assert L.connect_material_expressions(fade, "", dither, "Alpha Threshold")
    mul = L.create_material_expression(mat, u.MaterialExpressionMultiply, -400, 2190)
    assert L.connect_material_expressions(opacity, "", mul, "A")
    assert L.connect_material_expressions(dither, "", mul, "B")
    assert L.connect_material_property(mul, "", P.MP_OPACITY_MASK)
    source = L.get_material_property_input_node(mat, P.MP_EMISSIVE_COLOR)
    output = L.get_material_property_input_node_output_name(mat, P.MP_EMISSIVE_COLOR)
    warmth = custom(
        mat,
        "Soft light after the repair",
        "return Light.rgb + float3(1.18, 0.50, 0.14) * smoothstep(0.0,0.89,1.0-Opacity);",
        u.CustomMaterialOutputType.CMOT_FLOAT3,
        {"Light": (source, output), "Opacity": (fade, "")},
        -240,
        2040,
    )
    assert L.connect_material_property(warmth, "", P.MP_EMISSIVE_COLOR)
    L.recompile_material(mat)
    assert E.save_loaded_asset(mat, False)


# The three silhouettes share a base on the cuff but have different phase,
# lean and height. Use the animation clock for the fire and its after-smoke.
# The lower fifth of the plane straddles the seam so the coal, flame
# and smoke all originate at the same point on the rolled cloth.
FIRE = """
float2 p = (CardUV-float2(0.5,0.20))*float2(26.0,34.0);
float t = Beat / 30.0;
float heat = saturate(Heat);
float h = max(0.08,heat);
float a = clamp(length(fwidth(p))*0.45,0.045,0.30);

// A dark singe around the glowing stitch, still visible after the press.
float2 q = float2(p.x*0.58,(p.y-0.25+p.x*0.065)*1.46);
float soot = length(q) + 0.084*sin(q.x*15.0+sin(q.y*10.0)) + 0.06*sin(q.y*24.0);
float coal = exp2(-2.95*soot*soot);
float3 color = lerp(float3(0.018,0.005,0.003),float3(1.8,0.25,0.008),coal*heat);
float alpha = 0.74*(1.0-smoothstep(0.39,1.12,soot));

// Both tongues share a foot. The tip curls with a wave travelling up
// the cloth. Only the smaller inner tongue survives the first pat.
float y = (p.y+0.18*h)/h;
float x = p.x / (0.23+0.77*sqrt(h));
float height = 8.51 + 0.87*sin(11.7*t) + 0.59*sin(17.4*t+1.6);
float s = saturate(y/height);
float phase = y*0.87 - t*11.0;
float wind = sin(phase) + 0.21*sin(phase*1.68-2.15*t);
float spine = s*(0.64 + 1.13*wind + 0.50*sin(4.5*t));
float width = (1.0-s)*(1.0-s*0.63)*sqrt(s) * (5.27+0.29*sin(phase+1.8));
float field = min(width-abs(x-spine),min(y,height-y));
float offshoot = 4.33+0.78*sin(16.0*t);
float v = saturate(y/offshoot);
float spur = (1.0-v)*sqrt(v)*2.3 - abs(x+v*(1.84+0.50*sin(phase*1.18)));
spur = min(spur, min(y-0.12, offshoot-y)) - (1.0-smoothstep(0.59,0.91,h))*1.55;
field = max(field,spur);
float edge = field*h;
float coverage = smoothstep(-0.14-a,0.03+a,edge) * smoothstep(0.0,0.19,heat);
float gold = smoothstep(0.0,0.82,field+0.025*wind-0.16*s);
float hot = smoothstep(0.79,1.55,field-0.89*s+0.16*wind);
float3 flame = lerp(float3(2.15,0.11,0.008),float3(4.1,1.21,0.029),gold);
flame = lerp(flame,float3(5.6,4.3,1.42),hot);
float veil = 0.22*exp2(2.6*min(edge,0.0))*heat;
color = lerp(color,flame,saturate(coverage*3.0+veil*3.2));
alpha = max(alpha,max(coverage,veil));

// A handful of cooling, windblown embers. No detached chips before ignition.
[unroll] for (int i=0;i<4;++i) {
    float f = frac(t*(1.65+0.126*i)+i*0.357);
    float2 d = p-float2((i-1.6)*(0.95+1.51*f)+sin(i*2.64+t*5.7),
                         (2.5+f*(8.1+1.1*i))*h);
    d.y *= 0.54;
    float spark = (1.0-smoothstep(0.036,0.145+a,length(d)))*(1.0-f*f)*heat*heat;
    color = lerp(color,float3(6.0,2.7,0.25),saturate(spark*6.4));
    alpha = max(alpha,spark);
}

// A continuous thin wisp, loosening and drifting away as the hand releases.
float age = saturate((Beat-51.0)/37.0);
float rise = p.y - 0.52;
float sy = saturate(rise / 12.0);
float curl = sin(rise*0.91 - age*7.0 + 0.33*sin(rise*1.4));
float center = 0.21*rise + (0.11+0.92*sy)*curl + 0.12*sin(rise*1.82-age*12.5);
float radius = 0.105+a*0.26 + sy*(0.54+0.18*sin(rise*0.75-age*6.4));
float smoke = exp2(-pow(abs(p.x-center)/radius,2.0));
float front = 17.0*(1.0-(1.0-age)*(1.0-age));
smoke *= smoothstep(-0.34,0.42,rise-6.0*smoothstep(0.42,1.0,age))*(1.0-smoothstep(front-5.0,front,rise));
smoke *= 0.31*smoothstep(0.0,0.19,age)*(1.0-smoothstep(0.63,1.0,age))*(1.0-sy*0.67);
color = lerp(color,float3(0.88,0.73,0.62),saturate(smoke*15.0));
alpha = max(alpha,smoke);
return float4(color, alpha*Presence);
"""


# Span is the live index-to-index separation in cm. The actor orients the
# tiny plane along that line. After contact only the glint and flecks remain.
ARC = """
// Inside the panel, a small blue glint scatters light down past the
// porcelain. Give the rays a little flicker separate from the falling metal.
if (Fixture > 0.0) {
    float2 q = (CardUV-float2(0.5,2.0/3.0))*36.0;
    float r = length(q);
    float a = clamp(0.48*length(fwidth(q)),0.05,0.66);
    float k = atan2(q.x,-q.y)*4.77465; // thirty narrow sectors
    float i = round(k);
    float seed = frac(i*i*0.139 + i*0.62 + 0.13);
    float flicker = sin(Contact*(12.0 + seed*18.3) + i*4.1);
    // Shorten the rays individually. The soft reply after the door opens
    // leaves just the glint on the strip, with no second shower.
    float flash = smoothstep(0.55,2.05,Power);
    float dart = smoothstep(-0.76,0.86,flicker);
    float down = saturate(-q.y/max(r,0.001));
    float reach = (4.8 + 13.7*down*down)*(0.44+0.53*seed+0.08*flicker);
    reach *= (0.39+0.61*dart)*(0.50+0.50*flash);
    float d = abs(k-i-0.52*(seed-0.5)-0.106*flicker)*r*0.20944;
    float w = (0.054+0.054*seed)*(1.0-smoothstep(0.48*reach,reach,r));
    float ray = saturate(0.5+(w-d)/(2.0*a))*min(1.0,w/a);
    float3 sky = float3(0.10,0.49,1.0);
    float3 glint = sky*(4.7*exp2(-r*r*0.85)+0.41*exp2(-r*r*0.069));
    glint += lerp(sky,float3(0.72,0.94,1.0),seed)*ray*(1.6+5.1*dart)*(0.14+0.86*flash);
    return float4(glint*Power,1.0);
}
float2 p = (CardUV - 0.5) * float2(Span + 6.0, 7.0);
float coreWidth = 0.039;
float aa = clamp(0.5 * length(fwidth(p)), 0.035, 0.3);
float3 violet = float3(0.23,0.34,1.0);
float3 ice = float3(0.51,0.8,1.0);
float3 light = 0.0;
float u = saturate(Contact);
float halfGap = Span * 0.5;
float2 endDelta = float2(abs(p.x) - halfGap, p.y);
float r = length(endDelta);
float edge = exp2(-r*r*10.5);
light += violet * (1.2 * edge + 0.13 * exp2(-r*r*1.75));
light += ice * (12.0 * exp2(-r*r*62.0));
if (Span > 0.03) {
    // A thin irregular leader runs ahead of the compact, brighter snap.
    // Tuck both little forks into the bends as the fingers draw apart.
    float seek = smoothstep(3.4,6.2,Span);
    float snap = sin(Span * 2.2);
    float path = Span * (1.0 - 0.50 * seek);
    float2 a = float2(-halfGap, 0.0);
    float2 b = float2(-0.22,  0.066 + 0.019 * snap) * float2(Span,path);
    float2 c = float2(-0.13,  0.158 + 0.042 * snap) * float2(Span,path);
    float2 d = float2( 0.10, -0.089 - 0.037 * snap) * float2(Span,path);
    float2 e = float2( 0.28,  0.063 - 0.025 * snap) * float2(Span,path);
    float2 f = float2( halfGap, 0.0);
    float2 hook = float2(-0.34,0.066 + 0.035*snap)*float2(Span,path);
    float2 elbow = float2(0.36,0.035 - 0.017*snap)*float2(Span,path);
    float2 kink = lerp(c,d,0.42) + float2(0.0,-0.032*Span*seek);
    float2 ridge = lerp(d,e,0.52) + float2(0.0,0.041*Span*seek);
    float2 start[11] = {a,hook,b,c,kink,d,ridge,e,elbow,c,d};
    float2 finish[11] = {hook,b,c,kink,d,ridge,e,elbow,f,c + path*float2(0.060,0.166),d + path*float2(-0.093,-0.142)};
    float filament = 0.0;
    float halo = 0.0;
    [unroll] for(int i=0;i<11;++i) {
        float2 ray = finish[i] - start[i];
        float h = saturate(dot(p-start[i],ray)/max(0.00001,dot(ray,ray)));
        float dist = length(p-start[i]-ray*h);
        float taper = i<9 ? 1.0 : (1.0-h)*lerp(0.76,i==9 ? 0.41 : 0.0,seek);
        float w = coreWidth * taper * (1.0-0.37*seek);
        filament = max(filament,saturate(0.5 + (w-dist)/(2*aa)) * min(1.0,w/aa));
        halo = max(halo,exp2(-dist*dist*46.0)*taper);
    }
    light += float3(0.74,0.86,1.0) * filament*14.0 + violet * halo*lerp(2.3,0.62,seek);
}
// As the pads meet, three flecks break free and fade on different paths.
if (u>0.0) {
    [unroll] for(int j=0;j<3;++j) {
        float2 axis = j==0 ? float2(0.64,0.77) : j==1 ? float2(-0.57,0.82) : float2(0.41,-0.91);
        float reach = (0.14 + (2*u-u*u)*(1.73-j*0.31));
        float2 q = p - axis*reach;
        float2 aligned = float2(dot(q,axis)*lerp(0.32,1.0,u), dot(q,axis.yx*float2(-1,1)));
        float bead = exp2(-dot(aligned,aligned)/max(0.0038,aa*aa*0.65));
        light += ice * bead * 9.0 * smoothstep(0.0,0.17,u) * min(1.0,0.064/aa);
    }
}
return float4(light * Power,1.0);
"""

# A tapered hot head and a fine trail. The same texture coordinates can
# cover a short point or a longer streak depending on particle speed.
TRAIL = """
float x = CardUV.x;
float y = abs(CardUV.y-0.5);
float width = lerp(0.04,0.16,smoothstep(0.0,0.85,x));
float a = clamp(fwidth(CardUV.y),0.01,1.0);
float core = saturate(0.5 + (width-y)/a) * min(1.0,2.0*width/a);
float taper = smoothstep(0.0,0.78,x) * (1.0-smoothstep(0.83,1.0,x));
float halo = exp2(-y*y*21.0);
float3 hot = lerp(float3(0.42,0.71,1.0),float3(1.0,0.56,0.105),Warmth);
return float4(hot * taper * (core * 33.5 + halo*1.9),1.0);
"""


def sprite(name, title, code, parameters, *, additive):
    mat = (
        E.load_asset(dst + name)
        if E.does_asset_exist(dst + name)
        else u.AssetToolsHelpers.get_asset_tools().create_asset(
            name, dst.rstrip("/"), u.Material, u.MaterialFactoryNew()
        )
    )
    L.delete_all_material_expressions(mat)
    mat.set_editor_properties(
        {
            "blend_mode": u.BlendMode.BLEND_ADDITIVE if additive else u.BlendMode.BLEND_TRANSLUCENT,
            "two_sided": True,
            "shading_model": u.MaterialShadingModel.MSM_UNLIT,
        }
    )
    uv = L.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, -1080, -390)
    pins = {"CardUV": (uv, "")}
    for index, (pin, label) in enumerate(parameters.items()):
        pins[pin] = scalar(mat, label, -1080, -220 + index * 180), ""
    fx = custom(mat, title, code, u.CustomMaterialOutputType.CMOT_FLOAT4, pins, -670, -380)
    for prop, alpha in ((P.MP_EMISSIVE_COLOR, False), (P.MP_OPACITY, True)):
        mask = L.create_material_expression(mat, u.MaterialExpressionComponentMask, -340, -380 + 170 * alpha)
        mask.set_editor_properties({"r": not alpha, "g": not alpha, "b": not alpha, "a": alpha})
        assert L.connect_material_expressions(fx, "", mask, "")
        assert L.connect_material_property(mask, "", prop)
    L.recompile_material(mat)
    assert E.save_loaded_asset(mat, False)
    u.log(f"WY {name} saved")


def effects():
    sprite(
        "M_Wyatt_Cinder",
        "Sleeve fire",
        FIRE,
        {"Beat": "Frame", "Heat": "Heat", "Presence": "Presence"},
        additive=False,
    )
    sprite(
        "M_Wyatt_Arc",
        "Fingertip discharge",
        ARC,
        {"Span": "Span", "Contact": "Contact", "Power": "Power", "Fixture": "Fixture"},
        additive=True,
    )
    sprite("M_Wyatt_Trail", "Falling spark", TRAIL, {"Warmth": "Warmth"}, additive=True)


if __name__ == "__main__":
    instance = E.load_asset(dst + "MI_Wyatt_Face")
    tex = L.get_material_instance_texture_parameter_value(instance, "BaseColor")
    parent = face_material(E.load_asset(dst + "M_Wyatt"))
    L.set_material_instance_parent(instance, parent)
    L.update_material_instance(instance)
    assert tex and L.get_material_instance_texture_parameter_value(instance, "BaseColor") == tex
    assert E.save_loaded_asset(instance, False)
    u.log(f"WY preserved {tex.get_name()} with face tint")
    effects()
    for name in ("M_Wyatt", "M_Wyatt_Trim", "M_Wyatt_Face"):
        panel_reveal(E.load_asset(dst + name))
