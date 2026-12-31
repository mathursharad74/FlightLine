"""Author the fighter canopy locally with scene-sun and weather inputs.

Run in UnrealEditor-Cmd with -ExecutePythonScript, before cooking the game.
No reference photographs are imported or sampled.
"""
import unreal as u

folder = '/Game/Flightline/Materials'
name = 'M_FighterCanopy'
e = u.MaterialEditingLibrary
m = u.load_asset(folder + '/' + name)
if not m:
    m = u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, u.Material, u.MaterialFactoryNew())
if not m:
    raise RuntimeError('Cannot create fighter canopy')
e.delete_all_material_expressions(m)
m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_DEFAULT_LIT)
m.set_editor_property('two_sided', True)
m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)


def node(kind, x=-450, y=0):
    return e.create_material_expression(m, kind, x, y)


def scalar(value, y):
    n = node(u.MaterialExpressionConstant, -330, y)
    n.set_editor_property('r', value)
    return n


def link(a, b, pin):
    if not e.connect_material_expressions(a, '', b, pin):
        raise RuntimeError(f'Cannot wire {a.get_name()} to {b.get_name()}:{pin}')


def out(a, prop):
    if not e.connect_material_property(a, '', prop):
        raise RuntimeError(f'Cannot wire {a.get_name()} to {prop}')


def custom(code, inputs, output, y):
    n = node(u.MaterialExpressionCustom, 0, y)
    n.set_editor_property('code', code)
    n.set_editor_property('output_type', output)
    pins = []
    for k in inputs:
        pin = u.CustomInput()
        pin.set_editor_property('input_name', k)
        pins.append(pin)
    n.set_editor_property('inputs', pins)
    for k, v in inputs.items():
        link(v, n, k)
    return n


uv = node(u.MaterialExpressionTextureCoordinate, -790, -260)
time = node(u.MaterialExpressionTime, -790, -100)
rain = node(u.MaterialExpressionScalarParameter, -790, 20)
rain.set_editor_property('parameter_name', 'RainIntensity')
rain.set_editor_property('default_value', 0.)
sun = node(u.MaterialExpressionSkyAtmosphereLightDirection, -790, 180)
eye = node(u.MaterialExpressionCameraVectorWS, -790, 300)
edge = node(u.MaterialExpressionFresnel, -790, 440)

water = custom('''
float2 cell=floor(UV*float2(90,46));
float h=frac(sin(dot(cell,float2(127.1,311.7)))*43758.5453);
float2 p=frac(UV*float2(90,46))-.5;
float dotDrop=exp(-dot(p/float2(.12,.20),p/float2(.12,.20))*2)*step(h,Rain*.8);
float2 q=float2(frac(UV.x*41)-.5,frac(UV.y*10+Time*.19+h)-.5);
float drip=exp(-dot(q/float2(.055,.27),q/float2(.055,.27))*2)*step(h,Rain*.45);
return Rain*(dotDrop+drip*.58);
''', {'UV': uv, 'Time': time, 'Rain': rain}, u.CustomMaterialOutputType.CMOT_FLOAT1, -390)

normal = custom('return normalize(float3(clamp(ddx(Water)*.85,-.18,.18),clamp(ddy(Water)*.85,-.18,.18),1));',
                {'Water': water}, u.CustomMaterialOutputType.CMOT_FLOAT3, -180)
out(normal, u.MaterialProperty.MP_NORMAL)

# A shallow solar-angle response models forward scatter through the transparency.
# No screen-space flare sprite: response vanishes when the camera turns away or the sun sets.
scatter = custom('''
float cosine = saturate(dot(-normalize(Eye),normalize(Sun)));
float daytime = smoothstep(-.035,.09,Sun.z);
float broad = exp((cosine-1)*420);
float core = exp((cosine-1)*2450);
float grain = .90+.10*sin(UV.x*540+sin(UV.y*390)*2);
return saturate(daytime*(.62*broad+.38*core)*grain);
''', {'Eye': eye, 'Sun': sun, 'UV': uv}, u.CustomMaterialOutputType.CMOT_FLOAT1, 120)
opacity = custom('return min(.21,.005+Fresnel*.046+Water*.14+Solar*.066);',
                 {'Fresnel': edge, 'Water': water, 'Solar': scatter}, u.CustomMaterialOutputType.CMOT_FLOAT1, 320)
emissive = custom('return float3(8.0,6.9,5.1)*Solar;', {'Solar': scatter}, u.CustomMaterialOutputType.CMOT_FLOAT3, 520)
out(opacity, u.MaterialProperty.MP_OPACITY)
out(emissive, u.MaterialProperty.MP_EMISSIVE_COLOR)
base = node(u.MaterialExpressionConstant3Vector, -330, 680)
base.set_editor_property('constant', u.LinearColor(.66, .69, .65, 1.))
out(base, u.MaterialProperty.MP_BASE_COLOR)
out(scalar(.13, 790), u.MaterialProperty.MP_ROUGHNESS)
out(scalar(.46, 880), u.MaterialProperty.MP_SPECULAR)
errors = list(e.recompile_material(m))
if errors:
    raise RuntimeError('Fighter canopy material compile errors: ' + '; '.join(str(x) for x in errors))
if not u.EditorAssetLibrary.save_loaded_asset(m, False):
    raise RuntimeError('Failed to save fighter canopy material')
u.log('Flightline fighter canopy saved: sky-sun forward scatter, lit reflections, rain normal.')
